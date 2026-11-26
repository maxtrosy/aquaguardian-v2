"""Genera el esquemático del nodo AquaGuardian (4 hojas) con schemdraw.

    pip install schemdraw matplotlib
    python hardware/schematic/generar_esquematico.py

Salida: hardware/schematic/hoja1_alimentacion.svg ... hoja4_mcu.svg (y .png)
Las redes entre hojas se unen por nombre (+12V, +5V, +5V_SENS, 3V3, GPIOx), como en KiCad.
"""
from pathlib import Path

import schemdraw
import schemdraw.elements as elm

OUT = Path(__file__).parent


def net(d, xy, name, side="right"):
    """Etiqueta de red: punto abierto con el nombre."""
    dot = elm.Dot(open=True).at(xy)
    dot.label(name, loc=side, fontsize=11, color="#b06000")
    return dot


def hoja_alimentacion(d):
    d += (j := elm.Dot(open=True).label("J1 +12V\n(cable desde\nla casa)", loc="left", fontsize=10))
    d += elm.Fuse().right().label("F1\nPTC 0.5 A", loc="top")
    d += elm.Schottky().right().label("D1 SS34\npolaridad", loc="top")
    d += (a := elm.Dot())
    d += elm.Line().right().length(2.6)
    d += (b := elm.Dot())
    d += elm.Line().right().length(2.6)
    d += (c := elm.Dot())
    d += elm.Line().right().length(2.5)
    d += (u1 := elm.Ic(
        pins=[elm.IcPin(name="VIN", side="left"),
              elm.IcPin(name="GND", side="bot"),
              elm.IcPin(name="VOUT", side="right")],
        size=(4, 2.6), pinlblsize=9, label="U1  buck 12→5 V", lblsize=10, lblofst=0.7).theta(0).anchor("VIN"))
    d += elm.Label().at((u1.GND[0], u1.GND[1] - 1.6)).label("MP1584, 1 A", loc="right", fontsize=9)
    d += elm.Ground().at(u1.GND)
    d += elm.Line().right().at(u1.VOUT).length(1)
    d += (o := elm.Dot())
    d += elm.Capacitor(polar=True).down().at(o.center).label("C2\n100 µF", loc="bot")
    d += elm.Ground()
    d += elm.Line().right().at(o.center).length(1)
    net(d, d.here, "+5V")
    # protección y filtro
    d += elm.Zener().down().at(a.center).reverse().label("D2\nSMBJ15A", loc="bot")
    d += elm.Ground()
    d += elm.Capacitor(polar=True).down().at(b.center).label("C1\n100 µF\n25 V", loc="bot")
    d += elm.Ground()
    # monitor de alimentación
    d += elm.Resistor().down().at(c.center).label("R1\n100k", loc="bot")
    d += (t := elm.Dot())
    d += elm.Resistor().down().label("R2\n22k", loc="bot")
    d += elm.Ground()
    d += elm.Line().right().at(t.center).length(1.4)
    d += (t2 := elm.Dot())
    d += elm.Capacitor().down().label("C3\n100 nF", loc="bot")
    d += elm.Ground()
    d += elm.Line().right().at(t2.center).length(1.2).color("#0f6e7c")
    net(d, d.here, "GPIO2 (V_IN ÷ 5.55)")
    d += elm.Dot(open=True).at((j.center[0], j.center[1] - 4.5)).label("J1 GND", loc="left", fontsize=10)
    d += elm.Line().down().length(1)
    d += elm.Ground()


def hoja_interruptor(d):
    d += elm.Dot(open=True).at((0, 0)).label("+5V", loc="top", fontsize=11, color="#b06000")
    d += elm.Line().down().length(1)
    d += (top := elm.Dot())
    # PFet invertido: fuente arriba, drenador abajo, compuerta a la izquierda
    d += (q1 := elm.PFet(bulk=False).theta(0).reverse().anchor("source").at(top.center))
    d += elm.Label().at((q1.source[0] + 0.5, q1.source[1] - 0.75)).label("Q1 AO3401\nP-MOSFET", loc="right", fontsize=10)
    d += elm.Line().down().at(q1.drain).length(1)
    d += (s := elm.Dot())
    d += elm.Line().right().at(s.center).length(2.5)
    net(d, d.here, "+5V_SENS")
    d += elm.Capacitor().down().at(s.center).label("C4\n10 µF", loc="bot")
    d += elm.Ground()
    # pull-up de compuerta (Q1 apagado por defecto)
    xg = top.center[0] - 3.5
    d += elm.Line().left().at(top.center).tox(xg)
    d += elm.Resistor().down().toy(q1.gate).label("R3\n100k", loc="bot")
    d += (g := elm.Dot())
    d += elm.Line().right().at(g.center).tox(q1.gate)
    # Q2 tira de la compuerta a GND cuando GPIO47 = 1
    d += elm.Line().down().at(g.center).length(1.5)
    d += (q2 := elm.NFet(bulk=False).theta(0).reverse().anchor("drain"))
    d += elm.Label().at((q2.drain[0] + 0.4, q2.drain[1] - 0.75)).label("Q2 2N7002", loc="right", fontsize=10)
    d += elm.Ground().at(q2.source)
    d += elm.Line().left().at(q2.gate).length(0.8)
    d += (gg := elm.Dot())
    d += elm.Resistor().left().label("R4 1k", loc="top")
    d += elm.Line().left().length(0.5).color("#0f6e7c")
    net(d, d.here, "GPIO47 (SENSOR_EN)", side="left")
    d += elm.Resistor().down().at(gg.center).label("R5\n100k", loc="bot")
    d += elm.Ground()


def fila_aislada(d, y, sensor, iso, gpio):
    d += elm.Line().at((0, y)).right().length(0)
    d += (s := elm.Ic(pins=[elm.IcPin(name="", anchorname="OUT", side="right"), elm.IcPin(name="", anchorname="V", side="top"), elm.IcPin(name="", anchorname="G", side="bot")],
                      size=(3, 1.4), label=sensor, lblsize=10).theta(0).at((0, y)).anchor("OUT"))
    d += elm.Line().right().at(s.OUT).length(1.2)
    d += (i := elm.Ic(pins=[elm.IcPin(name="", anchorname="IN", side="left"), elm.IcPin(name="", anchorname="OUT", side="right"),
                            elm.IcPin(name="", anchorname="VCC", side="top"), elm.IcPin(name="", anchorname="GND", side="bot")],
                      size=(2.6, 1.4), label=iso, lblsize=10).theta(0).anchor("IN"))
    d += elm.Line().right().at(i.OUT).length(1.6).color("#0f6e7c")
    net(d, d.here, gpio)
    d += elm.Line().up().at(i.VCC).length(0.5)
    net(d, d.here, "+5V_SENS", side="top")
    d += elm.Ground().at(i.GND)
    d += elm.Line().up().at(s.V).length(0.5)
    d += elm.Dot(open=True).label("aislado", loc="top", fontsize=9)
    d += elm.Ground().at(s.G)


def hoja_sensores(d):
    fila_aislada(d, 0, "Placa pH V2\n+ sonda SEN0169", "Aislador\nDFR0504", "GPIO4 (pH)")
    fila_aislada(d, -4.2, "Placa OD\nSEN0237", "Aislador\nDFR0504", "GPIO5 (OD)")
    # turbidez
    y = -8.6
    d += (s := elm.Ic(pins=[elm.IcPin(name="", anchorname="OUT", side="right"), elm.IcPin(name="", anchorname="V", side="top"), elm.IcPin(name="", anchorname="G", side="bot")],
                      size=(3, 1.4), label="Turbidez\nSEN0189\n(0–4.5 V)", lblsize=10).theta(0).at((0, y)).anchor("OUT"))
    d += elm.Line().up().at(s.V).length(0.5)
    net(d, d.here, "+5V_SENS", side="top")
    d += elm.Ground().at(s.G)
    d += elm.Resistor().right().at(s.OUT).label("R6 10k", loc="top")
    d += (t := elm.Dot())
    d += elm.Line().right().length(2.0).color("#0f6e7c")
    net(d, d.here, "GPIO6 (turbidez)")
    d += elm.Resistor().down().at(t.center).label("R7\n20k", loc="bot")
    d += elm.Ground()
    d += elm.Line().right().at(t.center).length(1.0)
    d += elm.Capacitor().down().label("C5\n100 nF", loc="bot")
    d += elm.Ground()
    # temperatura
    y = -13.2
    d += (s := elm.Ic(pins=[elm.IcPin(name="", anchorname="DQ", side="right"), elm.IcPin(name="", anchorname="VDD", side="top"), elm.IcPin(name="", anchorname="GND", side="bot")],
                      size=(3, 1.4), label="DS18B20\nsumergible", lblsize=10).theta(0).at((0, y)).anchor("DQ"))
    d += elm.Ground().at(s.GND)
    d += elm.Line().up().at(s.VDD).length(0.5)
    net(d, d.here, "3V3", side="top")
    d += elm.Line().right().at(s.DQ).length(1.5)
    d += (p := elm.Dot())
    d += elm.Line().right().length(2.7).color("#0f6e7c")
    net(d, d.here, "GPIO7 (1-Wire)")
    d += elm.Resistor().up().at(p.center).label("R8\n4.7k", loc="bot")
    net(d, d.here, "3V3", side="top")


def hoja_mcu(d):
    left = [("5V", "+5V"), ("GND", "GND"), ("3V3", "3V3"), ("GPIO2", "V_IN/5.55")]
    right = [("GPIO4", "pH"), ("GPIO5", "OD"), ("GPIO6", "turbidez"), ("GPIO7", "1-Wire"), ("GPIO47", "SENSOR_EN")]
    pins = [elm.IcPin(name=n, side="left") for n, _ in left] + [elm.IcPin(name=n, side="right") for n, _ in right]
    pins += [elm.IcPin(name="ANT", side="top")]
    d += (u := elm.Ic(pins=pins, size=(5, 6), pinlblsize=11).theta(0))
    d += elm.Label().at((u.ANT[0], u.ANT[1] - 6.9)).label("U2  Heltec WiFi LoRa 32 V3 · ESP32-S3 + SX1262 · 915 MHz", fontsize=11)
    for n, lab in left:
        d += elm.Line().left().at(getattr(u, n)).length(1)
        if n == "GND":
            d += elm.Ground()
        else:
            net(d, d.here, "+5V" if n == "5V" else ("3V3 (sale)" if n == "3V3" else "desde R1/R2"), side="left")
    for n, lab in right:
        d += elm.Line().right().at(getattr(u, n)).length(1).color("#0f6e7c")
        net(d, d.here, lab)
    d += elm.Line().up().at(u.ANT).length(0.8)
    d += elm.Antenna().label("u.FL → SMA\nantena 915 MHz 2–3 dBi", loc="right", fontsize=10)


def caja(label, w=3.4, h=1.6, sides="LR"):
    nombres = {"L": "left", "R": "right", "B": "bot", "T": "top"}
    pins = [elm.IcPin(name="", anchorname=k, side=nombres[k]) for k in sides]
    return elm.Ic(pins=pins, size=(w, h), label=label, lblsize=10, plblsize=0, pinspacing=1).theta(0)


def estacion(d, y, titulo, fuente, fuente_lbl, enlace_lbl, notas):
    d += (f := caja(fuente, w=3.2, sides="R").at((0, y)).anchor("R"))
    d += elm.Label().at((f.R[0] - 3.2, y + 2.3)).label(titulo, loc="center", halign="left", fontsize=11, color="#0e6977")
    d += elm.Line().right().at(f.R).length(2.6).label(fuente_lbl, loc="top", fontsize=9)
    d += (u := caja("U3 Heltec WiFi\nLoRa 32 V3\nSX1262 · 915 MHz", w=3.6, h=1.8).anchor("L"))
    d += elm.Line().right().at(u.R).length(2.4).label("pigtail\nu.FL → N", loc="top", fontsize=9)
    d += (p := caja("Pararrayos\ncoaxial N", w=2.6, h=1.4, sides="LRB").anchor("L"))
    d += elm.Line().down().at(p.B).length(0.6)
    d += elm.Ground().label("tierra", loc="right", fontsize=9)
    d += elm.Line().right().at(p.R).length(2.8).label("LMR-400\n≤ 10 m", loc="top", fontsize=9)
    d += elm.Line().up().length(0.8)
    d += elm.Antenna().label(enlace_lbl, loc="right", fontsize=10)
    d += elm.Label().at((f.R[0] - 3.2, y - 2.0)).label(notas, loc="center", halign="left", fontsize=9, color="#5b6d71")


def hoja_puente(d):
    estacion(d, 0, "ESTACIÓN FINCA · transmisor (casa de la finca)",
             "Raspberry Pi\n(cola SQLite)", "USB: 5 V +\nserie 115200",
             "Yagi\n915 MHz\n9–12 dBi\nmástil\n10–25 m",
             "envía cada medición (12 B, SF9);\nla borra de la cola solo al recibir confirmación")
    estacion(d, -7.5, "ESTACIÓN CIUDAD · receptor (casa en Santa Marta)",
             "Fuente USB\n5 V 2 A", "USB: 5 V",
             "Yagi\n915 MHz\n9–12 dBi\ntecho",
             "WiFi 2.4 GHz → router → internet → POST a la API;\nconfirma a la finca solo tras HTTP 200")


SHEETS = [
    ("hoja1_alimentacion", "Hoja 1 · Entrada 12 V DC, protección y regulador", hoja_alimentacion),
    ("hoja2_interruptor", "Hoja 2 · Interruptor de alimentación de sensores", hoja_interruptor),
    ("hoja3_sensores", "Hoja 3 · Acondicionamiento de sensores", hoja_sensores),
    ("hoja4_mcu", "Hoja 4 · Microcontrolador y radio", hoja_mcu),
    ("hoja5_puente", "Hoja 5 · Puente LoRa finca → ciudad", hoja_puente),
]


def build(backend):
    schemdraw.use(backend)
    for name, title, fn in SHEETS:
        with schemdraw.Drawing(show=False) as d:
            d.config(fontsize=11, unit=2.5, lw=1.4)
            fn(d)
        d.save(str(OUT / f"{name}.{'svg' if backend == 'svg' else 'png'}"), **({} if backend == "svg" else {"dpi": 110}))
        print("ok", name, backend)


if __name__ == "__main__":
    build("matplotlib")
    build("svg")
