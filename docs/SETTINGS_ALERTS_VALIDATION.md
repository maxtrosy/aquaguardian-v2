# Validación: los umbrales configurados afectan las alertas

Esta guía demuestra, de punta a punta, que la **configuración de umbrales** de un
estanque controla realmente la generación de **alertas**. El motor de análisis usa
los umbrales efectivos (override del pond → global → defaults) cada vez que llega
una medición nueva.

Estanque de ejemplo: **pond-004** (pertenece al usuario demo `finca`).

---

## Parte A — Cambiar la configuración en la UI

1. Inicia sesión en el frontend (ver credenciales demo en [ENTREGABLES.md](../ENTREGABLES.md)).
   Para pond-004 usa el usuario `finca@aquaguardian.com`.
2. En el menú lateral, entra a **Configuración**.
3. En **Ámbito de configuración**, selecciona **pond-004** (Estanque Tilapia Norte).
4. Ajusta los umbrales:
   - **pH Máximo → 7.6**
   - **Turbidez Máxima → 30 NTU**
5. Pulsa **Guardar Cambios**. Debe aparecer *"Configuración guardada correctamente."*
6. (Opcional) Recarga la página y vuelve a Configuración → pond-004: los valores
   deben seguir guardados.

> Para volver a los valores generales, usa **Usar los valores generales** en la misma pantalla.

---

## Parte B — Enviar una medición FUERA de rango (debe generar alerta)

Con un token JWT (o credenciales demo), envía una medición con pH por encima del
nuevo límite (7.6):

```powershell
.\scripts\send_test_data.ps1 `
  -ApiBaseUrl "http://localhost:8000" `
  -Email "finca@aquaguardian.com" -Password "<demo>" `
  -PondId "pond-004" -Ph 8.2 -Temperature 28 -Turbidity 20 -DissolvedOxygen 6
```

**Resultado esperado:**
- La respuesta incluye `"analysis": { "is_anomaly": true, ... }`.
- La respuesta incluye un objeto `"alert"` con `"pond_id": "pond-004"`.
- En la UI, entra a **Alertas** (vista "Todos los estanques"): aparece una alerta de
  **pond-004**. Si ya había una abierta, la lectura se suma a ella y sube el contador
  "Lecturas afectadas".

---

## Parte C — Enviar una medición DENTRO de rango (no debe generar alerta)

Ahora una medición con todos los valores dentro de los umbrales (pH 7.2 < 7.6,
turbidez 25 < 30):

```powershell
.\scripts\send_test_data.ps1 `
  -ApiBaseUrl "http://localhost:8000" `
  -Email "finca@aquaguardian.com" -Password "<demo>" `
  -PondId "pond-004" -Ph 7.2 -Temperature 28 -Turbidity 25 -DissolvedOxygen 6
```

**Resultado esperado:**
- La respuesta incluye `"analysis": { "is_anomaly": false, ... }`.
- La respuesta incluye `"alert": null`.
- En la UI, **no** aparece una alerta nueva para pond-004.

---

## Parte D — Cobertura automatizada

Este comportamiento está cubierto por tests backend (modo en memoria,
`USE_DATABASE=false`):

| Test | Qué valida |
|---|---|
| [`test_pond004_out_of_range_measurement_creates_alert`](../apps/api/tests/test_settings_hybrid.py) | pond-004 con pH máx 7.6 + medición pH 8.2 → genera alerta |
| [`test_pond004_in_range_measurement_creates_no_alert`](../apps/api/tests/test_settings_hybrid.py) | pond-004 con pH máx 7.6 + medición pH 7.2 → sin alerta |
| [`test_measurement_breaches_pond_override_and_creates_alert`](../apps/api/tests/test_settings_hybrid.py) | Caso equivalente para pond-001 (admin) |
| [`test_measurement_within_default_thresholds_is_not_anomaly`](../apps/api/tests/test_settings_hybrid.py) | Control: dentro de defaults no hay anomalía |

Ejecutar:

```powershell
cd apps/api
.\venv\Scripts\Activate.ps1
$env:USE_DATABASE="false"
pytest -q tests/test_settings_hybrid.py
```

---

## Notas

- El análisis de riesgo se ejecuta **al recibir cada medición**, no en un intervalo
  fijo (ver "Configuración de Análisis" en la pantalla de Configuración).
- En modo en memoria (demo/local), los overrides por pond persisten mientras el
  proceso del backend siga vivo. En modo base de datos persisten en PostgreSQL.
- `send_test_data.ps1` randomiza los valores que no se pasan explícitamente, así que
  para esta validación conviene pasar `-Ph`, `-Turbidity`, etc. de forma explícita.
