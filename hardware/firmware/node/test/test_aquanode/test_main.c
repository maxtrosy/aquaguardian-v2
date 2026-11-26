#include <math.h>
#include <string.h>
#include <unity.h>

#include "aquanode.h"

static aq_calibration_t cal;

void setUp(void) { aq_default_calibration(&cal); }
void tearDown(void) {}

static void test_ph_calibration_points(void) {
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 7.0f, aq_ph_from_mv(1500.0f, 25.0f, &cal));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 4.0f, aq_ph_from_mv(2032.0f, 25.0f, &cal));
  // pH ~ 7.6 típico de una poza de tilapia
  float ph = aq_ph_from_mv(1393.6f, 25.0f, &cal);
  TEST_ASSERT_FLOAT_WITHIN(0.02f, 7.6f, ph);
}

static void test_ph_temperature_compensation(void) {
  // A 30 °C la pendiente es menor: el mismo voltaje se aleja menos de 7.
  float ph25 = aq_ph_from_mv(1393.6f, 25.0f, &cal);
  float ph30 = aq_ph_from_mv(1393.6f, 30.0f, &cal);
  TEST_ASSERT_TRUE(ph30 < ph25);
  TEST_ASSERT_TRUE(ph30 > 7.0f);
}

static void test_ph_clamped(void) {
  TEST_ASSERT_EQUAL_FLOAT(14.0f, aq_ph_from_mv(0.0f, 25.0f, &cal));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, aq_ph_from_mv(4000.0f, 25.0f, &cal));
}

static void test_do_saturated_at_calibration(void) {
  // En el punto de calibración la sonda debe dar la saturación: 8.25 mg/L a 25 °C.
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 8.25f, aq_do_from_mv(1600.0f, 25.0f, &cal));
  // Mitad del voltaje -> mitad del oxígeno
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 4.125f, aq_do_from_mv(800.0f, 25.0f, &cal));
}

static void test_do_temperature(void) {
  // A 28 °C la saturación es 7.82 mg/L; voltaje de saturación = 1600 + 35*3 = 1705 mV
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 7.82f, aq_do_from_mv(1705.0f, 28.0f, &cal));
}

static void test_turbidity(void) {
  TEST_ASSERT_EQUAL_FLOAT(0.0f, aq_turbidity_from_mv(4300.0f));
  TEST_ASSERT_EQUAL_FLOAT(3000.0f, aq_turbidity_from_mv(2000.0f));
  float mid = aq_turbidity_from_mv(3500.0f);
  TEST_ASSERT_TRUE(mid > 0.0f && mid < 3000.0f);
  // Más voltaje = agua más clara
  TEST_ASSERT_TRUE(aq_turbidity_from_mv(4000.0f) < aq_turbidity_from_mv(3000.0f));
}

static void test_battery_divider(void) {
  // 13.2 V * 22/122 = 2380 mV en el ADC
  TEST_ASSERT_UINT16_WITHIN(5, 13200, aq_battery_mv(2380.3f));
}

static void test_median(void) {
  float v[5] = {7.4f, 99.0f, 7.5f, 7.3f, 7.6f};  // un pico espurio no afecta
  TEST_ASSERT_EQUAL_FLOAT(7.5f, aq_median(v, 5));
  float w[4] = {4.0f, 1.0f, 3.0f, 2.0f};
  TEST_ASSERT_EQUAL_FLOAT(2.5f, aq_median(w, 4));
}

// Vector de referencia compartido con hardware/gateway/decoder.test.mjs
static void test_encode_reference_vector(void) {
  aq_reading_t r = {27.15f, 7.42f, 6.12f, 23.5f, 13150, 0};
  uint8_t out[AQ_PAYLOAD_LEN];
  TEST_ASSERT_EQUAL(11, aq_encode(&r, out));
  const uint8_t expected[11] = {0x0A, 0x9B, 0x02, 0xE6, 0x02, 0x64, 0x00, 0xEB, 0x33, 0x5E, 0x00};
  TEST_ASSERT_EQUAL_HEX8_ARRAY(expected, out, 11);
}

static void test_encode_negative_temp_and_failures(void) {
  aq_reading_t r = {-1.5f, NAN, 6.0f, NAN, 12000, 0};
  uint8_t out[AQ_PAYLOAD_LEN];
  aq_encode(&r, out);
  TEST_ASSERT_EQUAL_HEX8(0xFF, out[0]);  // -150 = 0xFF6A
  TEST_ASSERT_EQUAL_HEX8(0x6A, out[1]);
  TEST_ASSERT_EQUAL_HEX8(AQ_FLAG_PH_FAIL | AQ_FLAG_TURB_FAIL, out[10]);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_ph_calibration_points);
  RUN_TEST(test_ph_temperature_compensation);
  RUN_TEST(test_ph_clamped);
  RUN_TEST(test_do_saturated_at_calibration);
  RUN_TEST(test_do_temperature);
  RUN_TEST(test_turbidity);
  RUN_TEST(test_battery_divider);
  RUN_TEST(test_median);
  RUN_TEST(test_encode_reference_vector);
  RUN_TEST(test_encode_negative_temp_and_failures);
  return UNITY_END();
}
