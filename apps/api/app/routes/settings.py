from fastapi import APIRouter, Depends, HTTPException

from app.routes.deps import get_current_user_id
from app.schemas.settings import SettingsPayload
from app.services import demo_store


router = APIRouter(tags=["Settings"])


def _model_dict(payload: SettingsPayload):
    if hasattr(payload, "model_dump"):
        return payload.model_dump(exclude_unset=True)
    return payload.dict(exclude_unset=True)


@router.get("/settings/{pond_id}", summary="Get pond settings")
def get_settings(pond_id: str, user_id: str = Depends(get_current_user_id)):
    store = demo_store.get_user_store(user_id)
    if pond_id not in store["ponds"]:
        raise HTTPException(status_code=404, detail="Pond not found")
    if pond_id not in store["settings"]:
        store["settings"][pond_id] = demo_store.default_settings(pond_id)
    return store["settings"][pond_id]


@router.put("/settings/{pond_id}", summary="Update pond settings")
def update_settings(pond_id: str, payload: SettingsPayload, user_id: str = Depends(get_current_user_id)):
    store = demo_store.get_user_store(user_id)
    if pond_id not in store["ponds"]:
        raise HTTPException(status_code=404, detail="Pond not found")

    current = dict(store["settings"].get(pond_id, demo_store.default_settings(pond_id)))
    data = _model_dict(payload)
    thresholds = data.pop("thresholds", None)
    if thresholds:
        current["ph_min"] = thresholds.get("phMin", current["ph_min"])
        current["ph_max"] = thresholds.get("phMax", current["ph_max"])
        current["temperature_min"] = thresholds.get("tempMin", current["temperature_min"])
        current["temperature_max"] = thresholds.get("tempMax", current["temperature_max"])
        current["turbidity_max"] = thresholds.get("turbidityMax", current["turbidity_max"])
        current["oxygen_min"] = thresholds.get("oxygenMin", current["oxygen_min"])
    for key, value in data.items():
        if value is not None:
            current[key] = value
    current["updated_at"] = demo_store.utc_now()
    store["settings"][pond_id] = demo_store.settings_response(pond_id, current)
    return store["settings"][pond_id]
