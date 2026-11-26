"""Arma informe.html (diagramas incrustados) y lo convierte a PDF con Edge/Chrome headless.

    python hardware/entregable/build_pdf.py <carpeta_con_datos>

<carpeta_con_datos> debe tener solar.svg y rm_profile.json (perfil SRTM finca -> Santa Marta).
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCH = HERE.parent / "schematic"
DATA = Path(sys.argv[1])
BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe"]

SHEETS = [
    ("hoja1_alimentacion", "Hoja 1 de 5", "Entrada 12 V DC, protección y regulador",
     "El fusible PTC y el diodo SS34 protegen contra corto y polaridad invertida; el TVS recorta picos del cable. R1/R2 permiten al ESP32 vigilar la alimentación."),
    ("hoja2_interruptor", "Hoja 2 de 5", "Interruptor de alimentación de sensores",
     "GPIO47 = 0: R3 mantiene Q1 apagado y los sensores sin energía. GPIO47 = 1: Q2 conduce, baja la compuerta de Q1 y aparece +5V_SENS."),
    ("hoja3_sensores", "Hoja 3 de 5", "Acondicionamiento de sensores",
     "pH y oxígeno pasan por aisladores para que no se interfieran en la misma agua. R6/R7 bajan la turbidez de 4.5 V a 3.0 V. El DS18B20 usa 1-Wire con pull-up de 4.7 kΩ."),
    ("hoja4_mcu", "Hoja 4 de 5", "Microcontrolador y radio",
     "Todas las entradas analógicas están en el ADC1 del ESP32-S3, que funciona mientras la radio transmite. GPIO3 se evita por ser pin de arranque."),
    ("hoja5_puente", "Hoja 5 de 5", "Puente LoRa finca → ciudad",
     "Las dos estaciones usan la misma placa que los nodos. El pararrayos coaxial va a la entrada del cable a la casa, con su propia varilla de tierra. En la ciudad no hace falta computador: la placa usa el WiFi de la casa."),
]


def sheet(name, h, t, cap):
    s = (SCH / f"{name}.svg").read_text(encoding="utf8")
    s = re.sub(r'\s(height|width)="[^"]*pt"', "", s, count=2)
    s = s.replace("<svg ", f'<svg role="img" aria-label="{t}" ', 1)
    s = s.replace('font-family="sans"', 'font-family="JetBrains Mono, Consolas, monospace"')
    return (f'<figure class="sheet"><div class="hd"><span>{h}</span><span>{t}</span></div>{s}'
            f'<figcaption>{cap}</figcaption></figure>')


def terrain_svg():
    e = json.loads((DATA / "rm_profile.json").read_text())
    n = len(e)
    D = 6.60
    W, H, L, B, T = 900, 250, 50, 34, 18
    ymin, ymax = 0, 160
    X = lambda i: L + (W - L - 14) * i / (n - 1)
    Y = lambda v: T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin))
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(e))
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Perfil del terreno finca a Santa Marta">']
    for v in range(0, 161, 40):
        s.append(f'<line class="grid" x1="{L}" x2="{W-14}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                 f'<text class="tick" x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end">{v}</text>')
    for k in range(0, 7):
        s.append(f'<text class="tick" x="{L+(W-L-14)*k/D:.1f}" y="{H-B+16}" text-anchor="middle">{k} km</text>')
    s.append(f'<polygon class="ground" points="{X(0):.1f},{Y(0):.1f} {pts} {X(n-1):.1f},{Y(0):.1f}"/>')
    s.append(f'<polyline class="groundline" points="{pts}"/>')
    for h1, cls, lab, dy in ((2, "los", "antenas de 2 m: la loma corta la línea de vista", 18), (25, "los2", "mástil de 25 m: casi despejado", -10)):
        s.append(f'<line class="{cls}" x1="{X(0):.1f}" y1="{Y(e[0]+h1):.1f}" x2="{X(n-1):.1f}" y2="{Y(e[-1]+(2 if h1 == 2 else 15)):.1f}"/>')
        k = int(n * 0.42)
        h2 = 2 if h1 == 2 else 15
        yl = (e[0] + h1) + ((e[-1] + h2) - (e[0] + h1)) * k / (n - 1)
        s.append(f'<text class="{"lbl" if h1 == 2 else "lbl2"}" x="{X(k):.1f}" y="{Y(yl)+dy:.1f}">{lab}</text>')
    pk = max(range(1, n - 1), key=lambda i: e[i])
    s.append(f'<circle class="peak" cx="{X(pk):.1f}" cy="{Y(e[pk]):.1f}" r="4"/>'
             f'<text class="tick" x="{X(pk)+8:.1f}" y="{Y(e[pk])-10:.1f}">loma {e[pk]:.0f} m a 0.8 km</text>')
    s.append(f'<text class="tick" x="{X(0)+4:.1f}" y="{Y(e[0])+38:.1f}">finca {e[0]:.0f} m</text>'
             f'<text class="tick" x="{X(n-1):.1f}" y="{Y(e[-1])-12:.1f}" text-anchor="end">destino {e[-1]:.0f} m</text>')
    s.append(f'<text class="tick" x="{L}" y="10">altura (m s. n. m.)</text></svg>')
    return "".join(s)


def main():
    html = (HERE / "informe.src.html").read_text(encoding="utf8")
    for i, sh in enumerate(SHEETS, 1):
        html = html.replace(f"{{{{SHEET{i}}}}}", sheet(*sh))
    html = html.replace("{{TERRAIN}}", terrain_svg())
    solar = (DATA / "solar.svg").read_text(encoding="utf8").replace('class="chart"', "")
    solar = re.sub(r'<text[^>]*class="needlbl"[^>]*>.*?</text>', "", solar)
    html = html.replace("{{SOLAR}}", solar)
    assert "{{" not in html, re.findall(r"\{\{\w+\}\}", html)
    out_html = HERE / "informe.html"
    out_html.write_text(html, encoding="utf8")
    pdf = HERE / "AquaGuardian_Diseno_Hardware_LoRaWAN.pdf"
    exe = next(b for b in BROWSERS if Path(b).exists())
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=8000", f"--print-to-pdf={pdf}", out_html.resolve().as_uri()],
                   check=True, capture_output=True, timeout=180)
    print(pdf, pdf.stat().st_size)


if __name__ == "__main__":
    main()
