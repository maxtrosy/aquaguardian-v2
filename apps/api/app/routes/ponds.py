from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_admin, require_pond, require_write_access
from app.db.session import get_db
from app.routes.deps import CurrentUser, get_current_user
from app.schemas.pond import PondCreate, PondUpdate
from app.services import data_service, series_service


router = APIRouter(tags=["Ponds"])


def found(pond):
    if not pond:
        raise HTTPException(status_code=404, detail="Pond not found")
    return pond


@router.get("/ponds", summary="List ponds")
def ponds(current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    return data_service.list_ponds(current_user.id, db=db, is_admin=current_user.is_admin())


@router.post("/ponds", summary="Create pond")
def ponds_create(
    payload: PondCreate,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    try:
        return data_service.create_pond(current_user.id, payload, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/ponds/{pond_id}", summary="Get pond by ID")
def ponds_get(
    pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)
):
    return found(data_service.get_pond(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()))


@router.put("/ponds/{pond_id}", summary="Update pond")
def ponds_update(
    pond_id: str,
    payload: PondUpdate,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    require_pond(current_user, pond_id, db, write=True)
    return found(data_service.update_pond(current_user.id, pond_id, payload, db=db, is_admin=current_user.is_admin()))


@router.delete("/ponds/{pond_id}", summary="Delete pond — admin only")
def ponds_delete(
    pond_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)
):
    """Deletes the pond with its readings, alerts, devices, settings and assignments."""
    found(data_service.delete_pond(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()))
    return {"ok": True}


@router.get("/ponds/{pond_id}/status", summary="Get pond current status")
@router.get("/status/{pond_id}", summary="Alias: get pond status")
def ponds_status(
    pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)
):
    return found(data_service.get_pond_status(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()))


@router.get("/ponds/{pond_id}/history", summary="Get pond measurement history")
@router.get("/history/{pond_id}", summary="Alias: get pond history")
def ponds_history(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    """The latest ``limit`` readings (1000 at most), oldest first."""
    require_pond(current_user, pond_id, db)
    return data_service.get_pond_history(pond_id, limit=limit, db=db)


@router.get("/ponds/{pond_id}/series", summary="Get the readings of a period, thinned out for a chart")
def ponds_series(
    pond_id: str,
    hours: int = Query(default=24, ge=1, le=24 * 92),
    max_points: int = Query(default=1000, ge=50, le=20_000),
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    """
    Only the time and the parameters, oldest first. When there are more than
    ``max_points``, each stretch of the period keeps the readings with the lowest and the
    highest value of each parameter. ``total`` says how many there were.
    """
    require_pond(current_user, pond_id, db)
    return series_service.get_series(pond_id, hours, max_points, db=db)


@router.get("/status", summary="List all pond statuses")
def status_list(current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    return data_service.list_statuses(current_user.id, db=db, is_admin=current_user.is_admin())
