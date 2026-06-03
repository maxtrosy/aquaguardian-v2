def test_multi_user_scoping_after_measurement(client, admin_headers, finca_headers, tecnico_headers):
    payload = {
        "pond_id": "finca-pond-001",
        "temperature": 34,
        "ph": 5.7,
        "oxygen": 2.8,
        "turbidity": 85,
        "nitrite": 0.6,
        "ammonia": 0.7,
    }
    response = client.post("/measurements", headers=finca_headers, json=payload)
    assert response.status_code == 200
    alert_id = response.json()["alert"]["id"]

    finca_alerts = client.get("/alerts", headers=finca_headers).json()
    admin_alerts = client.get("/alerts", headers=admin_headers).json()
    tecnico_alerts = client.get("/alerts", headers=tecnico_headers).json()

    created_alert = {"id": alert_id, "pond_id": "finca-pond-001"}
    assert created_alert in [{"id": item["id"], "pond_id": item["pond_id"]} for item in finca_alerts]
    assert created_alert not in [{"id": item["id"], "pond_id": item["pond_id"]} for item in admin_alerts]
    assert created_alert not in [{"id": item["id"], "pond_id": item["pond_id"]} for item in tecnico_alerts]

    admin_ponds = {item["pond_id"] for item in client.get("/ponds", headers=admin_headers).json()}
    finca_ponds = {item["pond_id"] for item in client.get("/ponds", headers=finca_headers).json()}
    tecnico_ponds = {item["pond_id"] for item in client.get("/ponds", headers=tecnico_headers).json()}

    assert admin_ponds == {"pond-001", "pond-002", "pond-003"}
    assert finca_ponds == {"finca-pond-001", "finca-pond-002"}
    assert tecnico_ponds == {"tech-pond-001"}
