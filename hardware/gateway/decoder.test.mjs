// node --test hardware/gateway/decoder.test.mjs
// Usa el mismo vector de referencia que el test del firmware (test_main.c).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("./decoder.js", import.meta.url), "utf8");
const { decodeUplink, encodeDownlink } = new Function(`${src}; return { decodeUplink, encodeDownlink };`)();

test("vector de referencia del firmware", () => {
  const bytes = [0x0a, 0x9b, 0x02, 0xe6, 0x02, 0x64, 0x00, 0xeb, 0x33, 0x5e, 0x00];
  assert.deepEqual(decodeUplink({ fPort: 2, bytes }).data, {
    temperature: 27.15, ph: 7.42, dissolved_oxygen: 6.12, turbidity: 23.5, battery_v: 13.15, flags: 0,
  });
});

test("temperatura negativa y sensores en falla", () => {
  const bytes = [0xff, 0x6a, 0, 0, 0x02, 0x58, 0, 0, 0x2e, 0xe0, 0x05];
  const d = decodeUplink({ fPort: 2, bytes }).data;
  assert.equal(d.temperature, -1.5);
  assert.equal(d.ph, null);
  assert.equal(d.turbidity, null);
  assert.equal(d.dissolved_oxygen, 6);
  assert.equal(d.battery_v, 12);
});

test("rechaza paquetes de otro puerto o tamaño", () => {
  assert.ok(decodeUplink({ fPort: 1, bytes: new Array(11).fill(0) }).errors);
  assert.ok(decodeUplink({ fPort: 2, bytes: [1, 2, 3] }).errors);
});

test("downlink de intervalo", () => {
  assert.deepEqual(encodeDownlink({ data: { interval_min: 5 } }), { fPort: 3, bytes: [5] });
  assert.ok(encodeDownlink({ data: { interval_min: 0 } }).errors);
});
