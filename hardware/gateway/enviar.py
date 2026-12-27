"""
Lleva las lecturas de los nodos desde ChirpStack hasta la API de AquaGuardian.

Corre en la Raspberry Pi del gateway, solo con la biblioteca estandar de Python:

    python3 enviar.py gateway.json

ChirpStack le entrega cada paquete por su integracion HTTP. Primero lo guarda en un
archivo y despues lo sube: si la finca se queda sin internet las lecturas esperan ahi,
con la hora en que se midieron, y suben cuando vuelve. La API reconoce las repetidas,
asi que ante la duda siempre se puede volver a enviar.
"""

import base64
import json
import logging
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

log = logging.getLogger("aquaguardian.gateway")

PORT_OF_READINGS = 2     # fPort del paquete de lecturas, ver docs/HARDWARE_LORAWAN.md
PACKET_BYTES = 11
BATCH = 200
EVERY_SECONDS = 15
LONGEST_WAIT = 300
MAX_BODY = 1_000_000
# La API no acepta lecturas mas viejas que esto.
KEEP_DAYS = 90

# (codigo de respuesta o None si no hubo, cuerpo)
Answer = Tuple[Optional[int], Dict[str, Any]]


def decode(packet: bytes) -> Dict[str, Any]:
    """El paquete del nodo. Una sonda que fallo sale en None. Igual que decoder.js."""
    if len(packet) != PACKET_BYTES:
        raise ValueError("el paquete tiene {0} bytes y se esperaban {1}".format(len(packet), PACKET_BYTES))

    def number(at: int, signed: bool = False) -> int:
        return int.from_bytes(packet[at:at + 2], "big", signed=signed)

    failed = packet[10]
    return {
        "temperature": None if failed & 0x08 else number(0, signed=True) / 100,
        "ph": None if failed & 0x01 else number(2) / 100,
        "oxygen": None if failed & 0x02 else number(4) / 100,
        "turbidity": None if failed & 0x04 else number(6) / 10,
        "voltage": number(8) / 1000,
    }


def moment_of(text: Optional[str]) -> str:
    """La hora del paquete en UTC. ChirpStack la manda con nanosegundos."""
    try:
        moment = datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", str(text)).replace("Z", "+00:00"))
        if moment.tzinfo is None:
            raise ValueError("sin zona horaria")
    except ValueError:
        moment = datetime.now(timezone.utc)
    return moment.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def reading_of(event: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """(DevEUI, lectura) de un evento "up" de ChirpStack v4."""
    if event.get("fPort") != PORT_OF_READINGS:
        raise ValueError("no es un paquete de lecturas (puerto {0})".format(event.get("fPort")))
    reading = decode(base64.b64decode(event["data"], validate=True))
    reading["measured_at"] = moment_of(event.get("time"))
    # Si lo oyeron varios gateways, cuenta el que mejor lo oyo.
    heard = [info["rssi"] for info in event.get("rxInfo") or [] if isinstance(info.get("rssi"), int)]
    if heard:
        reading["signal_dbm"] = max(heard)
    return event["deviceInfo"]["devEui"].lower(), reading


class Queue:
    """Las lecturas que faltan por subir. Sobrevive a un corte de luz."""

    def __init__(self, path: str) -> None:
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock, self._db:
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS readings ("
                " id INTEGER PRIMARY KEY, sensor TEXT NOT NULL, measured_at TEXT NOT NULL, body TEXT NOT NULL,"
                " UNIQUE (sensor, measured_at))"
            )

    def add(self, sensor: str, reading: Dict[str, Any]) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR IGNORE INTO readings (sensor, measured_at, body) VALUES (?, ?, ?)",
                (sensor, reading["measured_at"], json.dumps(reading)),
            )

    def next_batch(self, sensor: str):
        with self._lock:
            return self._db.execute(
                "SELECT id, body FROM readings WHERE sensor = ? ORDER BY measured_at LIMIT ?", (sensor, BATCH)
            ).fetchall()

    def remove(self, ids) -> None:
        with self._lock, self._db:
            self._db.executemany("DELETE FROM readings WHERE id = ?", [(i,) for i in ids])

    def forget_old(self) -> int:
        limit = moment_of((datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat())
        with self._lock, self._db:
            return self._db.execute("DELETE FROM readings WHERE measured_at < ?", (limit,)).rowcount

    def __len__(self) -> int:
        with self._lock:
            return self._db.execute("SELECT count(*) FROM readings").fetchone()[0]

    def close(self) -> None:
        self._db.close()


def post_json(url: str, key: str, body: Dict[str, Any]) -> Answer:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "X-Device-Key": key, "User-Agent": "aquaguardian-gateway"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, {}
    except (OSError, ValueError) as error:
        log.info("sin respuesta de la API: %s", error)
        return None, {}


class Uploader:
    def __init__(self, url: str, keys: Dict[str, str], queue: Queue, post: Callable[..., Answer] = post_json) -> None:
        self.url, self.queue, self.post = url.rstrip("/") + "/edge/readings", queue, post
        self.keys = {sensor.lower(): key for sensor, key in keys.items()}

    def upload(self) -> bool:
        """Sube lo que haya. False si algo quedo pendiente y conviene esperar antes de insistir."""
        done = True
        for sensor, key in self.keys.items():
            while True:
                batch = self.queue.next_batch(sensor)
                if not batch:
                    break
                status, answer = self.post(self.url, key, {"readings": [json.loads(body) for _, body in batch]})
                if status != 200:
                    # Nada se borra: con otra clave, o cuando vuelva la API, sube igual.
                    if status == 401:
                        log.error("la API no acepta la clave del nodo %s: crear otra en Dispositivos", sensor)
                    elif status is not None:
                        log.warning("la API respondio %s para el nodo %s", status, sensor)
                    done = False
                    break
                for item in answer.get("rejected", []):
                    log.warning("lectura rechazada del nodo %s: %s", sensor, item.get("error"))
                self.queue.remove([row_id for row_id, _ in batch])
                log.info("nodo %s: %s guardadas, %s repetidas", sensor, answer.get("saved"), answer.get("repeated"))
        return done

    def run(self, wake: threading.Event) -> None:
        wait = EVERY_SECONDS
        while True:
            wake.wait(wait)
            wake.clear()
            try:
                self.queue.forget_old()
                finished = self.upload()
            except Exception:  # noqa: BLE001 - el proceso no puede morir por una lectura
                log.exception("fallo el envio; se intenta de nuevo")
                finished = False
            if finished:
                wait = EVERY_SECONDS
            else:
                wait = min(wait * 2, LONGEST_WAIT)
                time.sleep(EVERY_SECONDS)


def receiver(queue: Queue, keys: Dict[str, str], wake: threading.Event):
    known = {sensor.lower() for sensor in keys}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            kind = parse_qs(urlsplit(self.path).query).get("event", [""])[0]
            size = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(size) if 0 < size <= MAX_BODY else b""
            status = 200
            if kind == "up":
                try:
                    sensor, reading = reading_of(json.loads(body))
                    if sensor in known:
                        queue.add(sensor, reading)
                        wake.set()
                    else:
                        log.warning("el nodo %s no tiene clave en la configuracion", sensor)
                except (ValueError, KeyError, TypeError, AttributeError) as error:
                    log.warning("paquete ignorado: %s", error)
                except sqlite3.Error:
                    log.exception("no se pudo guardar la lectura")
                    status = 500
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_args) -> None:
            pass

    return Handler


def main(path: str) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with open(path, encoding="utf-8") as file:
        config = json.load(file)
    folder = os.path.dirname(os.path.abspath(path))
    queue, wake = Queue(os.path.join(folder, config.get("queue", "cola.db"))), threading.Event()
    uploader = Uploader(config["api_url"], config["sensors"], queue)
    threading.Thread(target=uploader.run, args=(wake,), daemon=True).start()
    host, _, port = config.get("listen", "127.0.0.1:8090").rpartition(":")
    log.info("escuchando a ChirpStack en %s:%s, %s lecturas en cola", host, port, len(queue))
    wake.set()
    ThreadingHTTPServer((host, int(port)), receiver(queue, config["sensors"], wake)).serve_forever()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("uso: python3 enviar.py gateway.json")
    main(sys.argv[1])
