// Decodificador del paquete AquaGuardian (11 bytes, puerto 2).
// Pegar tal cual en ChirpStack v4 (Device profile -> Codec -> JavaScript functions)
// o en el decodificador del network server integrado del gateway RAK.

function decodeUplink(input) {
  var b = input.bytes;
  if (input.fPort !== 2 || b.length !== 11) {
    return { errors: ["paquete inesperado: fPort=" + input.fPort + " len=" + b.length] };
  }
  function u16(o) { return (b[o] << 8) | b[o + 1]; }
  function i16(o) { var v = u16(o); return v & 0x8000 ? v - 0x10000 : v; }
  var flags = b[10];
  return {
    data: {
      temperature: flags & 0x08 ? null : i16(0) / 100,
      ph: flags & 0x01 ? null : u16(2) / 100,
      dissolved_oxygen: flags & 0x02 ? null : u16(4) / 100,
      turbidity: flags & 0x04 ? null : u16(6) / 10,
      battery_v: u16(8) / 1000,
      flags: flags
    }
  };
}

// Downlink de configuración: { interval_min: 5 } -> puerto 3, 1 byte
function encodeDownlink(input) {
  var m = Math.round(input.data.interval_min);
  if (!(m >= 1 && m <= 60)) return { errors: ["interval_min debe estar entre 1 y 60"] };
  return { fPort: 3, bytes: [m] };
}
