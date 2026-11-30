from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from app.core.security import create_access_token
from app.models.user import User


def test_register_success(client: TestClient):
    payload = {
        "email": "newengineer@example.com",
        "full_name": "Jordan Lee",
        "password": "SecurePassword2026!",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "newengineer@example.com"
    assert data["user"]["full_name"] == "Jordan Lee"
    assert data["user"]["is_active"] is True
    assert "password" not in data["user"]
    assert "hashed_password" not in data["user"]


def test_register_duplicate_email(client: TestClient, test_user: User):
    payload = {
        "email": test_user.email,
        "full_name": "Imposter User",
        "password": "ValidPassword999#",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"].lower()


@pytest.mark.parametrize(
    "invalid_password",
    [
        "short1!",           # < 8 chars
        "nouppercase123!",   # no uppercase
        "NOLOWERCASE123!",   # no lowercase
        "NoDigitsHere!@#",   # no digits
        "NoSpecialChar123",  # no special char
    ],
)
def test_register_weak_passwords(client: TestClient, invalid_password: str):
    payload = {
        "email": "dev@example.com",
        "full_name": "Dev Tester",
        "password": invalid_password,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_login_success(client: TestClient, test_user: User):
    payload = {
        "email": "testuser@example.com",
        "password": "ValidPass123!@#",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["id"] == test_user.id
    assert "hashed_password" not in data["user"]


def test_login_oauth_form(client: TestClient, test_user: User):
    response = client.post(
        "/api/v1/auth/login/oauth",
        data={
            "username": "testuser@example.com",
            "password": "ValidPass123!@#",
        },
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password(client: TestClient, test_user: User):
    payload = {
        "email": test_user.email,
        "password": "WrongPassword999!",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "invalid email or password" in response.json()["detail"].lower()


def test_login_nonexistent_email(client: TestClient):
    payload = {
        "email": "ghost@example.com",
        "password": "SomePassword123!",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401


def test_login_deactivated_account(client: TestClient, db_session, test_user: User):
    test_user.is_active = False
    db_session.add(test_user)
    db_session.commit()

    payload = {
        "email": test_user.email,
        "password": "ValidPass123!@#",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 403
    assert "deactivated" in response.json()["detail"].lower()


def test_get_current_user_me(client: TestClient, test_user: User, auth_headers: dict):
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_user.id
    assert data["email"] == test_user.email
    assert data["full_name"] == test_user.full_name
    assert "password" not in data
    assert "hashed_password" not in data


def test_get_current_user_unauthorized_no_token(client: TestClient):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_get_current_user_invalid_token(client: TestClient):
    headers = {"Authorization": "Bearer invalid.jwt.token"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 401


def test_get_current_user_expired_token(client: TestClient, test_user: User):
    expired_token = create_access_token(
        subject=test_user.id,
        email=test_user.email,
        expires_delta=timedelta(minutes=-15),  # expired 15 minutes ago
    )
    headers = {"Authorization": f"Bearer {expired_token}"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 401


def test_change_password_flow(client: TestClient, test_user: User, auth_headers: dict):
    # Step 1: Change password
    change_payload = {
        "current_password": "ValidPass123!@#",
        "new_password": "BrandNewPassword2026$",
    }
    res = client.post(
        "/api/v1/auth/change-password",
        json=change_payload,
        headers=auth_headers,
    )
    assert res.status_code == 200
    assert res.json()["success"] is True

    # Step 2: Old password should now fail
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": test_user.email, "password": "ValidPass123!@#"},
    )
    assert old_login.status_code == 401

    # Step 3: New password should succeed
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": test_user.email, "password": "BrandNewPassword2026$"},
    )
    assert new_login.status_code == 200


def test_change_password_wrong_current(client: TestClient, auth_headers: dict):
    change_payload = {
        "current_password": "IncorrectCurrentPassword!",
        "new_password": "BrandNewPassword2026$",
    }
    res = client.post(
        "/api/v1/auth/change-password",
        json=change_payload,
        headers=auth_headers,
    )
    assert res.status_code == 400


def test_resource_ownership_isolation(
    client: TestClient, test_user: User, second_user: User, auth_headers: dict
):
    # User A accesses User A's resource -> Allowed
    allowed_res = client.get(
        f"/api/v1/auth/demo-ownership/{test_user.id}",
        headers=auth_headers,
    )
    assert allowed_res.status_code == 200

    # User A attempts to access User B's resource -> Isolated / 404 Not Found
    isolated_res = client.get(
        f"/api/v1/auth/demo-ownership/{second_user.id}",
        headers=auth_headers,
    )
    assert isolated_res.status_code == 404
    assert "not found" in isolated_res.json()["detail"].lower()


def test_logout(client: TestClient, auth_headers: dict):
    response = client.post("/api/v1/auth/logout", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["success"] is True
