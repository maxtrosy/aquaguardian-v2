def _is_jwt(token: str) -> bool:
    """JWT has three base64url parts separated by dots."""
    parts = token.split(".")
    return len(parts) == 3 and all(parts)


def test_login_admin(client):
    response = client.post("/auth/login", json={"email": "admin@aquaguardian.com", "password": "aquaguardian123"})
    assert response.status_code == 200
    data = response.json()
    assert _is_jwt(data["auth"]["access_token"])
    assert data["auth"]["token_type"] == "bearer"
    assert data["user"]["id"] == "dev-admin"


def test_login_finca(client):
    response = client.post("/auth/login", json={"email": "finca@aquaguardian.com", "password": "finca12345"})
    assert response.status_code == 200
    data = response.json()
    assert _is_jwt(data["auth"]["access_token"])
    assert data["user"]["id"] == "user-finca"


def test_login_tecnico(client):
    response = client.post("/auth/login", json={"email": "tecnico@aquaguardian.com", "password": "tecnico123"})
    assert response.status_code == 200
    data = response.json()
    assert _is_jwt(data["auth"]["access_token"])
    assert data["user"]["id"] == "user-tecnico"


def test_login_wrong_password(client):
    response = client.post("/auth/login", json={"email": "finca@aquaguardian.com", "password": "bad-password"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_auth_me_with_finca_token(client, finca_headers):
    response = client.get("/auth/me", headers=finca_headers)
    assert response.status_code == 200
    assert response.json()["id"] == "user-finca"
    assert response.json()["name"] == "Finca Demo"


def test_auth_me_without_token_falls_back_to_dev_admin(client):
    response = client.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["id"] == "dev-admin"
