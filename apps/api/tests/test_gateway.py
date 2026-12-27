"""El programa de la Raspberry Pi, contra la API de verdad: de un paquete de radio a una lectura."""

import base64
import importlib.util
import json
import threading
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[3] / "hardware" / "gateway" / "enviar.py"
spec = importlib.util.spec_from_file_location("enviar", SOURCE)
gateway = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gateway)

NODE = "70b3d57ed0000001"


def packet(temperature=2715, ph=742, oxygen=612, turbidity=235, millivolts=12900, failed=0) -> bytes:
    fields = [value.to_bytes(2, "big", signed=value < 0) for value in (temperature, ph, oxygen, turbidity, millivolts)]
    return b"".join(fields) + bytes([failed])


def event(data=None, minutes=0, node=NODE, **changes) -> dict:
    """Con la forma de un evento "up" de ChirpStack v4, nanosegundos incluidos."""
    moment = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    return {
        "time": moment.strftime("%Y-%m-%dT%H:%M:%S.%f") + "242+00:00",
        "deviceInfo": {"devEui": node, "deviceName": "Nodo norte"},
        "fPort": 2,
        "data": base64.b64encode(data or packet()).decode(),
        "rxInfo": [{"gatewayId": "a", "rssi": -109, "snr": -3.2}, {"gatewayId": "b", "rssi": -97, "snr": 4}],
        **changes,
    }


@pytest.fixture
def queue(tmp_path):
    queue = gateway.Queue(str(tmp_path / "cola.db"))
    yield queue
    queue.close()


@pytest.fixture
def key(api):
    return api.post("/edge/devices", "duena", json={"device_id": "nodo-01", "pond_id": "norte"}).json()["key"]


def sender(api, calls=None):
    def post(url, key, body):
        path = url.removeprefix("https://api.example")
        response = api.post(path, headers={"X-Device-Key": key}, json=body)
        if calls is not None:
            calls.append(len(body["readings"]))
        return response.status_code, response.json()
    return post


def fill(queue, *events):
    for item in events:
        queue.add(*gateway.reading_of(item))


def test_packet_is_read_like_the_official_decoder():
    # Mismo vector que decoder.test.mjs y que el firmware.
    assert gateway.decode(bytes.fromhex("0a9b02e6026400eb335e00")) == {
        "temperature": 27.15, "ph": 7.42, "oxygen": 6.12, "turbidity": 23.5, "voltage": 13.15,
    }
    assert gateway.decode(packet(temperature=-150))["temperature"] == -1.5
    broken = gateway.decode(packet(failed=0x0F))
    assert [broken[name] for name in ("temperature", "ph", "oxygen", "turbidity")] == [None] * 4
    with pytest.raises(ValueError):
        gateway.decode(b"corto")


def test_from_the_radio_to_the_pond(api, queue, key):
    fill(queue, event(minutes=5), event(packet(failed=0x02), minutes=0))
    uploader = gateway.Uploader("https://api.example/", {NODE.upper(): key}, queue, sender(api))
    assert uploader.upload() is True
    assert len(queue) == 0
    first, second = api.get("/history/norte", "duena").json()
    assert (first["temperature"], first["oxygen"], first["ammonia"]) == (27.15, 6.12, None)
    assert (second["oxygen"], second["ph"]) == (None, 7.42)
    device = api.get("/edge/devices/nodo-01", "duena").json()
    assert (device["voltage"], device["signal_dbm"], device["is_online"]) == (12.9, -97, True)


def test_without_internet_nothing_is_lost_or_repeated(api, queue, key):
    fill(queue, *[event(minutes=5 * i) for i in range(12)])
    down = gateway.Uploader("https://api.example", {NODE: key}, queue, lambda *_: (None, {}))
    assert down.upload() is False
    assert len(queue) == 12

    # La API guardo todo pero la respuesta se perdio en el camino: se envia otra vez.
    calls = []
    real = sender(api, calls)
    lost = gateway.Uploader("https://api.example", {NODE: key}, queue, lambda *args: (real(*args), (None, {}))[1])
    assert lost.upload() is False
    assert gateway.Uploader("https://api.example", {NODE: key}, queue, real).upload() is True
    assert calls == [12, 12]
    assert (len(queue), len(api.get("/history/norte", "duena").json())) == (0, 12)


def test_a_wrong_key_does_not_stop_the_other_nodes(api, queue, key):
    fill(queue, event(node="0" * 16), event())
    keys = {"0" * 16: "agd_vieja", NODE: key}
    assert gateway.Uploader("https://api.example", keys, queue, sender(api)).upload() is False
    assert len(queue) == 1
    assert len(api.get("/history/norte", "duena").json()) == 1


def test_a_reading_the_api_will_never_accept_leaves_the_queue(api, queue, key):
    # Todas las sondas fallaron: no hay nada que guardar.
    fill(queue, event(packet(failed=0x0F)), event(minutes=1))
    assert gateway.Uploader("https://api.example", {NODE: key}, queue, sender(api)).upload() is True
    assert (len(queue), len(api.get("/history/norte", "duena").json())) == (0, 1)


def test_long_queues_go_up_in_parts(api, queue, key):
    fill(queue, *[event(minutes=i) for i in range(450)])
    calls = []
    assert gateway.Uploader("https://api.example", {NODE: key}, queue, sender(api, calls)).upload() is True
    assert calls == [200, 200, 50]


def test_queue_survives_a_restart(tmp_path):
    path = str(tmp_path / "cola.db")
    queue = gateway.Queue(path)
    fill(queue, event(minutes=60 * 24 * 95), event())
    queue.close()
    again = gateway.Queue(path)
    assert (len(again), again.forget_old(), len(again)) == (2, 1, 1)
    again.close()


def test_receives_what_chirpstack_sends(queue):
    wake = threading.Event()
    server = ThreadingHTTPServer(("127.0.0.1", 0), gateway.receiver(queue, {NODE: "x"}, wake))
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def deliver(kind, body):
        url = "http://127.0.0.1:{0}/?event={1}".format(server.server_port, kind)
        request = urllib.request.Request(url, data=body, method="POST")
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status

    try:
        assert deliver("up", json.dumps(event()).encode()) == 200
        assert (len(queue), wake.is_set()) == (1, True)
        for kind, body in (
            ("join", b"{}"), ("up", b"no es json"), ("up", b"[]"), ("up", json.dumps(event(fPort=5)).encode()),
            ("up", json.dumps(event(node="f" * 16)).encode()), ("up", json.dumps(event(data=b"corto")).encode()),
        ):
            assert deliver(kind, body) == 200
        assert len(queue) == 1
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("text", [None, "", "ayer", "2026-12-24T10:00:00"])
def test_a_packet_without_a_usable_time_is_from_now(text):
    moment = datetime.fromisoformat(gateway.moment_of(text))
    assert abs(datetime.now(timezone.utc) - moment) < timedelta(seconds=5)
