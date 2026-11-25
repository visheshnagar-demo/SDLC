from server.database import get_password_hash
from server.models import User


# --- AC1: Role-Based Login Selection & Authentication ---


def test_doctor_login_success(client):
    # AC: Doctor enters credentials, selects 'doctor' role, and authenticates successfully
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 3600
    assert data["user"]["email"] == "doctor@hospital.com"
    assert data["user"]["role"] == "doctor"


def test_patient_login_success(client):
    # AC: Patient enters credentials, selects 'patient' role, and authenticates successfully
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@hospital.com",
            "password": "PatientPass123!",
            "role": "patient",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 3600
    assert data["user"]["email"] == "patient@hospital.com"
    assert data["user"]["role"] == "patient"


def test_role_mismatch_patient_as_doctor(client):
    # AC: Attempting to log in with Patient credentials under the Doctor role displays role mismatch error
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@hospital.com",
            "password": "PatientPass123!",
            "role": "doctor",
        },
    )
    assert response.status_code == 400
    assert (
        "Account exists under a different role. Please select Patient."
        in response.json()["detail"]
    )


def test_role_mismatch_doctor_as_patient(client):
    # AC: Attempting to log in with Doctor credentials under the Patient role displays role mismatch error
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "DoctorPass123!",
            "role": "patient",
        },
    )
    assert response.status_code == 400
    assert (
        "Account exists under a different role. Please select Doctor."
        in response.json()["detail"]
    )


# --- AC2: Secure Credential Handling & Password Validation ---


def test_login_short_password_rejected(client):
    # AC: Passwords shorter than 8 characters are rejected
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "short",
            "role": "doctor",
        },
    )
    assert response.status_code == 422


def test_login_blank_identifier_rejected(client):
    # AC: Blank inputs are rejected
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "   ",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    assert response.status_code == 422


def test_login_invalid_email_format_rejected(client):
    # AC: Invalid email syntax is rejected
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "invalid..email@domain",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    assert response.status_code == 422


def test_login_invalid_password_returns_401(client):
    # AC: Valid format but incorrect password returns 401 Unauthorized
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "WrongPassword123!",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "Invalid credentials" in response.json()["detail"]


def test_login_nonexistent_user_returns_401(client):
    # AC: Nonexistent user returns 401 Unauthorized
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "nobody@hospital.com",
            "password": "SomePassword123!",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "Invalid credentials" in response.json()["detail"]


# --- AC3: Session Management & Token Generation ---


def test_jwt_session_token_and_me_endpoint(client):
    # AC: Successful authentication generates JWT access token; /me returns user profile
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    token = login_resp.json()["access_token"]

    me_resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_resp.status_code == 200
    user_data = me_resp.json()
    assert user_data["email"] == "doctor@hospital.com"
    assert user_data["role"] == "doctor"


def test_doctor_access_doctor_dashboard_allowed(client):
    # AC: Doctor token allows access to /api/v1/doctor/* endpoints
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    token = login_resp.json()["access_token"]

    resp = client.get(
        "/api/v1/doctor/dashboard", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["portal_type"] == "doctor_dashboard"


def test_patient_blocked_from_doctor_dashboard(client):
    # AC: Patient token accessing /api/v1/doctor/* endpoints is blocked with 403 Forbidden
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@hospital.com",
            "password": "PatientPass123!",
            "role": "patient",
        },
    )
    token = login_resp.json()["access_token"]

    resp = client.get(
        "/api/v1/doctor/dashboard", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


def test_patient_access_patient_portal_allowed(client):
    # AC: Patient token allows access to /api/v1/patient/* endpoints
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@hospital.com",
            "password": "PatientPass123!",
            "role": "patient",
        },
    )
    token = login_resp.json()["access_token"]

    resp = client.get(
        "/api/v1/patient/portal", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["portal_type"] == "patient_portal"


def test_doctor_blocked_from_patient_portal(client):
    # AC: Doctor token accessing /api/v1/patient/* endpoints is blocked with 403 Forbidden
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    token = login_resp.json()["access_token"]

    resp = client.get(
        "/api/v1/patient/portal", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


def test_unauthenticated_request_rejected(client):
    # AC: Requests without authorization header are rejected with 401 Unauthorized
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_corrupted_token_rejected(client):
    # AC: Requests with invalid or corrupt tokens return 401 Unauthorized
    resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer invalid.fake.token"}
    )
    assert resp.status_code == 401


def test_logout_endpoint(client):
    # AC: POST /api/v1/auth/logout invalidates session and returns success message
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "DoctorPass123!",
            "role": "doctor",
        },
    )
    token = login_resp.json()["access_token"]

    logout_resp = client.post(
        "/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"}
    )
    assert logout_resp.status_code == 200
    assert "Successfully logged out" in logout_resp.json()["message"]


# --- AC4: Failed Login Attempts & Account Lockout ---


def test_account_lockout_after_5_failed_attempts(client, db_session):
    # AC: 5 consecutive failed login attempts trigger a 15-minute account lock
    target_email = "locktest@hospital.com"
    # Create a fresh user for this test
    user = User(
        email=target_email,
        name="Lock Test",
        hashed_password=get_password_hash("ValidPass123!"),
        role="doctor",
        is_active=True,
        is_verified=True,
        failed_attempts=0,
    )
    db_session.add(user)
    db_session.commit()

    # Attempts 1 to 4 fail with 401
    for i in range(4):
        resp = client.post(
            "/api/v1/auth/login",
            json={
                "identifier": target_email,
                "password": "WrongPassword1!",
                "role": "doctor",
            },
        )
        assert resp.status_code == 401

    # 5th attempt triggers account lockout with 403
    resp_5 = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": target_email,
            "password": "WrongPassword1!",
            "role": "doctor",
        },
    )
    assert resp_5.status_code == 403
    assert (
        "Account temporarily locked due to multiple failed login attempts. Try"
        " again in 15 minutes." in resp_5.json()["detail"]
    )

    # Subsequent attempt even with CORRECT password is still locked
    resp_locked = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": target_email,
            "password": "ValidPass123!",
            "role": "doctor",
        },
    )
    assert resp_locked.status_code == 403
    assert "Account temporarily locked" in resp_locked.json()["detail"]


def test_successful_login_resets_failed_attempts(client, db_session):
    # AC: Successful login resets failed_attempts counter to 0
    target_email = "resetcounter@hospital.com"
    user = User(
        email=target_email,
        name="Counter Test",
        hashed_password=get_password_hash("ValidPass123!"),
        role="patient",
        is_active=True,
        is_verified=True,
        failed_attempts=2,
    )
    db_session.add(user)
    db_session.commit()

    # Successful login
    resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": target_email,
            "password": "ValidPass123!",
            "role": "patient",
        },
    )
    assert resp.status_code == 200

    db_session.refresh(user)
    assert user.failed_attempts == 0
    assert user.locked_until is None


# --- AC5: Security & Audit Logging ---


def test_auth_audit_events_recorded(client, db_session):
    # AC: Authentication events write audit log records
    audit_email = "audituser@hospital.com"
    user = User(
        email=audit_email,
        name="Audit User",
        hashed_password=get_password_hash("AuditPass123!"),
        role="doctor",
        is_active=True,
        is_verified=True,
        failed_attempts=0,
    )
    db_session.add(user)
    db_session.commit()

    # 1. Login success
    resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": audit_email,
            "password": "AuditPass123!",
            "role": "doctor",
        },
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]

    # 2. Query events endpoint
    events_resp = client.get(
        "/api/v1/auth/events", headers={"Authorization": f"Bearer {token}"}
    )
    assert events_resp.status_code == 200
    events = events_resp.json()
    assert len(events) > 0
    event_types = [e["event_type"] for e in events]
    assert "LOGIN_SUCCESS" in event_types
