from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.routes.deps import get_current_user_id
from app.schemas.pond import PondCreate, PondUpdate
from app.services import demo_store
from app.services.pond_service import (
    create_pond,
    delete_pond,
    get_pond,
    get_pond_history,
    get_pond_status,
    list_ponds,
    list_statuses,
    update_pond,
)


router = APIRouter(tags=["Ponds"])


@router.get("/ponds", summary="List ponds")
def ponds(user_id: str = Depends(get_current_user_id)):
    return list_ponds(user_id)


@router.post("/ponds", summary="Create pond")
def ponds_create(payload: PondCreate, user_id: str = Depends(get_current_user_id)):
    if payload.pond_id in demo_store.get_user_store(user_id)["ponds"]:
        raise HTTPException(status_code=409, detail="Pond already exists")
    return create_pond(user_id, payload)


@router.get("/ponds/{pond_id}", summary="Get pond by ID")
def ponds_get(pond_id: str, user_id: str = Depends(get_current_user_id)):
    pond = get_pond(user_id, pond_id)
    if not pond:
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.put("/ponds/{pond_id}", summary="Update pond")
def ponds_update(pond_id: str, payload: PondUpdate, user_id: str = Depends(get_current_user_id)):
    pond = update_pond(user_id, pond_id, payload)
    if not pond:
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.delete("/ponds/{pond_id}", summary="Delete pond")
def ponds_delete(pond_id: str, user_id: str = Depends(get_current_user_id)):
    if not delete_pond(user_id, pond_id):
        raise HTTPException(status_code=404, detail="Pond not found")
    return {"ok": True}


@router.get("/ponds/{pond_id}/status", summary="Get pond current status")
def ponds_status(pond_id: str, user_id: str = Depends(get_current_user_id)):
    status = get_pond_status(user_id, pond_id)
    if not status:
        raise HTTPException(status_code=404, detail="Pond not found")
    return status


@router.get("/ponds/{pond_id}/history", summary="Get pond measurement history")
def ponds_history(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
):
    if pond_id not in demo_store.get_user_store(user_id)["ponds"]:
        raise HTTPException(status_code=404, detail="Pond not found")
    return get_pond_history(user_id, pond_id, limit=limit)


@router.get("/status", summary="Alias: list all pond statuses")
def status_alias(user_id: str = Depends(get_current_user_id)):
    return list_statuses(user_id)


@router.get("/status/{pond_id}", summary="Alias: get pond status")
def status_pond_alias(pond_id: str, user_id: str = Depends(get_current_user_id)):
    return ponds_status(pond_id, user_id)


@router.get("/history/{pond_id}", summary="Alias: get pond history")
def history_alias(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
):
    return ponds_history(pond_id, limit=limit, user_id=user_id)
