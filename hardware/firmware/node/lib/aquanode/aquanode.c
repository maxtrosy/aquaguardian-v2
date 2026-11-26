#include "aquanode.h"

#include <math.h>

void aq_default_calibration(aq_calibration_t *cal) {
  cal->ph_v7_mv = 1500.0f;  // valores típicos de DFRobot pH V2
  cal->ph_v4_mv = 2032.0f;
  cal->do_cal_mv = 1600.0f;
  cal->do_cal_temp = 25.0f;
}

static float clampf(float v, float lo, float hi) {
  if (v < lo) return lo;
  if (v > hi) return hi;
  return v;
}

float aq_ph_from_mv(float mv, float temp_c, const aq_calibration_t *cal) {
  float slope_25 = (4.0f - 7.0f) / (cal->ph_v4_mv - cal->ph_v7_mv);  // pH por mV a 25 °C
  float nernst = (25.0f + 273.15f) / (temp_c + 273.15f);
  float ph = 7.0f + (mv - cal->ph_v7_mv) * slope_25 * nernst;
  return clampf(ph, 0.0f, 14.0f);
}

// Saturación de oxígeno en agua dulce (µg/L) de 0 a 40 °C.
static const uint16_t DO_SAT_UG_L[41] = {
    14460, 14220, 13820, 13440, 13090, 12740, 12420, 12110, 11810, 11530, 11260,
    11010, 10770, 10530, 10300, 10080, 9860,  9660,  9460,  9270,  9080,  8900,
    8730,  8570,  8410,  8250,  8110,  7960,  7820,  7690,  7560,  7430,  7300,
    7180,  7070,  6950,  6840,  6730,  6630,  6530,  6410};

static float do_saturation(float temp_c) {
  float t = clampf(temp_c, 0.0f, 40.0f);
  int i = (int)t;
  if (i >= 40) return DO_SAT_UG_L[40];
  float frac = t - (float)i;
  return DO_SAT_UG_L[i] + (DO_SAT_UG_L[i + 1] - DO_SAT_UG_L[i]) * frac;
}

float aq_do_from_mv(float mv, float temp_c, const aq_calibration_t *cal) {
  // El voltaje de saturación de la sonda varía ~35 mV/°C.
  float v_sat = cal->do_cal_mv + 35.0f * (temp_c - cal->do_cal_temp);
  if (v_sat <= 0.0f) return 0.0f;
  float do_ug = mv * do_saturation(temp_c) / v_sat;
  return clampf(do_ug / 1000.0f, 0.0f, 20.0f);
}

float aq_turbidity_from_mv(float sensor_mv) {
  float v = sensor_mv / 1000.0f;
  if (v >= 4.2f) return 0.0f;
  if (v < 2.5f) return 3000.0f;
  float ntu = -1120.4f * v * v + 5742.3f * v - 4352.9f;
  return clampf(ntu, 0.0f, 3000.0f);
}

uint16_t aq_battery_mv(float adc_mv) {
  float v = adc_mv * (100.0f + 22.0f) / 22.0f;
  return (uint16_t)clampf(v + 0.5f, 0.0f, 65535.0f);
}

float aq_median(float *v, size_t n) {
  if (n == 0) return NAN;
  for (size_t i = 1; i < n; i++) {
    float x = v[i];
    size_t j = i;
    while (j > 0 && v[j - 1] > x) {
      v[j] = v[j - 1];
      j--;
    }
    v[j] = x;
  }
  return (n % 2) ? v[n / 2] : 0.5f * (v[n / 2 - 1] + v[n / 2]);
}

static void put_u16(uint8_t *p, uint16_t v) {
  p[0] = (uint8_t)(v >> 8);
  p[1] = (uint8_t)(v & 0xFF);
}

static uint16_t scale_u16(float v, float k) {
  if (isnan(v) || v < 0.0f) return 0;
  float s = v * k + 0.5f;
  return s > 65535.0f ? 65535 : (uint16_t)s;
}

size_t aq_encode(const aq_reading_t *r, uint8_t *out) {
  uint8_t flags = r->flags;
  if (isnan(r->temperature_c)) flags |= AQ_FLAG_TEMP_FAIL;
  if (isnan(r->ph)) flags |= AQ_FLAG_PH_FAIL;
  if (isnan(r->do_mg_l)) flags |= AQ_FLAG_DO_FAIL;
  if (isnan(r->turbidity_ntu)) flags |= AQ_FLAG_TURB_FAIL;

  float t = isnan(r->temperature_c) ? 0.0f : clampf(r->temperature_c, -50.0f, 80.0f);
  int16_t t100 = (int16_t)lroundf(t * 100.0f);
  put_u16(out + 0, (uint16_t)t100);
  put_u16(out + 2, scale_u16(r->ph, 100.0f));
  put_u16(out + 4, scale_u16(r->do_mg_l, 100.0f));
  put_u16(out + 6, scale_u16(r->turbidity_ntu, 10.0f));
  put_u16(out + 8, r->battery_mv);
  out[10] = flags;
  return AQ_PAYLOAD_LEN;
}
