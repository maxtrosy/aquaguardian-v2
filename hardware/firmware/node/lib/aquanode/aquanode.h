// Conversiones de sensores y formato del paquete LoRaWAN.
// C puro, sin dependencias de Arduino, para poder probarlo en el PC (pio test -e native).
#ifndef AQUANODE_H
#define AQUANODE_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AQ_PAYLOAD_LEN 11
#define AQ_FPORT_DATA 2
#define AQ_FPORT_CONFIG 3

#define AQ_FLAG_PH_FAIL   0x01
#define AQ_FLAG_DO_FAIL   0x02
#define AQ_FLAG_TURB_FAIL 0x04
#define AQ_FLAG_TEMP_FAIL 0x08

typedef struct {
  float temperature_c;  // °C
  float ph;             // 0-14
  float do_mg_l;        // mg/L
  float turbidity_ntu;  // NTU
  uint16_t battery_mv;  // mV de la batería del nodo
  uint8_t flags;        // AQ_FLAG_*
} aq_reading_t;

// Calibración (se guarda en NVS en el nodo real)
typedef struct {
  float ph_v7_mv;     // voltaje medido en buffer pH 7.0
  float ph_v4_mv;     // voltaje medido en buffer pH 4.0
  float do_cal_mv;    // voltaje en aire saturado
  float do_cal_temp;  // temperatura durante esa calibración (°C)
} aq_calibration_t;

void aq_default_calibration(aq_calibration_t *cal);

// pH con calibración de 2 puntos y compensación de temperatura (pendiente de Nernst).
float aq_ph_from_mv(float mv, float temp_c, const aq_calibration_t *cal);

// Oxígeno disuelto (sonda galvánica DFRobot SEN0237), calibración de 1 punto.
float aq_do_from_mv(float mv, float temp_c, const aq_calibration_t *cal);

// Turbidez (DFRobot SEN0189). mv = voltaje en la salida del sensor (antes del divisor).
float aq_turbidity_from_mv(float sensor_mv);

// Voltaje real de la batería a partir del ADC y el divisor (100k / 22k).
uint16_t aq_battery_mv(float adc_mv);

// Mediana de n muestras (ordena el arreglo in situ).
float aq_median(float *v, size_t n);

// Serializa la lectura en 11 bytes big-endian. Devuelve la longitud.
size_t aq_encode(const aq_reading_t *r, uint8_t *out);

#ifdef __cplusplus
}
#endif

#endif
