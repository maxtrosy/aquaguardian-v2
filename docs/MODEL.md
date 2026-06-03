# AquaGuardian — Modelo de Detección de Anomalías (Fase 4)

## Motor híbrido

AquaGuardian usa dos motores en cascada:

1. **PyTorch Autoencoder** (`pytorch-ae-v1`) — activado con `USE_ML_MODEL=true` y artifacts presentes
2. **Rules fallback** (`rules-mvp-v1`) — siempre activo, usado cuando el modelo no está disponible

La API nunca crashea independientemente del engine activo. El campo `engine` en la respuesta indica cuál se usó.

---

## Features

| Feature | Alias | Unidad | Rango normal |
|---|---|---|---|
| temperature | — | °C | 24–30 |
| ph | — | — | 6.8–7.8 |
| oxygen | dissolved_oxygen | mg/L | 5.5–8.0 |
| turbidity | — | NTU | 5–30 |
| nitrite | — | mg/L | 0.0–0.25 |
| ammonia | — | mg/L | 0.0–0.25 |

`dissolved_oxygen` se acepta como alias de `oxygen`.

---

## Arquitectura del autoencoder

```
Input (6)
  └─ Encoder
       Linear(6→16) → ReLU
       Linear(16→8) → ReLU
       Linear(8→3)  → ReLU
            │
       Latent space (3)
            │
  └─ Decoder
       Linear(3→8)  → ReLU
       Linear(8→16) → ReLU
       Linear(16→6)
Output (6) — reconstrucción escalada
```

**Loss:** MSE (Mean Squared Error) en espacio escalado  
**Anomalía:** `reconstruction_error > threshold`

---

## Dataset sintético

Generado por `ml/generate_dataset.py`:

| Tipo | Filas | Descripción |
|---|---|---|
| Normal | 5000 | Muestreo uniforme en rangos normales |
| Anomalía | 1000 | 7 patrones: pH bajo/alto, O2 bajo, turbidez alta, NH3 alta, NO2 alto, temperatura extrema, crítica combinada |

Guardado en `ml/data/synthetic_water_quality.csv` (excluido del repo).

---

## Entrenamiento

```powershell
python ml/generate_dataset.py   # genera dataset
python ml/train.py              # entrena modelo (80 épocas, batch 64, lr 0.001)
python ml/evaluate.py           # evalúa precision/recall/F1
```

Opciones de `train.py`:
```
--epochs N        (default: 80)
--batch-size N    (default: 64)
--lr FLOAT        (default: 0.001)
--percentile N    (default: 95)
```

---

## Threshold

```
threshold = percentile_95(reconstruction_error sobre datos normales de entrenamiento)
```

Resultado del entrenamiento local:

| Métrica | Valor |
|---|---|
| threshold (p95) | 1.000241 |
| train_loss | 0.478943 |
| normal_error_mean | 0.476054 |
| normal_error_std | 0.282510 |
| training_samples | 5000 |

---

## Niveles de severidad

| Condición | severity | status |
|---|---|---|
| score ≤ threshold | normal | normal |
| threshold < score ≤ threshold×1.5 | low | warning |
| threshold×1.5 < score ≤ threshold×2.5 | medium | warning |
| score > threshold×2.5 | high | critical |

---

## Artifacts

| Archivo | Descripción | Git |
|---|---|---|
| `autoencoder.pt` | Pesos del modelo (state_dict) | ❌ ignorado |
| `scaler.joblib` | StandardScaler entrenado | ❌ ignorado |
| `metadata.json` | Nombre, versión, features, estrategia | ✅ puede subirse |
| `metrics.json` | Threshold, loss, percentiles | ✅ puede subirse |

Ruta: `apps/api/app/ml/artifacts/`

---

## Reglas fallback

Activas siempre como segundo nivel. Score acumulado (max 1.0), threshold fijo en 0.4:

| Condición | Contribución |
|---|---|
| pH < 6.5 o > 8.5 | +0.30 |
| oxygen < 4.0 mg/L | +0.35 |
| temperature > 32°C | +0.20 |
| temperature < 20°C | +0.10 |
| turbidity > 50 NTU | +0.25 |
| ammonia > 0.5 mg/L | +0.25 |
| nitrite > 0.5 mg/L | +0.25 |

---

## Activar / desactivar

```env
# Desactivado (producción, Render)
USE_ML_MODEL=false

# Activado (local, después de entrenar)
USE_ML_MODEL=true
ML_ARTIFACTS_DIR=app/ml/artifacts
```

---

## Por qué no se suben los binarios al repo

- `autoencoder.pt`: ~7KB en este MVP, pero escala con arquitecturas más grandes
- `scaler.joblib`: binario específico de la versión de sklearn
- El CSV tiene 6000 filas generadas sintéticamente — reproducible con el script
- Política general: los artifacts se regeneran del código fuente

---

## Limitaciones del MVP

- Dataset 100% sintético: los rangos son estimados, no medidos en estanques reales
- Threshold alto (1.0): el modelo aún no discrimina con alta precisión anomalías sutiles
- Sin contexto temporal: cada medición se analiza de forma independiente (sin LSTM)
- No reemplaza criterio experto en acuicultura
