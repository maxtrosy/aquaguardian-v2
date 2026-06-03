from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.routes.deps import get_current_user_id
from app.schemas.pond import PondCreate, PondUpdate
from app.services import data_service


router = APIRouter(tags=["Ponds"])


@router.get("/ponds", summary="List ponds")
def ponds(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    return data_service.list_ponds(user_id, db=db)


@router.post("/ponds", summary="Create pond")
def ponds_create(payload: PondCreate, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if data_service.pond_exists(user_id, payload.pond_id, db=db):
        raise HTTPException(status_code=409, detail="Pond already exists")
    return data_service.create_pond(user_id, payload, db=db)


@router.get("/ponds/{pond_id}", summary="Get pond by ID")
def ponds_get(pond_id: str, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    pond = data_service.get_pond(user_id, pond_id, db=db)
    if not pond:
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.put("/ponds/{pond_id}", summary="Update pond")
def ponds_update(pond_id: str, payload: PondUpdate, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    pond = data_service.update_pond(user_id, pond_id, payload, db=db)
    if not pond:
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.delete("/ponds/{pond_id}", summary="Delete pond")
def ponds_delete(pond_id: str, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if not data_service.delete_pond(user_id, pond_id, db=db):
        raise HTTPException(status_code=404, detail="Pond not found")
    return {"ok": True}


@router.get("/ponds/{pond_id}/status", summary="Get pond current status")
def ponds_status(pond_id: str, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    status = data_service.get_pond_status(user_id, pond_id, db=db)
    if not status:
        raise HTTPException(status_code=404, detail="Pond not found")
    return status


@router.get("/ponds/{pond_id}/history", summary="Get pond measurement history")
def ponds_history(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    if not data_service.pond_exists(user_id, pond_id, db=db):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.get_pond_history(user_id, pond_id, limit=limit, db=db)


@router.get("/status", summary="Alias: list all pond statuses")
def status_alias(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    return data_service.list_statuses(user_id, db=db)


@router.get("/status/{pond_id}", summary="Alias: get pond status")
def status_pond_alias(pond_id: str, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    return ponds_status(pond_id, user_id, db)


@router.get("/history/{pond_id}", summary="Alias: get pond history")
def history_alias(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    return ponds_history(pond_id, limit=limit, user_id=user_id, db=db)
