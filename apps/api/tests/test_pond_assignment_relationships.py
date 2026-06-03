from sqlalchemy.orm import configure_mappers


def test_pond_assignment_relationships_are_disambiguated():
    configure_mappers()


def test_login_admin_users_and_assignment_flow(client):
    login = client.post(
        "/auth/login",
        json={"email": "admin@aquaguardian.com", "password": "aquaguardian123"},
    )
    assert login.status_code == 200
    token = login.json()["auth"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    users = client.get("/admin/users", headers=headers)
    assert users.status_code == 200

    created = client.post(
        "/admin/users",
        headers=headers,
        json={"email": "mapper-tech@example.com", "name": "Mapper Tech", "role": "technician"},
    )
    assert created.status_code == 200

    assignment = client.post(
        f"/admin/users/{created.json()['id']}/pond-assignments",
        headers=headers,
        json={"pond_id": "pond-001", "role": "technician"},
    )
    assert assignment.status_code == 200
    assert assignment.json()["pond_id"] == "pond-001"
