"""Phase 13: hybrid settings (global defaults + per-pond overrides) and the
integration that makes the rules engine use the effective per-pond thresholds."""


# ── Global settings ──────────────────────────────────────────────────────────

def test_get_global_settings(client, admin_headers):
    response = client.get("/settings", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["thresholds"]["phMin"] == 6.5
    assert data["thresholds"]["phMax"] == 8.5


def test_put_global_settings(client, admin_headers):
    response = client.put("/settings", headers=admin_headers, json={"ph_max": 8.0})
    assert response.status_code == 200
    assert response.json()["ph_max"] == 8.0
    # Persists on re-fetch
    again = client.get("/settings", headers=admin_headers).json()
    assert again["ph_max"] == 8.0


# ── Effective per-pond settings ──────────────────────────────────────────────

def test_pond_effective_without_override_uses_global(client, admin_headers):
    client.put("/settings", headers=admin_headers, json={"ph_max": 8.1})
    response = client.get("/settings/ponds/pond-001", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["override"] is None
    assert data["effective"]["ph_max"] == 8.1


def test_put_pond_override_and_effective_merge(client, admin_headers):
    # Global keeps ph_min, override changes ph_max only.
    client.put("/settings", headers=admin_headers, json={"ph_min": 6.4})
    response = client.put("/settings/ponds/pond-001", headers=admin_headers, json={"ph_max": 7.0})
    assert response.status_code == 200
    data = response.json()
    assert data["override"] is not None
    assert data["effective"]["ph_max"] == 7.0
    assert data["effective"]["ph_min"] == 6.4  # inherited from global


def test_pond_override_persists(client, admin_headers):
    client.put("/settings/ponds/pond-002", headers=admin_headers, json={"turbidity_max": 22.0})
    again = client.get("/settings/ponds/pond-002", headers=admin_headers).json()
    assert again["effective"]["turbidity_max"] == 22.0


# ── Phase 14: analysis/monitoring frequency is stored as a setting ────────────

def test_global_settings_expose_inference_frequency(client, admin_headers):
    data = client.get("/settings", headers=admin_headers).json()
    assert data["aiConfig"]["inferenceFrequency"] == 15


def test_put_global_inference_frequency_persists(client, admin_headers):
    response = client.put("/settings", headers=admin_headers, json={"aiConfig": {"inferenceFrequency": 10}})
    assert response.status_code == 200
    again = client.get("/settings", headers=admin_headers).json()
    assert again["aiConfig"]["inferenceFrequency"] == 10


def test_pond_inference_frequency_override(client, admin_headers):
    client.put("/settings", headers=admin_headers, json={"aiConfig": {"inferenceFrequency": 20}})
    # Pond without override inherits the global frequency.
    inherited = client.get("/settings/ponds/pond-003", headers=admin_headers).json()
    assert inherited["effective"]["aiConfig"]["inferenceFrequency"] == 20
    # Pond override wins.
    client.put("/settings/ponds/pond-001", headers=admin_headers, json={"aiConfig": {"inferenceFrequency": 5}})
    overridden = client.get("/settings/ponds/pond-001", headers=admin_headers).json()
    assert overridden["effective"]["aiConfig"]["inferenceFrequency"] == 5


def test_user_without_access_cannot_edit_pond_settings(client, finca_headers):
    response = client.put("/settings/ponds/pond-001", headers=finca_headers, json={"ph_max": 7.0})
    assert response.status_code == 404


def test_invalid_settings_input_is_rejected(client, admin_headers):
    response = client.put("/settings", headers=admin_headers, json={"ph_min": 9.0, "ph_max": 6.0})
    assert response.status_code == 422


# ── Anomaly engine uses effective settings ───────────────────────────────────

def _measurement(ph):
    return {"pond_id": "pond-001", "temperature": 26.0, "ph": ph, "oxygen": 6.0, "turbidity": 10.0}


def test_measurement_within_default_thresholds_is_not_anomaly(client, admin_headers):
    response = client.post("/measurements", headers=admin_headers, json=_measurement(8.0))
    assert response.status_code == 200
    body = response.json()
    assert body["analysis"]["is_anomaly"] is False
    assert body["alert"] is None


def test_measurement_breaches_pond_override_and_creates_alert(client, admin_headers):
    # Tighten ph_max for pond-001 only, then send ph above the new limit.
    client.put("/settings/ponds/pond-001", headers=admin_headers, json={"ph_max": 7.0})
    response = client.post("/measurements", headers=admin_headers, json=_measurement(8.0))
    assert response.status_code == 200
    body = response.json()
    assert body["analysis"]["is_anomaly"] is True
    assert body["alert"] is not None
    assert body["alert"]["pond_id"] == "pond-001"


# ── Phase 15: end-to-end settings-driven alert validation (pond-004) ─────────
# Mirrors docs/SETTINGS_ALERTS_VALIDATION.md. pond-004 belongs to the demo owner
# "finca", who has write access to it.

def _pond004_measurement(ph, turbidity=20.0):
    return {"pond_id": "pond-004", "temperature": 28.0, "ph": ph, "oxygen": 6.0, "turbidity": turbidity}


def test_pond004_out_of_range_measurement_creates_alert(client, finca_headers):
    client.put("/settings/ponds/pond-004", headers=finca_headers, json={"ph_max": 7.6, "turbidity_max": 30.0})
    response = client.post("/measurements", headers=finca_headers, json=_pond004_measurement(8.2))
    assert response.status_code == 200
    body = response.json()
    assert body["analysis"]["is_anomaly"] is True
    assert body["alert"] is not None
    assert body["alert"]["pond_id"] == "pond-004"


def test_pond004_in_range_measurement_creates_no_alert(client, finca_headers):
    client.put("/settings/ponds/pond-004", headers=finca_headers, json={"ph_max": 7.6, "turbidity_max": 30.0})
    response = client.post("/measurements", headers=finca_headers, json=_pond004_measurement(7.2, turbidity=25.0))
    assert response.status_code == 200
    body = response.json()
    assert body["analysis"]["is_anomaly"] is False
    assert body["alert"] is None
