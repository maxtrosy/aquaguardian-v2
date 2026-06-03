import os
import subprocess
import sys


def run_python(code: str, env: dict) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    merged_env.update(env)
    merged_env.pop("DATABASE_URL", None)
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=os.getcwd(),
        env=merged_env,
        capture_output=True,
        text=True,
    )


def test_production_missing_and_invalid_token_return_401():
    code = r"""
from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)
checks = [
    client.get('/auth/me'),
    client.get('/ponds'),
    client.get('/auth/me', headers={'Authorization': 'Bearer invalid.token'}),
    client.get('/ponds', headers={'Authorization': 'Bearer invalid.token'}),
    client.get('/auth/me', headers={'Authorization': 'Bearer dev-token-dev-admin'}),
    client.get('/ponds', headers={'Authorization': 'Bearer dev-token-dev-admin'}),
]
print([response.status_code for response in checks])
assert [response.status_code for response in checks] == [401, 401, 401, 401, 401, 401]
"""
    result = run_python(
        code,
        {
            "ENVIRONMENT": "production",
            "USE_DATABASE": "false",
            "JWT_SECRET_KEY": "test-secure-secret-for-production-auth-tests",
        },
    )
    assert result.returncode == 0, result.stderr + result.stdout


def test_production_insecure_jwt_secret_fails_startup():
    result = run_python(
        "from app.main import app",
        {
            "ENVIRONMENT": "production",
            "USE_DATABASE": "false",
            "JWT_SECRET_KEY": "change-me-in-production",
        },
    )
    assert result.returncode != 0
    assert "JWT_SECRET_KEY must be configured securely in production" in (result.stderr + result.stdout)


def test_development_missing_token_still_falls_back_to_dev_admin(client):
    response = client.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["id"] == "dev-admin"
