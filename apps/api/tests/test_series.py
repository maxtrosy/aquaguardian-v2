from datetime import timedelta

from app.core import clock
from app.models.measurement import Measurement
from app.services.series_service import thin


def month(count=8640):
    start = clock.ago(days=30)
    return [
        (start + timedelta(minutes=5 * i), (27.0, 7.2, 6.0 + (i % 288) / 288, 15.0, None, None)) for i in range(count)
    ]


def test_a_month_fits_in_a_chart_without_losing_its_worst_moment():
    rows = month()
    rows[4000] = (rows[4000][0], (27.0, 7.2, 1.1, 15.0, None, None))
    rows[6000] = (rows[6000][0], (27.0, 7.2, 6.4, 900.0, None, None))
    thinned = thin(rows, 1000)
    assert 200 < len(thinned) <= 1000
    assert rows[4000] in thinned and rows[6000] in thinned
    assert (thinned[0], thinned[-1]) == (rows[0], rows[-1])
    assert thinned == sorted(thinned, key=lambda row: row[0])


def test_few_readings_are_not_touched():
    rows = month(300)
    assert thin(rows, 1000) == rows
    assert thin([], 1000) == []


def test_series_of_a_period(api):
    with api.Session() as db:
        for hours, oxygen in ((200, 1), (30, 2), (3, 3), (1, None)):
            db.add(Measurement(pond_id="norte", timestamp=clock.ago(hours=hours), oxygen=oxygen, temperature=27))
        db.commit()
    ask = lambda hours, who="duena": api.get("/ponds/norte/series", who, params={"hours": hours})  # noqa: E731
    assert [row["oxygen"] for row in ask(24).json()["rows"]] == [3, None]
    assert [row["oxygen"] for row in ask(168).json()["rows"]] == [2, 3, None]
    assert ask(24).json()["total"] == 2
    assert set(ask(24).json()["rows"][0]) == {"timestamp", "temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia"}
    assert ask(24, "otra").status_code == 404
    assert ask(24, "lector").status_code == 200
    assert ask(0).status_code == 422


def test_series_in_memory(client, finca_headers):
    result = client.get("/ponds/pond-004/series", headers=finca_headers, params={"hours": 12}).json()
    assert 11 <= result["total"] == len(result["rows"]) <= 13
    assert client.get("/ponds/pond-001/series", headers=finca_headers).status_code == 404
