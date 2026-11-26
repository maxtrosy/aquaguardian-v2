#pragma once

// ---- Pines (Heltec WiFi LoRa 32 V3) ----
// El SX1262 está cableado en la placa: NSS 8, SCK 9, MOSI 10, MISO 11, RST 12, BUSY 13, DIO1 14.
#define PIN_LORA_NSS   8
#define PIN_LORA_DIO1  14
#define PIN_LORA_RST   12
#define PIN_LORA_BUSY  13

#define PIN_PH         4   // salida aislada de la placa pH (0-3.0 V)
#define PIN_DO         5   // salida aislada de la placa OD (0-3.0 V)
#define PIN_TURB       6   // salida turbidez tras divisor 10k/20k (0-3.0 V)
#define PIN_ONEWIRE    7   // DS18B20 (pull-up 4.7k a 3.3 V)
#define PIN_VBAT       2   // entrada 12 V (cable desde la casa) tras divisor 100k/22k (no usar GPIO3: es pin de arranque)
#define PIN_SENSOR_EN  47  // HIGH = enciende el riel de 5 V de los sensores

// Divisor de turbidez: Vsensor = Vadc * (10k + 20k) / 20k
#define TURB_DIVIDER   1.5f

// ---- Tiempos ----
#define SENSOR_WARMUP_MS     45000UL   // estabilización de pH y OD
#define SAMPLES              5
#define DEFAULT_INTERVAL_MIN 10        // el servidor lo puede cambiar por downlink (puerto 3)

#ifdef SIMULATION
#undef SENSOR_WARMUP_MS
#define SENSOR_WARMUP_MS     1500UL
#define SIM_INTERVAL_S       10
#endif

// ---- LoRaWAN (OTAA) ----
// Reemplazar con las claves que da el network server (ChirpStack / gateway RAK) para cada nodo.
// NO subir claves reales al repositorio.
// LoRaWAN 1.0.x: confirmar en el ejemplo LoRaWAN_Starter de RadioLib cómo pasar NwkKey
// (en 1.0.x la clave raíz es solo la AppKey).
#define LORAWAN_JOIN_EUI 0x0000000000000000ULL
#define LORAWAN_DEV_EUI  0x0000000000000000ULL
#define LORAWAN_APP_KEY  {0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00}
#define LORAWAN_NWK_KEY  {0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00}
#define LORAWAN_SUBBAND  2   // AU915 sub-banda 2 (canales 8-15), la usual en gateways de 8 canales
