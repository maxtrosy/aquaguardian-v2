"""Las lecturas de un periodo, listas para una grafica.

Un sensor que mide cada cinco minutos deja 8.640 lecturas al mes: mas de las que caben en
una pantalla. En vez de promediar, que borraria justo la madrugada en que falto oxigeno,
de cada tramo se dejan las lecturas con el minimo y el maximo de cada parametro.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sqlalchemy.orm import Session

from app.core import clock
from app.ml.features import VARIABLES
from app.repositories import measurements_repository
from app.services import demo_store, pond_service
from app.services.data_service import use_database

Row = Tuple[datetime, Tuple[Optional[float], ...]]


def thin(rows: Sequence[Row], max_points: int) -> List[Row]:
    """A lo sumo `max_points` lecturas reales, sin perder ningun extremo de su tramo."""
    if len(rows) <= max_points:
        return list(rows)
    first, last = rows[0][0], rows[-1][0]
    measured = sum(any(value is not None for value in column) for column in zip(*(values for _, values in rows)))
    parts = max(1, (max_points - 2) // (2 * max(measured, 1)))
    width = (last - first) / parts
    keep = {0, len(rows) - 1}
    extremes: Dict[Tuple[int, int], List[int]] = {}
    for i, (moment, values) in enumerate(rows):
        part = min(int((moment - first) / width), parts - 1)
        for v, value in enumerate(values):
            if value is None:
                continue
            found = extremes.setdefault((part, v), [i, i])
            if value < rows[found[0]][1][v]:
                found[0] = i
            if value > rows[found[1]][1][v]:
                found[1] = i
    keep.update(i for found in extremes.values() for i in found)
    return [rows[i] for i in sorted(keep)]


def get_series(pond_id: str, hours: int, max_points: int, db: Optional[Session] = None) -> Dict[str, Any]:
    since = clock.ago(hours=hours)
    if use_database(db):
        rows = measurements_repository.recent_values(db, pond_id, since, limit=None)
    else:
        rows = pond_service.recent_values(demo_store.owner_of(pond_id), pond_id, since)
    return {
        "total": len(rows),
        "rows": [
            {"timestamp": clock.iso(moment), **dict(zip(VARIABLES, values))} for moment, values in thin(rows, max_points)
        ],
    }
