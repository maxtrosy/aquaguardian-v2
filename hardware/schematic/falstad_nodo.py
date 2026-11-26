"""Genera la simulación del nodo para el simulador de circuitos Falstad (circuitjs).

    pip install lzstring
    python hardware/schematic/falstad_nodo.py

Escribe falstad_nodo.txt (File > Import From Text en falstad.com/circuit) y imprime
un enlace que abre la simulación directamente.

Qué simula:
  - 12 V llegando por el cable desde la casa (50 m, 1.2 ohm ida y vuelta) con diodo de polaridad
  - divisor 100k/22k que mide la entrada en GPIO2
  - interruptor de sensores: GPIO47 -> 2N7002 -> AO3401 -> riel +5V_SENS (carga de 100 mA)
  - sensor de turbidez (potenciómetro 0-5 V) y divisor 10k/20k hacia GPIO6
"""
from pathlib import Path

import lzstring

OUT = Path(__file__).parent

LINES = [
    "$ 1 0.000005 10.2 50 5 50 5e-11",
    # ---- entrada 12 V ----
    "R 64 48 64 16 0 0 40 12 0 0 0.5",
    "r 64 48 64 112 0 1.2",                 # cable 50 m
    "d 64 112 64 176 2 default",            # D1 polaridad
    "207 64 176 16 176 4 V12",
    "c 64 176 64 240 0 0.0001 0",           # C1
    "g 64 240 64 272 0 0",
    # ---- divisor de medición ----
    "207 160 96 160 64 4 V12",
    "r 160 96 160 176 0 100000",
    "r 160 176 160 256 0 22000",
    "g 160 256 160 288 0 0",
    "207 160 176 208 176 4 ADC_GPIO2",
    # ---- riel 5 V (salida del buck) ----
    "R 448 48 448 16 0 0 40 5 0 0 0.5",
    "w 448 48 448 80 0",
    "w 448 80 384 80 0",
    "r 384 80 384 128 0 100000",            # R3 pull-up
    "w 384 128 416 128 0",
    "207 384 128 352 128 4 GATE_Q1",
    "f 416 128 448 128 1 1.0 8",           # Q1 P-MOSFET (flag 1 = canal P), Rds bajo como el AO3401
    "w 448 80 448 112 0",
    "w 448 144 448 192 0",
    "207 448 192 496 192 4 SENS_5V",
    "r 448 192 448 272 0 50",               # carga de los sensores ~100 mA
    "g 448 272 448 304 0 0",
    # ---- Q2 controlado por GPIO47 ----
    "w 384 128 384 208 0",
    "f 352 224 384 224 0 1.5 0.2",          # Q2 N-MOSFET
    "g 384 240 384 272 0 0",
    "L 256 224 208 224 0 1 false 3.3 0",    # GPIO47
    "207 256 224 256 192 4 GPIO47",
    "r 256 224 304 224 0 1000",             # R4
    "w 304 224 352 224 0",
    "r 304 224 304 288 0 100000",           # R5
    "g 304 288 304 320 0 0",
    # ---- turbidez ----
    "207 576 96 576 64 4 SENS_5V",
    "174 576 96 576 224 1 10000 0.18 Turbidez",
    "g 576 224 576 256 0 0",
    "r 592 160 672 160 0 10000",            # R6
    "r 672 160 672 240 0 20000",            # R7
    "g 672 240 672 272 0 0",
    "207 672 160 720 160 4 ADC_GPIO6",
]


def main():
    text = "\n".join(LINES) + "\n"
    (OUT / "falstad_nodo.txt").write_text(text, encoding="utf8")
    ctz = lzstring.LZString().compressToEncodedURIComponent(text)
    url = "https://www.falstad.com/circuit/circuitjs.html?ctz=" + ctz
    (OUT / "falstad_nodo_url.txt").write_text(url + "\n", encoding="utf8")
    print(url)


if __name__ == "__main__":
    main()
