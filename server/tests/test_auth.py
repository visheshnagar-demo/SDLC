from server.database import get_password_hash
from server.models import User
from server.services.auth_service import decode_access_token


def test_doctor_login_success(client):
    # AC: The system validates credentials against the database using bcrypt and issues a signed JWT
    # AC: The frontend router automatically redirects the user to their designated dashboard (/doctor/dashboard)
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "doctorpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "doctor@example.com"
    assert data["user"]["role"] == "doctor"
    assert data["redirect_url"] == "/doctor/dashboard"

    # Verify JWT payload contains user claims
    payload = decode_access_token(data["access_token"])
    assert payload["email"] == "doctor@example.com"
    assert payload["role"] == "doctor"
    assert "sub" in payload


def test_doctor_login_case_insensitive_role(client):
    # AC: Role selection is case-insensitive (e.g. Doctor vs doctor)
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "doctorpassword",
            "role": "Doctor",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["role"] == "doctor"
    assert data["redirect_url"] == "/doctor/dashboard"


def test_patient_login_success(client):
    # AC: Patient login validates credentials and provides redirection to /patient/dashboard
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "patient@example.com",
            "password": "patientpassword",
            "role": "patient",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "patient@example.com"
    assert data["user"]["role"] == "patient"
    assert data["redirect_url"] == "/patient/dashboard"

    payload = decode_access_token(data["access_token"])
    assert payload["email"] == "patient@example.com"
    assert payload["role"] == "patient"


def test_login_without_explicit_role(client):
    # AC: Login without explicit role succeeds and returns user's database role and redirect
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "doctorpassword",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["role"] == "doctor"
    assert data["redirect_url"] == "/doctor/dashboard"


def test_login_invalid_password(client):
    # AC: The UI receives clear error messages for invalid credentials
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "wrongpassword123",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


def test_login_nonexistent_user(client):
    # AC: Invalid user attempt returns 401 with user-friendly error message
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nonexistent.user@hospital.com",
            "password": "somepassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


def test_login_role_mismatch_doctor_attempting_patient_portal(client):
    # AC: Selecting mismatched role (e.g. Doctor credentials on Patient role) returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "doctorpassword",
            "role": "patient",
        },
    )
    assert response.status_code == 401
    assert "Invalid credentials for the selected role" in response.json()["detail"]


def test_login_role_mismatch_patient_attempting_doctor_portal(client):
    # AC: Selecting mismatched role (e.g. Patient credentials on Doctor role) returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "patient@example.com",
            "password": "patientpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "Invalid credentials for the selected role" in response.json()["detail"]


def test_login_missing_required_fields(client):
    # AC: Input validation rejects payloads missing email or password with 422
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "doctor@example.com"},
    )
    assert response.status_code == 422


def test_login_deactivated_user(client, db_session):
    # AC: Deactivated users cannot log in
    deactivated = User(
        id="deactivated-user-id",
        email="inactive.doctor@example.com",
        hashed_password=get_password_hash("doctorpassword"),
        role="doctor",
        is_active=False,
        is_verified=True,
    )
    db_session.add(deactivated)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive.doctor@example.com",
            "password": "doctorpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "deactivated" in response.json()["detail"].lower()


def test_get_current_user_me_authenticated(client):
    # AC: JWT token enables authenticated access to protected endpoints
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "doctorpassword",
            "role": "doctor",
        },
    )
    token = login_resp.json()["access_token"]

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    user_data = me_resp.json()
    assert user_data["email"] == "doctor@example.com"
    assert user_data["role"] == "doctor"
    assert user_data["is_active"] is True


def test_get_current_user_me_unauthenticated(client):
    # AC: Requests without authorization header return 401
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_get_current_user_me_invalid_token(client):
    # AC: Invalid token returns 401
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert response.status_code == 401


def test_user_registration_and_login_flow(client):
    # AC: New doctor/patient registration and subsequent login flow
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.doctor@medcore.com",
            "password": "securepassword123",
            "role": "doctor",
        },
    )
    assert reg_resp.status_code == 201
    user_info = reg_resp.json()
    assert user_info["email"] == "new.doctor@medcore.com"
    assert user_info["role"] == "doctor"

    # Now login with the newly registered user
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "email": "new.doctor@medcore.com",
            "password": "securepassword123",
            "role": "doctor",
        },
    )
    assert login_resp.status_code == 200
    data = login_resp.json()
    assert data["redirect_url"] == "/doctor/dashboard"


def test_user_registration_duplicate_email(client):
    # AC: Duplicate email registration returns 409 conflict
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "doctor@example.com",
            "password": "password123",
            "role": "doctor",
        },
    )
    assert response.status_code == 409
