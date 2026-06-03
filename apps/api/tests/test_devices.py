def test_edge_devices_by_user(client, admin_headers, finca_headers, tecnico_headers):
    admin = client.get("/edge/devices", headers=admin_headers).json()
    finca = client.get("/edge/devices", headers=finca_headers).json()
    tecnico = client.get("/edge/devices", headers=tecnico_headers).json()
    assert {item["device_id"] for item in admin} == {"edge-001", "edge-002", "edge-003"}
    assert {item["device_id"] for item in finca} == {"finca-edge-001", "finca-edge-002"}
    assert {item["device_id"] for item in tecnico} == {"tech-edge-001"}


def test_devices_alias_matches_edge_devices(client, finca_headers):
    edge = client.get("/edge/devices", headers=finca_headers).json()
    alias = client.get("/devices", headers=finca_headers).json()
    assert alias == edge
