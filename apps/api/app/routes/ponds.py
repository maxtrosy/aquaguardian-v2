from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_write_access, require_admin, assert_pond_access
from app.db.session import get_db
from app.routes.deps import CurrentUser, get_current_user, get_current_user_id
from app.schemas.pond import PondCreate, PondUpdate
from app.services import data_service


router = APIRouter(tags=["Ponds"])


@router.get("/ponds", summary="List ponds")
def ponds(
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    return data_service.list_ponds(current_user.id, db=db, role=current_user.role)


@router.post("/ponds", summary="Create pond")
def ponds_create(
    payload: PondCreate,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    if data_service.pond_exists(current_user.id, payload.pond_id, db=db):
        raise HTTPException(status_code=409, detail="Pond already exists")
    return data_service.create_pond(current_user.id, payload, db=db)


@router.get("/ponds/{pond_id}", summary="Get pond by ID")
def ponds_get(
    pond_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    pond = data_service.get_pond(current_user.id, pond_id, db=db)
    if not pond:
        # Admin fallback: try without user filter
        if current_user.is_admin() and data_service.use_database(db):
            from app.repositories.ponds_repository import get_pond_by_id
            from app.repositories.ponds_repository import pond_to_dict
            row = db.query(__import__("app.models.pond", fromlist=["Pond"]).Pond).filter_by(pond_id=pond_id).first()
            if row:
                return pond_to_dict(row)
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.put("/ponds/{pond_id}", summary="Update pond")
def ponds_update(
    pond_id: str,
    payload: PondUpdate,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    pond = data_service.update_pond(current_user.id, pond_id, payload, db=db)
    if not pond:
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.delete("/ponds/{pond_id}", summary="Delete pond — admin only")
def ponds_delete(
    pond_id: str,
    current_user: CurrentUser = Depends(require_admin),
    db: Optional[Session] = Depends(get_db),
):
    if not data_service.delete_pond(current_user.id, pond_id, db=db):
        raise HTTPException(status_code=404, detail="Pond not found")
    return {"ok": True}


@router.get("/ponds/{pond_id}/status", summary="Get pond current status")
def ponds_status(
    pond_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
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
def status_alias(
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    return data_service.list_statuses(current_user.id, db=db)


@router.get("/status/{pond_id}", summary="Alias: get pond status")
def status_pond_alias(
    pond_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    return ponds_status(pond_id, user_id, db)


@router.get("/history/{pond_id}", summary="Alias: get pond history")
def history_alias(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    return ponds_history(pond_id, limit=limit, user_id=user_id, db=db)
