# AquaGuardian — Diseño de hardware LoRaWAN para finca sin internet

> Sitio: Plus Code `6V22+8R Santa Marta, Magdalena` ≈ **11.201° N, 74.148° W** (piedemonte de la Sierra Nevada, entre Santa Marta y Minca).
> Coordenada decodificada del Plus Code: verificar en sitio con GPS del celular. Altitud según el modelo de terreno de PVGIS: **113 m s. n. m.** (zona cálida: pensar en tilapia/cachama y en agua a 27–30 °C, que retiene poco oxígeno).
>
> Firmware, simulación Wokwi, decodificador y verificaciones (PVGIS, radio, terreno): carpeta [`hardware/`](../hardware/).

---

## 1. Qué tiene que medir el hardware (según el backend)

El endpoint `POST /edge/readings` (`apps/api/app/schemas/measurement.py`) recibe:

| Campo | Obligatorio | Cómo se obtiene |
|---|---|---|
| `X-Device-Key` | sí | clave del nodo; el puente la busca por su DevEUI y la API ya sabe de qué estanque es |
| `measured_at` | recomendado | hora en que el gateway oyó el paquete |
| `temperature` (°C) | no, `null` si falló | sensor en línea |
| `ph` | no, `null` si falló | sensor en línea |
| `oxygen` (mg/L) | no en el schema, **crítico en la práctica** | sensor en línea |
| `turbidity` (NTU) | no, `null` si falló | sensor en línea |
| `ammonia`, `nitrite` (mg/L) | no | **kit manual** semanal (no hay sensores en línea baratos ni confiables) |

---

## 2. Las pozas

| Poza | Medidas (L × A × P) | Área | Volumen |
|---|---|---|---|
| Poza 1 | 6.95 × 4.80 × 1.00 m | 33.4 m² | **33.4 m³** |
| Poza 2 | 5.90 × 3.36 × 0.75 m | 19.8 m² | **14.9 m³** |
| Poza 3 | 9.30 × 3.40 × 0.90 m | 31.6 m² | **28.5 m³** |
| **Total** | | 84.8 m² | **76.7 m³** |

Implicaciones:
- Son pozas pequeñas y someras: **un punto de medición por poza basta**.
- La Poza 2 (15 m³, 75 cm) es la más sensible: se calienta y pierde oxígeno más rápido. Debe tener la alarma de OD más estricta.
- Profundidad del sensor: **35–50 cm** bajo la superficie, a ≥1 m de la entrada de agua y del aireador (si lo hay), para medir el agua "promedio" de la poza y no la del chorro.

---

## 3. Arquitectura general

El problema real no es la distancia (las pozas seguramente están a menos de 500 m de la casa, y LoRa alcanza varios km), sino que **no hay internet**. Por eso el sistema se diseña para **funcionar 100 % local** y subir datos a la nube solo cuando haya conexión (store & forward).

```mermaid
flowchart LR
  subgraph Pozas
    N1[Nodo LoRaWAN<br/>Poza 1]
    N2[Nodo LoRaWAN<br/>Poza 2]
    N3[Nodo LoRaWAN<br/>Poza 3]
  end
  subgraph Casa["Casa de la finca"]
    GW[Gateway LoRaWAN<br/>915 MHz + network server local]
    PI[Raspberry Pi<br/>puente + cola SQLite + dashboard local]
    AL[Alarma local<br/>sirena / baliza]
    WIFI[WiFi local<br/>para ver el dashboard]
  end
  CLOUD[(API AquaGuardian<br/>Render + Neon)]

  N1 -- LoRa --> GW
  N2 -- LoRa --> GW
  N3 -- LoRa --> GW
  GW -- MQTT --> PI
  PI --> AL
  PI --> WIFI
  PI -. cuando haya enlace:<br/>Starlink / 4G / radioenlace .-> CLOUD
```

Flujo:
1. Cada nodo mide cada 10 min y envía un paquete LoRaWAN de 11 bytes. El nodo no tiene reloj: de 22:00 a 06:00, cuando el OD cae, la Raspberry Pi le manda un downlink (puerto 3, 1 byte) para bajar el intervalo a 5 min, y en la mañana lo regresa a 10.
2. El gateway recibe y su **network server integrado** (o ChirpStack) decodifica y publica por MQTT. No necesita internet.
3. La Raspberry Pi:
   - guarda cada medición en SQLite con su hora real,
   - evalúa umbrales críticos localmente (OD bajo, temperatura alta) y **activa la alarma en la casa** — sin internet nadie recibiría un correo o push,
   - sirve un dashboard por WiFi local,
   - cuando hay enlace, envía la cola a `POST /measurements` de la API en la nube.

### Banda de frecuencia
Colombia usa la banda **902–928 MHz**. Configurar LoRaWAN en **AU915** (plan usado en Colombia; verificar la resolución vigente de la ANE). Todo el hardware debe comprarse en versión **915 MHz** — **no comprar versiones 868 MHz (Europa) ni 433 MHz**.

---

## 4. El nodo de cada poza

Hay dos caminos. **Recomendado: Opción A** (menos mantenimiento y casi sin programar firmware).

### Opción A — Industrial RS485 (recomendada)

Sensores con salida RS485/Modbus a 12 V, todos colgados del mismo bus, leídos por un nodo LoRaWAN que ya trae RS485.

| Componente | Ejemplo | Precio aprox. (USD) |
|---|---|---|
| Nodo LoRaWAN con RS485 | Dragino RS485-LN (915 MHz) o RAK WisBlock (RAK4631 + RAK5802) | 60–90 |
| Oxígeno disuelto **óptico** + temperatura, RS485 | sensor OD luminiscente Modbus (sin membrana ni electrolito) | 250–450 |
| pH industrial RS485 con compensación de temp. | electrodo pH Modbus 0–14 | 100–200 |
| Turbidez RS485 | sensor turbidez Modbus 0–1000 NTU | 150–300 |
| Caja IP67 + prensaestopas + desecante | | 25–40 |
| Panel solar 20 W | | 25–35 |
| Batería LiFePO4 12 V 7 Ah | | 40–60 |
| Controlador de carga para LiFePO4 | | 15–40 |
| Soporte (tubo PVC 2", abrazaderas) | | 15 |
| **Total por poza** | | **≈ 700 – 1 200** |

Ventajas: el OD óptico no requiere cambiar membranas; RS485 tolera cables largos (hasta cientos de metros); el bus aísla mejor los sensores que las placas analógicas; se configura por comandos AT, sin escribir firmware.

### Opción B — DIY económica (para prototipo / aprender)

| Componente | Ejemplo | Precio aprox. (USD) |
|---|---|---|
| Microcontrolador LoRa | Heltec WiFi LoRa 32 V3 (915) o RAK WisBlock RAK4631 | 20–40 |
| Temperatura | DS18B20 sumergible | 3–5 |
| pH | DFRobot Gravity pH V2 + **sonda industrial** (SEN0169-V2) | 60–90 |
| Oxígeno disuelto | DFRobot Gravity OD galvánico (SEN0237) | 170–200 |
| Turbidez | DFRobot SEN0189 **encapsulada en resina** (no es sumergible de fábrica) | 10–15 |
| Aisladores de señal | DFRobot DFR0504 × 2 (pH y OD) | 30 |
| Caja IP67, panel 10 W, LiFePO4 pequeña, controlador | | 80–120 |
| **Total por poza** | | **≈ 380 – 500** |

Cuidado con la Opción B:
- **Sin aisladores, pH y OD en la misma agua se interfieren** y dan lecturas falsas.
- La sonda de OD galvánica requiere cambiar membrana/electrolito cada 1–3 meses.
- La turbidez SEN0189 está pensada para laboratorio; en poza da lecturas indicativas, no precisas.
- Hay que escribir el firmware (Arduino + librería LMIC/RadioLib o RUI3 de RAK).

### Ciclo de trabajo del nodo
1. Despierta (cada 10 min, 5 min de noche).
2. Enciende los sensores con un MOSFET/relé (no quedan alimentados todo el tiempo).
3. Espera estabilización (~30–60 s, sobre todo pH y OD).
4. Lee 5 muestras y toma la mediana.
5. Envía el paquete LoRaWAN (SF7–SF9, sin confirmación).
6. Apaga sensores y vuelve a dormir.

### Presupuesto de energía (Opción A, el caso más exigente)
- Sensores encendidos: ~150 mA @ 12 V = 1.8 W durante 60 s cada 10 min → **≈ 0.2 W promedio ≈ 4.8 Wh/día**.
- Cálculo más fino (`hardware/`): opción A ≈ 5.2 Wh/día midiendo cada 10 min y ≈ 10.3 Wh/día cada 5 min todo el día; opción B ≈ 1.1–2.1 Wh/día.
- **Verificado con PVGIS** (datos satelitales 2005–2015 del sitio, panel a 15° al sur): promedio mensual entre 5.1 y 7.0 h de sol pico; el peor mes de la serie dio 3.5 h. Con 10.3 Wh/día, un panel de 10 W ya cubre el año; se recomienda **20 W** por sombra de árboles y suciedad.
- Autonomía: la LiFePO4 de 12 V 7 Ah (≈ 84 Wh) da ~5 días sin sol en el peor caso y ~2 semanas midiendo cada 10 min.

---

## 5. Gateway y servidor local (en la casa)

| Componente | Ejemplo | Precio aprox. (USD) |
|---|---|---|
| Gateway LoRaWAN 8 canales, 915 MHz, con network server integrado | RAK7268V2 (interior) o RAK7289V2 (exterior IP67) | 200–450 |
| Antena exterior 915 MHz 5–6 dBi + cable LMR-400 corto | | 40–70 |
| Protector de sobretensión (pararrayos coaxial) + varilla de tierra | | 30–50 |
| Raspberry Pi 4/5 (4 GB) + microSD industrial o SSD | | 90–130 |
| Sirena/baliza 12 V + módulo relé | | 15–25 |
| UPS 600–850 VA o fuente 12 V con LiFePO4 de respaldo | | 60–150 |
| Protector de sobretensiones para la red eléctrica | | 15–30 |

Alternativa en una sola caja: Raspberry Pi + concentrador RAK2287/RAK5146 + ChirpStack. Más barato, pero más trabajo de instalación.

**Antena:** ponerla en un mástil lo más alto posible (techo + 3–6 m), con línea de vista a las pozas. La vegetación densa y la humedad atenúan la señal; la altura lo compensa. Con antena alta, SF7–SF8 alcanza de sobra a distancias de finca.

**Pararrayos:** la Sierra Nevada tiene alta actividad eléctrica. El protector coaxial y la puesta a tierra **no son opcionales**.

### Energía de la casa (la finca tiene red eléctrica)
- Gateway (~5 W) + Raspberry Pi (~4 W) + sirena en reposo ≈ **10 W continuos ≈ 240 Wh/día**: se alimentan de la red, sin paneles.
- **UPS obligatorio.** En la zona rural del Magdalena los cortes de luz son frecuentes. Un corte también apaga bombas y aireadores, justo cuando el oxígeno empieza a caer. Por eso el gateway, la Pi y la sirena tienen que seguir funcionando sin luz:
  - Opción simple: UPS de 600–850 VA (≈ 1–2 h para 10 W; varias horas si se quita la carga de pantalla/router).
  - Opción más autónoma: fuente 12 V con respaldo (cargador + LiFePO4 12 V 20 Ah ≈ 20 h). El gateway y la Pi funcionan a 12 V con convertidores DC-DC, sin pasar por el inversor del UPS, que desperdicia energía.
- **Detectar el corte de luz:** conectar a un GPIO de la Pi un sensor de presencia de red (un cargador de 5 V con optoacoplador, o la señal USB del UPS con NUT). Si se va la luz, la Pi activa la alarma de inmediato, sin esperar a que baje el oxígeno.
- Protector de sobretensiones / regulador para el gateway y la Pi: la red rural tiene picos y bajones, sobre todo con tormentas.

### ¿Y los nodos de las pozas? — decisión: 12 V DC desde la casa, sin paneles
Los nodos **no llevan panel solar ni batería**. Reciben **12 V DC** por cable desde la casa:
- En la casa: cargador 12 V 3 A + LiFePO4 12 V 20 Ah (fuente con respaldo). Con 3 nodos da ≈ 7 días sin luz.
- Cable de exteriores 2×1.5 mm² enterrado en tubo. A 200 m la caída es < 0.8 V; el regulador del nodo acepta 4.5–28 V.
- **Nunca 120 V** al borde de la poza.
- En cada nodo: fusible PTC 0.5 A, diodo SS34 de polaridad y TVS SMBJ15A contra los picos que el cable recoge con las tormentas.
- El campo "batería" del paquete pasa a ser el **voltaje que llega por el cable** (GPIO2): si cae a 0, el nodo deja de transmitir y la Pi lo detecta por ausencia de mensajes.

Esquemático por componentes, simulación Falstad y diagramas de funcionamiento: `hardware/circuito.html` y `hardware/schematic/`.

---

## 6. Cómo salen los datos a internet (backhaul)

En orden de recomendación — **revisarlo primero en sitio**:

1. **4G con antena externa direccional (Yagi).** Recorrer la finca con el celular (Claro, Movistar, Tigo) buscando cualquier señal, sobre todo en los puntos altos. Con 1–2 rayas y una antena Yagi en mástil suele bastar para subir mediciones (pocos KB/día).
2. **Starlink (Mini o Estándar).** Funciona en la Sierra Nevada y consume 25–50 W. Como la finca tiene red eléctrica, puede quedar encendido todo el día; así llegan también alertas por correo y se ve el dashboard en la nube en tiempo real. No conectarlo al UPS (lo agotaría en minutos): la Pi guarda en cola lo que pase durante un corte.
3. **Radioenlace hacia un vecino o pueblo con internet** (LoRa punto a punto o WiFi de largo alcance). Solo si hay línea de vista; en la Sierra el relieve lo hace incierto. Simular antes con herramientas de perfil de terreno usando las coordenadas.
4. **Solo local.** El sistema sigue siendo útil: dashboard por WiFi en la casa + alarma sonora. Los datos se suben a mano (USB) o cuando haya enlace.

---

## 7. Formato del paquete LoRaWAN (11 bytes, puerto 2)

| Bytes | Campo | Tipo | Escala | Ejemplo |
|---|---|---|---|---|
| 0–1 | temperatura | int16 | ×100 °C | 2715 → 27.15 °C |
| 2–3 | pH | uint16 | ×100 | 742 → 7.42 |
| 4–5 | oxígeno disuelto | uint16 | ×100 mg/L | 612 → 6.12 mg/L |
| 6–7 | turbidez | uint16 | ×10 NTU | 235 → 23.5 NTU |
| 8–9 | batería | uint16 | mV | 13150 → 13.15 V |
| 10 | flags | uint8 | bit0 = fallo pH, bit1 = fallo OD, bit2 = fallo turbidez, bit3 = fallo temp | |

Decodificador para el network server (ChirpStack / RAK):

```js
function decodeUplink(input) {
  const b = input.bytes;
  const i16 = (o) => { const v = (b[o] << 8) | b[o + 1]; return v & 0x8000 ? v - 0x10000 : v; };
  const u16 = (o) => (b[o] << 8) | b[o + 1];
  const flags = b[10];
  return {
    data: {
      temperature: flags & 0x08 ? null : i16(0) / 100,
      ph: flags & 0x01 ? null : u16(2) / 100,
      dissolved_oxygen: flags & 0x02 ? null : u16(4) / 100,
      turbidity: flags & 0x04 ? null : u16(6) / 10,
      battery_v: u16(8) / 1000,
      flags,
    },
  };
}
```

El puente (`hardware/gateway/enviar.py`) lee los mismos 11 bytes por su cuenta, así que funciona aunque el
decodificador no esté cargado en ChirpStack. Dos pruebas comprueban que ambos leen igual el mismo paquete.

---

## 8. Del gateway a la API

ChirpStack corre en la Raspberry Pi y le entrega cada paquete a `enviar.py` por su
[integración HTTP](https://www.chirpstack.io/docs/chirpstack/integrations/http.html). El programa lo guarda en
SQLite y después lo sube. Sin internet las lecturas esperan ahí con su hora, hasta 90 días.

1. En AquaGuardian, **Dispositivos → Registrar sensor**: uno por nodo, con su estanque. Guardar la clave que aparece.
2. Copiar `hardware/gateway/` a la Raspberry Pi, por ejemplo a `/home/pi/aquaguardian`.
3. Copiar `gateway.example.json` como `gateway.json` y poner la dirección de la API y la clave de cada DevEUI.
   Ese archivo tiene claves: no se sube al repositorio (`.gitignore` ya lo excluye).
4. En ChirpStack, agregar la integración HTTP a la aplicación de los nodos, con los eventos en JSON y la dirección
   `http://127.0.0.1:8090/`. Si se usa el servidor que trae el gateway RAK, el formato de los eventos puede ser otro
   y habría que adaptar `reading_of` en `enviar.py`.
5. Dejarlo corriendo: copiar `aquaguardian-gateway.service` a `/etc/systemd/system/` y ejecutar
   `sudo systemctl enable --now aquaguardian-gateway`. Lo que pasa se ve con `journalctl -u aquaguardian-gateway -f`.

No necesita instalar paquetes de Python. Qué hace en cada caso:

| Situación | Qué pasa |
|---|---|
| Se va internet | Guarda y reintenta, cada vez con más espera (hasta 5 minutos) |
| La respuesta se pierde después de guardar | Reenvía; la API reconoce las repetidas |
| Se va la luz | Al volver sube lo que quedó en el disco |
| Una sonda falla | Llega en `null`; a la segunda seguida se abre una alerta |
| La clave ya no sirve | Lo anota y conserva las lecturas de ese nodo; los demás siguen |

**La hora importa.** La Raspberry Pi 4 no guarda la hora apagada. Si arranca después de un corte y sin internet, marcará
las lecturas con una hora atrasada hasta que se sincronice. Un módulo RTC (DS3231) lo evita.

Falta probarlo con un nodo y un gateway de verdad: las pruebas usan eventos con el formato que documenta ChirpStack v4.

---

## 9. Instalación física en la poza

```
        Panel 20 W (orientado al sur, ~15° de inclinación)
             │
   ┌─────────┴─────────┐
   │ Caja IP67         │  ← a ≥1 m sobre el nivel máximo del agua
   │ nodo + batería +  │
   │ controlador       │
   └─────────┬─────────┘
             │ cables por prensaestopas (goteo hacia abajo)
   ══════════╪══════════  ← borde de la poza
             │  tubo PVC 2" perforado (protege sondas y deja circular agua)
             │
          [pH] [OD] [Turb]   ← a 35–50 cm de profundidad
```

- Tubo PVC perforado anclado a una estaca en el borde: protege las sondas de peces, hojas y golpes, y permite sacarlas para limpieza sin mojarse.
- Bolsas de sílica gel dentro de la caja y barniz de conformado (conformal coating) en las placas: la humedad de la Sierra corroe todo.
- Caja a la sombra si es posible; si no, de color claro.

## 10. Mantenimiento

| Tarea | Frecuencia |
|---|---|
| Limpiar sondas (algas, biofilm) | semanal |
| Medir amoníaco / nitrito con kit y registrarlo en la app | semanal |
| Calibrar pH (soluciones buffer 4.0 y 7.0) | cada 2–4 semanas |
| Calibrar OD (aire saturado) | mensual |
| Cambiar membrana/electrolito OD (solo galvánico, Opción B) | 1–3 meses |
| Revisar desecante y sellos de las cajas | mensual |
| Limpiar paneles solares | mensual |
| Reemplazar sonda de pH | 12–18 meses |

## 11. Plan de implementación sugerido

1. **Visita de sitio:** confirmar coordenadas, distancias casa–pozas (define si los nodos van con solar o con 12–24 V DC desde la casa), señal celular, frecuencia de los cortes de luz y la especie cultivada (define los umbrales de OD y temperatura). La finca ya tiene red eléctrica.
2. **Piloto con 1 nodo** en la Poza 2 (la más crítica) + gateway + Raspberry Pi, 2–4 semanas.
3. **Instalar el puente** de la sección 8 en la Raspberry Pi.
4. **Escalar a las 3 pozas** y definir el backhaul definitivo.

## 12. Presupuesto global estimado (USD)

| Concepto | Opción A | Opción B |
|---|---|---|
| 3 nodos de poza | 2 100 – 3 600 | 1 150 – 1 500 |
| Gateway + antena + protección | 270 – 570 | 270 – 570 |
| Raspberry Pi + alarma | 105 – 155 | 105 – 155 |
| UPS / respaldo + protector de sobretensiones | 75 – 180 | 75 – 180 |
| Backhaul (4G/Starlink, equipo) | 50 – 400 | 50 – 400 |
| **Total** | **≈ 2 600 – 4 900** | **≈ 1 650 – 2 800** |

La casa tiene red eléctrica, así que no lleva sistema solar propio. Si los nodos se alimentan con DC desde la casa en vez de solar, se restan ≈ USD 240–390 (3 nodos) y se suma el cable y la fuente.

Precios de referencia, no cotizaciones. Verificar en tiendas colombianas (Electronilab, Vistronica, Sigma Electrónica) y con distribuidores de RAK/Dragino; en AliExpress sale más barato, pero hay que sumar envío, aduana y semanas de espera.
