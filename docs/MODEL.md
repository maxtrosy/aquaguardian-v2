# AquaGuardian: cómo se detectan las anomalías

Cada lectura se revisa de dos maneras:

| | Qué pregunta | Cuándo corre |
|---|---|---|
| **Límites** (`rules-v2`) | ¿El valor es malo? | Siempre |
| **Pronóstico** (`pond-forecaster-v1`) | ¿El valor es raro para este estanque a esta hora? | Con `USE_ML_MODEL=true` y dos días de lecturas |

Un ejemplo: 4.3 mg/L de oxígeno está dentro del límite de fábrica (mínimo 4). Si a las cinco de la tarde
ese estanque suele estar entre 6.7 y 8.1, algo pasa, y conviene saberlo antes de la noche.

El pronóstico solo agrega avisos. Nunca baja la severidad que ponen los límites y nunca declara crítica
una lectura por su cuenta. Si falla o no tiene con qué comparar, quedan los límites.

**El modelo se entrenó y se probó con estanques simulados.** Todavía no hay datos reales, así que los
números de esta página comparan los dos métodos entre sí. No dicen qué tan bien funcionará en un estanque.

---

## Límites

Cada límite que se rompe aporta un riesgo entre su peso y 1, según qué tan lejos quedó la lectura:

```
riesgo = peso + (1 − peso) × distancia        distancia va de 0 (justo en el límite) a 1
```

| Parámetro | Límite de fábrica | Peso | La distancia llega a 1 cuando se aleja |
|---|---|---|---|
| pH | 6.5 a 8.5 | 0.30 | 2 unidades |
| Oxígeno disuelto | mínimo 4 mg/L | 0.35 | hasta quedar en 0 mg/L |
| Temperatura alta | máximo 32 °C | 0.20 | 8 °C |
| Temperatura baja | mínimo 20 °C | 0.10 | 10 °C |
| Turbidez | máximo 50 NTU | 0.25 | 2 veces el límite (150 NTU) |
| Amonio | máximo 0.5 mg/L | 0.25 | 2 veces el límite (1.5 mg/L) |
| Nitrito | máximo 0.5 mg/L | 0.25 | 2 veces el límite (1.5 mg/L) |

Los riesgos se suman, con tope en 1, y de ahí sale la severidad:

| Puntaje | severity | status |
|---|---|---|
| Nada fuera de rango | normal | normal |
| menos de 0.40 | low | warning |
| 0.40 a menos de 0.75 | medium | warning |
| 0.75 o más | high | critical |

Una sonda que falla dos veces seguidas suma un aviso leve (0.30), "El sensor de oxígeno no da datos". Un
parámetro sin medir no se compara con ningún límite.

Cualquier límite roto cuenta como anomalía, también con puntaje bajo. Los pesos y las distancias son
criterio del proyecto: no salen de un estudio ni están calibrados con datos reales.

---

## Pronóstico

### Qué hace con cada lectura

1. Toma las lecturas del último día del estanque y calcula cuánto cambió cada variable en 0.5, 1, 2, 4, 8,
   12, 16 y 20 horas, qué pasó ayer entre estas mismas horas y qué hora es en el estanque (UTC−5).
2. Una red pequeña (73 entradas → 64 → 64 → 12) dice cuánto debería valer cada variable y cuánto es
   normal que se aleje de eso.
3. Repite el paso anterior como si solo conociera los datos de hace 2 y de hace 5 horas. Así también nota
   lo que empeora despacio, que comparado con la lectura anterior no llama la atención.
4. Avisa si la diferencia pasa el tope de esa variable.

Los topes se fijaron para que un estanque normal tenga cerca de una falsa alarma al mes.

### Qué evita avisos inútiles

- **Cada estanque tiene su ruido.** El modelo mide cuánto se equivocó en ese estanque los dos días
  anteriores y, si es más ruidoso que los del entrenamiento, exige una diferencia mayor. Lo recalcula cada 6 horas.
- **Diferencias que no importan no se avisan**: menos de 1 mg/L de oxígeno, 1 °C, 0.3 de pH, 5 NTU o
  0.08 mg/L de amonio o nitrito.
- **Menos turbidez, amonio o nitrito de lo esperado no es un problema.**
- **Amonio y nitrito en 0 durante toda la historia** quiere decir que no hay sensor, y no se comparan.

### Cuándo no dice nada

- El estanque lleva menos de 48 horas con lecturas.
- Hay menos de 8 lecturas en las últimas 30 horas.
- La última lectura tiene más de 8 horas.

En esos casos `engine` vale `rules-fallback`. Cuando el pronóstico sí comparó, vale `rules+forecast`.

### Sensor pegado

Junto con el pronóstico corre una regla simple: si la temperatura, el pH o el oxígeno repiten exactamente el
mismo número durante 12 horas y al menos 12 lecturas, el sensor necesita revisión.

### Severidad

Cada aviso aporta un riesgo de 0.2 por cada vez que supera su tope, hasta 0.70. El de un sensor pegado es 0.30.
El puntaje de la lectura es el mayor entre ese riesgo y la suma de los límites rotos. Por eso el pronóstico
solo puede dar `low` o `medium`.

---

## Resultados

Medidos con `ml/evaluate.py`, que envía las lecturas una por una y usa el mismo código que la API.
Son 32 estanques normales durante dos semanas y 50 estanques por cada tipo de falla, ninguno usado para entrenar.

| Falla | Límites | Pronóstico | Los dos | Horas hasta el aviso: límites → los dos |
|---|---|---|---|---|
| Se apaga la aireación | 20 % | 62 % | 62 % | 8.1 → 4.4 |
| Mueren las algas | 56 % | 82 % | 84 % | 10.8 → 6.0 |
| Se acumula amonio | 100 % | 100 % | 100 % | 6.6 → 4.0 |
| Vertido que cambia el pH | 32 % | 100 % | 100 % | 2.5 → 0.5 |
| Entra sedimento | 82 % | 88 % | 96 % | 1.0 → 0.5 |
| Cambio brusco de temperatura | 12 % | 100 % | 100 % | 4.2 → 1.0 |
| Sensor pegado | 0 % | 100 % | 100 % | solo lo ve el segundo |
| Sensor que se descalibra | 54 % | 70 % | 86 % | 25.5 → 14.0 |
| Una lectura equivocada | 20 % | 100 % | 100 % | 0.0 → 0.0 |
| **Promedio** | **42 %** | **89 %** | **92 %** | |

Las horas son la mediana de los estanques donde los límites también avisaron, para comparar los mismos casos.
Con 50 estanques por falla, cada porcentaje puede variar hasta 14 puntos. El sensor pegado lo encuentra la regla
simple, no la red.

| Falsas alarmas por estanque al mes | Límites | Pronóstico | Los dos |
|---|---|---|---|
| Estanques como los del entrenamiento | 0.1 | 1.2 | 1.2 |
| Estanques distintos (`--unseen`) | 3.7 | 6.6 | 9.4 |

La segunda fila es la que más importa. Esos estanques tienen cosas que el modelo nunca vio: frentes fríos, viento que
remueve el fondo, sensores con rachas de error. Ahí todavía detecta el 87 % de las fallas (93 % los dos juntos, 51 % los
límites), pero las falsas alarmas se multiplican por ocho. Un estanque real también será distinto a los simulados, así que
hay que esperar algo parecido hasta ajustarlo con datos propios.

### Comparado con el modelo anterior

El primer modelo era un autoencoder (`ml/autoencoder/`) que miraba cada lectura por separado. Se midió con sus mismos
datos y parámetros:

- En lecturas nuevas de su propio generador marcaba como anomalía el 6.1 % de las normales. Los límites, ninguna.
- De 7,000 anomalías, no encontró ninguna que los límites no vieran ya.
- En los estanques simulados con día y noche marca el 44 % de las lecturas normales.

No era cuestión de afinarlo. Sus datos sorteaban cada variable por separado, sin relación entre ellas ni con la hora,
y todas las anomalías rompían algún límite. No había nada que aprender aparte de los límites.

### Lo que se probó y no se usó

- **Una regresión lineal con las mismas entradas.** Con las mismas falsas alarmas detectó menos, sobre todo la falla de
  aireación (13 % frente a 67 % en esa prueba).
- **Casi tres veces más datos de entrenamiento.** No mejoró: 87 % en vez de 89 %.
- **Exigir dos lecturas raras seguidas.** Detectaba menos en total y perdía dos de cada tres lecturas equivocadas.

---

### Falsas alarmas y lecturas incompletas

- **Alertas marcadas como falsas.** Cada una sube 25 % el tope de esa causa en ese estanque, hasta el doble como
  máximo, durante 90 días. Solo afecta al pronóstico: los límites los cambia una persona en Configuración.
- **Parámetros sin medir.** El pronóstico no opina sobre una variable que faltó o que casi no tiene historia, y
  sigue con las demás.
- **Lecturas atrasadas.** Cada una se compara con lo que había antes de ella, según su hora de medición.

Los porcentajes de esta página se calcularon con lecturas completas y sin falsas alarmas marcadas.

---

## Los datos simulados

`ml/simulate.py` calcula cada estanque en pasos de 10 minutos con un balance de masa:

- El oxígeno sube con la fotosíntesis, baja con la respiración y tiende a la saturación, que depende de la temperatura
  (Benson y Krause, 1984).
- El pH sigue al oxígeno, porque las algas sacan CO₂ del agua cuando lo producen.
- El amonio entra con el alimento y las bacterias lo convierten en nitrito.
- La lluvia enturbia el agua, la enfría y tapa la luz.

Los sensores tienen ruido, huecos y distinta frecuencia (de 10 a 60 minutos). Los parámetros de cada estanque se sortean
en rangos elegidos a mano. Son razonables para agua cálida, pero no se midieron en ningún estanque.

---

## Entrenar y evaluar

```powershell
pip install -r ml/requirements.txt
python ml/train.py                # menos de un minuto; escribe apps/api/app/ml/forecaster.json
python ml/evaluate.py             # minuto y medio
python ml/evaluate.py --unseen
```

Los pesos van en el repositorio: es un JSON de 90 KB. La API hace la cuenta en Python puro, sin PyTorch ni NumPy, y
tarda cerca de 1.3 ms por lectura (31 ms cuando recalcula el ruido del estanque). Una prueba comprueba que da lo mismo
que el código de entrenamiento.

## Encender y apagar

```env
USE_ML_MODEL=true    # límites y pronóstico
USE_ML_MODEL=false   # solo límites (así está producción)
```

No hay que instalar nada más. Conviene encenderlo primero en un estanque de prueba y contar las falsas alarmas.

## Límites conocidos

- Entrenado y probado solo con datos simulados.
- No se ha medido cuánto baja la detección cuando a las lecturas les faltan parámetros.
- Supone la hora de Colombia para todos los estanques.
- No reemplaza el criterio de quien conoce el estanque.
