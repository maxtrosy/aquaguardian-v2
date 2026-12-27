# Hardware AquaGuardian (LoRaWAN)

Diseño completo: [`docs/HARDWARE_LORAWAN.md`](../docs/HARDWARE_LORAWAN.md).
Informe de verificación (diagramas, PVGIS, radio, terreno): `verificacion.html` (también publicado como página).

Circuito del nodo alimentado a 12 V desde la casa (esquemático, simulación, ciclo): `circuito.html`.

```
hardware/
├── schematic/               Esquemático en 4 hojas (SVG/PNG) y simulación Falstad
│   ├── generar_esquematico.py   regenera las hojas (pip install schemdraw matplotlib)
│   ├── falstad_nodo.py          regenera la simulación (pip install lzstring)
│   ├── falstad_nodo.txt         Falstad: File > Import From Text
│   └── falstad_nodo_url.txt     enlace directo a la simulación
├── firmware/node/           Nodo de poza (Heltec WiFi LoRa 32 V3, PlatformIO)
│   ├── src/main.cpp         ciclo medir -> enviar -> dormir
│   ├── src/config.h         pines, tiempos y claves LoRaWAN (rellenar)
│   ├── lib/aquanode/        conversiones de sensores y paquete (C puro)
│   ├── test/                pruebas unitarias en el PC
│   ├── diagram.json         circuito para el simulador Wokwi
│   └── wokwi.toml
└── gateway/
    ├── decoder.js           codec para ChirpStack / gateway RAK
    ├── decoder.test.mjs     pruebas del codec (mismo vector que el firmware)
    ├── enviar.py            sube las lecturas a la API; las guarda si no hay internet
    ├── gateway.example.json su configuración: dirección de la API y clave de cada nodo
    └── aquaguardian-gateway.service   para que arranque solo en la Raspberry Pi
```

## Comandos

En `hardware/firmware/node` (requiere [PlatformIO](https://platformio.org/)):

```powershell
pio test -e native
```

```powershell
pio run -e wokwi
```

```powershell
pio run -e heltec_v3 -t upload
```

Pruebas del decodificador, desde la raíz del repo:

```powershell
node --test hardware/gateway/decoder.test.mjs
```

Pruebas del programa que sube las lecturas, contra la API:

```powershell
cd apps/api
pytest -q tests/test_gateway.py
```

Cómo instalarlo: [sección 8 del diseño](../docs/HARDWARE_LORAWAN.md#8-del-gateway-a-la-api).

## Simulación en Wokwi

1. Instalar la extensión **Wokwi Simulator** en VS Code.
2. `pio run -e wokwi`
3. Abrir `hardware/firmware/node/diagram.json` y pulsar Play.
4. Los potenciómetros imitan las sondas de pH, oxígeno, turbidez y el voltaje de batería; el DS18B20 permite fijar la temperatura. El monitor serial imprime los valores y el paquete en hex cada 10 s.

Wokwi no simula el SX1262: en el entorno `wokwi` el firmware se compila con `-DSIMULATION` y no usa la radio.

## Antes de flashear un nodo real

- Crear el dispositivo en el network server (AU915, sub-banda 2, LoRaWAN 1.0.x, OTAA) y copiar DevEUI, JoinEUI y AppKey en `src/config.h`. No subir claves reales al repo.
- Calibrar pH (buffers 7.0 y 4.0) y oxígeno (aire saturado) y guardar los voltajes en NVS (`aqcal`: `ph7`, `ph4`, `do_mv`, `do_t`).
