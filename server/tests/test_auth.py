import pyotp
from server.models import User
from server.services.auth_service import get_password_hash


def test_doctor_login_success(client):
    # AC: Role-Based Authentication: Doctor logging in with valid credentials
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "doctorpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] is not None
    assert data["refresh_token"] is not None
    assert data["token_type"] == "bearer"
    assert data["role"] == "doctor"
    assert data["user"]["email"] == "doctor@hospital.com"
    assert data["user"]["staff_id"] == "DOC-101"
    assert data["mfa_required"] is False


def test_doctor_login_with_staff_id(client):
    # AC: Role-Based Authentication: Doctor logging in using staff_id as identifier
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "DOC-101",
            "password": "doctorpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "doctor@hospital.com"
    assert data["role"] == "doctor"


def test_patient_login_success(client):
    # AC: Role-Based Authentication: Patient logging in with valid credentials
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@example.com",
            "password": "patientpassword",
            "role": "patient",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] is not None
    assert data["refresh_token"] is not None
    assert data["role"] == "patient"
    assert data["user"]["email"] == "patient@example.com"
    assert data["user"]["medical_record_number"] == "MRN-2024-001"


def test_patient_login_with_mrn(client):
    # AC: Role-Based Authentication: Patient logging in using Medical Record Number (MRN)
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "MRN-2024-001",
            "password": "patientpassword",
            "role": "patient",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "patient@example.com"


def test_role_mismatch_patient_trying_doctor_portal(client):
    # AC: Edge Cases: Invalid role selection or mismatch between credentials and selected role returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@example.com",
            "password": "patientpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "Role mismatch" in response.json()["detail"]


def test_role_mismatch_doctor_trying_patient_portal(client):
    # AC: Edge Cases: Doctor trying to log into patient portal with role="patient" returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "doctorpassword",
            "role": "patient",
        },
    )
    assert response.status_code == 401
    assert "Role mismatch" in response.json()["detail"]


def test_login_invalid_password(client):
    # AC: Edge Cases: Incorrect password returns 401 Unauthorized
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "wrongpassword123",
        },
    )
    assert response.status_code == 401
    assert "Invalid credentials" in response.json()["detail"]


def test_login_nonexistent_user(client):
    # AC: Edge Cases: Unknown user identifier returns 401 Unauthorized
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "nonexistent@hospital.com",
            "password": "anyPassword123!",
        },
    )
    assert response.status_code == 401


def test_login_deactivated_account(client, db_session):
    # AC: Deactivated account receives 403 Forbidden
    deactivated = User(
        email="inactive@hospital.com",
        hashed_password=get_password_hash("password123"),
        role="doctor",
        is_active=False,
    )
    db_session.add(deactivated)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "inactive@hospital.com",
            "password": "password123",
        },
    )
    assert response.status_code == 403
    assert "deactivated" in response.json()["detail"].lower()


def test_token_based_session_management_and_profile(client):
    # AC: Token-Based Session Management: Frontend attaches token to Authorization header
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "doctorpassword",
        },
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # Verify protected profile endpoint
    profile_resp = client.get(
        "/api/v1/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile_resp.status_code == 200
    profile_data = profile_resp.json()
    assert profile_data["email"] == "doctor@hospital.com"
    assert profile_data["role"] == "doctor"
    assert profile_data["department"] == "Cardiology"

    # Verify /me alias
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == profile_data["id"]


def test_profile_unauthorized_without_token(client):
    # AC: Edge Cases: Missing or invalid token returns 401
    response = client.get("/api/v1/auth/profile")
    assert response.status_code == 401


def test_profile_invalid_token(client):
    # AC: Edge Cases: Tampered token results in 401
    response = client.get(
        "/api/v1/auth/profile",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert response.status_code == 401


def test_profile_update(client):
    # AC: Profile update endpoint
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "doctorpassword",
        },
    )
    token = login_resp.json()["access_token"]

    update_resp = client.put(
        "/api/v1/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Dr. Sarah Mitchell, MD, FACC",
            "phone_number": "+1-555-0199",
            "department": "Cardiovascular Surgery",
        },
    )
    assert update_resp.status_code == 200
    updated_data = update_resp.json()
    assert updated_data["full_name"] == "Dr. Sarah Mitchell, MD, FACC"
    assert updated_data["phone_number"] == "+1-555-0199"
    assert updated_data["department"] == "Cardiovascular Surgery"


def test_token_refresh(client):
    # AC: Token-Based Session Management: Refresh token renewal
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@example.com",
            "password": "patientpassword",
        },
    )
    refresh_token = login_resp.json()["refresh_token"]

    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_resp.status_code == 200
    refresh_data = refresh_resp.json()
    assert refresh_data["access_token"] is not None
    assert refresh_data["refresh_token"] is not None

    # Verify new access token works
    profile_resp = client.get(
        "/api/v1/auth/profile",
        headers={"Authorization": f"Bearer {refresh_data['access_token']}"},
    )
    assert profile_resp.status_code == 200


def test_refresh_invalid_token(client):
    # AC: Refresh token validation failure
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid_refresh_token_payload"},
    )
    assert response.status_code == 401


def test_password_security_and_hashing(client, db_session):
    # AC: Password Security and Hashing: Plaintext passwords are never stored in database
    user = db_session.query(User).filter(User.email == "doctor@hospital.com").first()
    assert user is not None
    assert user.hashed_password != "doctorpassword"
    assert user.hashed_password.startswith("$2")  # Standard bcrypt salt prefix


def test_mfa_login_verification_flow(client):
    # AC: Multi-Factor Authentication: Step 1 returns mfa_required and mfa_token
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "mfa.doctor@hospital.com",
            "password": "doctorpassword",
            "role": "doctor",
        },
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["mfa_required"] is True
    assert login_data["mfa_token"] is not None
    assert login_data["access_token"] is None

    # Step 2: Verify TOTP code with mfa_token
    totp = pyotp.TOTP("JBSWY3DPEHPK3PXP")
    current_code = totp.now()

    mfa_verify_resp = client.post(
        "/api/v1/auth/mfa/verify",
        json={
            "code": current_code,
            "mfa_token": login_data["mfa_token"],
        },
    )
    assert mfa_verify_resp.status_code == 200
    verify_data = mfa_verify_resp.json()
    assert verify_data["access_token"] is not None
    assert verify_data["refresh_token"] is not None
    assert verify_data["status"] == "success"

    # Step 3: Access protected profile with issued token
    profile_resp = client.get(
        "/api/v1/auth/profile",
        headers={"Authorization": f"Bearer {verify_data['access_token']}"},
    )
    assert profile_resp.status_code == 200
    assert profile_resp.json()["email"] == "mfa.doctor@hospital.com"


def test_mfa_login_invalid_code(client):
    # AC: MFA with incorrect code fails with 401
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "mfa.doctor@hospital.com",
            "password": "doctorpassword",
        },
    )
    mfa_token = login_resp.json()["mfa_token"]

    verify_resp = client.post(
        "/api/v1/auth/mfa/verify",
        json={
            "code": "999999",
            "mfa_token": mfa_token,
        },
    )
    assert verify_resp.status_code == 401


def test_mfa_setup_and_enable_and_disable(client):
    # AC: Authenticated user can set up, verify, and disable MFA
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@example.com",
            "password": "patientpassword",
        },
    )
    token = login_resp.json()["access_token"]

    # 1. Setup MFA
    setup_resp = client.post(
        "/api/v1/auth/mfa/setup",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert setup_resp.status_code == 200
    setup_data = setup_resp.json()
    assert setup_data["secret"] is not None
    assert "otpauth://" in setup_data["provisioning_uri"]

    # 2. Verify and enable MFA
    totp = pyotp.TOTP(setup_data["secret"])
    verify_resp = client.post(
        "/api/v1/auth/mfa/verify",
        headers={"Authorization": f"Bearer {token}"},
        json={"code": totp.now()},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["user"]["mfa_enabled"] is True

    # 3. Disable MFA
    disable_resp = client.post(
        "/api/v1/auth/mfa/disable",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert disable_resp.status_code == 200
    assert disable_resp.json()["status"] == "success"


def test_user_registration(client):
    # AC: Full-Stack Implementation: Register new patient and doctor
    reg_patient_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.patient@example.com",
            "password": "securepassword123",
            "role": "patient",
            "full_name": "Alice Wonderland",
            "medical_record_number": "MRN-2024-999",
            "phone_number": "+1-555-0144",
        },
    )
    assert reg_patient_resp.status_code == 201
    patient_data = reg_patient_resp.json()
    assert patient_data["email"] == "new.patient@example.com"
    assert patient_data["role"] == "patient"
    assert patient_data["medical_record_number"] == "MRN-2024-999"

    # Register doctor
    reg_doc_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dr.watson@hospital.com",
            "password": "doctorpassword123",
            "role": "doctor",
            "full_name": "Dr. John Watson",
            "staff_id": "DOC-777",
            "department": "General Medicine",
        },
    )
    assert reg_doc_resp.status_code == 201
    doc_data = reg_doc_resp.json()
    assert doc_data["email"] == "dr.watson@hospital.com"
    assert doc_data["staff_id"] == "DOC-777"
    assert doc_data["department"] == "General Medicine"


def test_register_duplicate_email(client):
    # AC: Duplicate registration returns 409 Conflict
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "doctor@hospital.com",
            "password": "newpassword123",
            "role": "doctor",
        },
    )
    assert response.status_code == 409


def test_logout(client):
    # AC: Logout endpoint
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
