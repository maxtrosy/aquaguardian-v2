# AquaGuardian API

La referencia completa, con cada campo y la opción de probar las rutas, está en
[`/docs`](https://aquaguardian-api-cz91.onrender.com/docs). Este documento explica lo que no se ve ahí.

## Autenticación

`POST /auth/login` devuelve `{auth: {access_token, token_type, expires_in}, user}`. Las demás rutas
esperan `Authorization: Bearer <access_token>`, salvo `/health`, `/ready`, `/version`,
`/metrics/simple` y las que recuperan o crean una cuenta.

En cada petición se vuelve a mirar la cuenta en la base de datos. Por eso desactivar a alguien,
cambiarle el rol o cambiar una contraseña tiene efecto de inmediato, sin esperar a que venza el token.

`POST /auth/change-password` cierra todas las sesiones de la persona y devuelve en `auth` un token
nuevo para seguir en la actual.

## Quién ve qué

| Rol | Ve | Cambia |
|---|---|---|
| admin | Todo | Todo |
| owner | Los estanques que creó y los asignados | Lo mismo |
| technician | Los estanques que creó y los asignados | Lo mismo |
| viewer | Los estanques asignados | Nada |

Un estanque también se puede asignar solo para consulta: esa persona no lo puede cambiar, aunque su
rol le permita cambiar otros.

Un estanque ajeno responde 404, igual que uno que no existe, para no revelar que está ahí.
Solo un administrador puede eliminar estanques.

## Enviar una medición

`POST /measurements` (o su alias `/data`)

```json
{
  "pond_id": "pond-004",
  "temperature": 28,
  "ph": 9.4,
  "oxygen": 3.1,
  "turbidity": 20,
  "nitrite": 0,
  "ammonia": 0,
  "device_id": "edge-004",
  "battery_percent": 87
}
```

| Campo | Obligatorio | Rango |
|---|---|---|
| `pond_id` | Sí | Un estanque donde la cuenta pueda escribir |
| `temperature` | Sí, o `null` si no se pudo medir | -5 a 45 °C |
| `ph` | Sí, o `null` | 0 a 14 |
| `oxygen` o `dissolved_oxygen` | Sí, uno de los dos, o `null` | 0 a 50 mg/L |
| `turbidity` | Sí, o `null` | 0 a 10000 NTU |
| `nitrite`, `ammonia` | No. Sin ellos quedan sin medir, no en 0 | 0 a 1000 mg/L |
| `measured_at` | No, por defecto ahora | Con zona horaria, de los últimos 90 días |
| `device_id`, `battery_percent` | No | Un dispositivo de ese estanque; 0 a 100 |

La respuesta trae `measurement`, `analysis` y `alert`. `analysis.flags` dice qué se salió y
`analysis.details` con qué valores:

```json
{
  "severity": "high",
  "flags": ["ph_high", "oxygen_low"],
  "details": ["pH en 9.4 (máximo 8.5)", "Oxígeno disuelto en 3.1 mg/L (mínimo 4 mg/L)"]
}
```

`alert` es `null` si la lectura es normal o si las alertas automáticas están apagadas para ese estanque.

## Sensores

Cada sensor tiene su propia clave. Solo sirve para enviar lecturas de ese sensor: no abre sesión ni deja leer nada.

| Ruta | Qué hace |
|---|---|
| `POST /edge/devices` | Registra un sensor (`device_id`, `pond_id`, `name`) y devuelve su clave |
| `PATCH /edge/devices/{id}` | Cambia el nombre o el estanque. Lo ya medido se queda donde se midió |
| `POST /edge/devices/{id}/key` | Crea otra clave. La anterior deja de servir |
| `DELETE /edge/devices/{id}/key` | Quita la clave |
| `DELETE /edge/devices/{id}` | Elimina el sensor. Sus lecturas se conservan |

La clave aparece una sola vez, en la respuesta que la crea. En la base queda su huella SHA-256 y los
últimos cuatro caracteres, para reconocerla.

### Enviar lecturas

`POST /edge/readings`, con la clave en la cabecera `X-Device-Key` y hasta 500 lecturas:

```json
{
  "readings": [
    {
      "measured_at": "2026-12-24T08:00:00Z",
      "temperature": 27.1,
      "ph": 7.4,
      "oxygen": null,
      "turbidity": 18,
      "voltage": 12.9,
      "signal_dbm": -97
    }
  ]
}
```

```json
{ "saved": 1, "repeated": 0, "pond_status": "normal", "rejected": [] }
```

- **Un parámetro que no se envía** es de una sonda que el nodo no tiene. **Uno en `null`** es de una sonda que falló.
- Un valor imposible, como 85 °C, cuenta como falla de esa sonda y las demás se guardan igual.
- La segunda falla seguida de una sonda abre una alerta leve. Una falla suelta no avisa.
- Repetir un envío no duplica nada: una lectura del mismo sensor a la misma hora se cuenta en `repeated`.
- Si una lectura no es válida va a `rejected` con su posición, y las otras se guardan.
- Las atrasadas entran al historial con su hora. No cambian el estado del estanque si ya hay una más nueva,
  no mandan correo si tienen más de 30 minutos y no reabren lo que alguien ya revisó.

En `hardware/gateway/enviar.py` hay un programa que hace esto desde la Raspberry Pi del gateway.

## Lecturas para una gráfica

`GET /ponds/{id}/series?hours=720&max_points=1000`

Trae la hora y los parámetros de un periodo de hasta 92 días. Si hay más lecturas que `max_points`, de cada
tramo quedan las que tienen el mínimo y el máximo de cada parámetro. No se promedia, porque eso borraría la
madrugada en que faltó oxígeno. `total` dice cuántas había.

## Alertas

Cada estanque tiene como mucho una alerta abierta. Mientras siga abierta, las lecturas fuera de rango
se suman a ella (`occurrences`) en lugar de crear otra, y el texto cambia solo si la situación es igual
o más grave. `causes` lista todo lo detectado mientras sigue abierta. Al resolverla, la próxima lectura
fuera de rango abre una nueva.

`PATCH /alerts/{id}/resolve` acepta `outcome`: `attended` si era un problema o `false_alarm` si no lo era.
Se puede corregir después con la misma ruta. Las falsas alarmas vuelven al pronóstico más tolerante con esa
causa en ese estanque ([MODEL.md](MODEL.md)); los límites configurados no cambian.

Si el estanque tiene activado el correo, se avisa a su dueño cuando la alerta se abre y cuando
empeora, con un máximo de 6 correos por hora y por estanque.

`GET /alerts` acepta `pond_id`, `severity`, `resolved` y `limit` (hasta 500).

## Configuración

Los límites se buscan en este orden: los del estanque, los generales de su dueño y los de fábrica.

| Ruta | Qué hace |
|---|---|
| `GET /settings`, `PUT /settings` | Valores generales de la cuenta |
| `GET /settings/ponds/{id}` | Devuelve `global`, `override` y `effective` |
| `PUT /settings/ponds/{id}` | Guarda valores propios del estanque |
| `DELETE /settings/ponds/{id}` | Los borra y vuelve a los generales |

## Fechas

Todas van en UTC y terminan en `Z`: `2026-12-24T21:17:13.889635Z`.

## Errores

El motivo viene en `detail`, en inglés. La interfaz lo traduce en `apps/frontend/src/utils/apiErrors.ts`.

| Código | Cuándo |
|---|---|
| 401 | Falta el token, venció, la cuenta se cerró o la clave del sensor no sirve |
| 403 | La sesión es válida pero el rol o el estanque no permiten el cambio |
| 404 | No existe o no es visible para esa cuenta |
| 409 | Choca con algo que ya existe (correo, ID de estanque o de sensor, lectura) o con el estado de la cuenta |
| 422 | Un campo no es válido. `detail` es una lista con `loc` y `msg` por campo |
| 429 | Demasiados intentos. `Retry-After` dice cuántos segundos esperar |
| 500 | Error del servidor. Trae `request_id` para buscarlo en los logs |
| 503 | No se pudo enviar el correo, o `/ready` no encuentra la base de datos |

## Límites de intentos

| Qué | Límite |
|---|---|
| Inicio de sesión fallido, por IP y cuenta | 8 en 5 minutos |
| Inicio de sesión fallido, por cuenta | 100 en 15 minutos |
| Crear cuentas, por IP | 10 por hora |
| Recuperar contraseña | 3 en 15 minutos por cuenta, 20 por hora por IP |
| Correos que envía un administrador | 30 por hora |
| Claves de sensor equivocadas, por IP | 20 en 5 minutos |
| Envíos de lecturas, por sensor | 120 por minuto |

Se cuentan en la memoria del proceso: se reinician con él y no se comparten entre varios.
