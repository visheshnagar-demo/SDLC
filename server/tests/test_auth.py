def test_doctor_login_success(client):
    # AC: Role Selection and Authentication - Doctor logs in and receives JWT token
    payload = {
        "email": "doctor@hospital.com",
        "password": "doctorpassword",
        "role": "doctor",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "doctor"
    assert data["user"]["email"] == "doctor@hospital.com"
    assert data["user"]["role"] == "doctor"


def test_patient_login_success(client):
    # AC: Role Selection and Authentication - Patient logs in and receives JWT token
    payload = {
        "email": "patient@hospital.com",
        "password": "patientpassword",
        "role": "patient",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "patient"
    assert data["user"]["email"] == "patient@hospital.com"


def test_login_with_identifier_field(client):
    # AC: Role Selection and Authentication - username / identifier field compatibility
    payload = {
        "identifier": "test@example.com",
        "password": "testpassword",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "test@example.com"


def test_login_role_mismatch_fails(client):
    # AC: Error Handling and Validation - selecting wrong role rejects authentication
    payload = {
        "email": "patient@hospital.com",
        "password": "patientpassword",
        "role": "doctor",  # User is patient, not doctor
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "role mismatch" in response.json()["detail"].lower()


def test_login_invalid_password(client):
    # AC: Error Handling and Validation - incorrect password returns 401
    payload = {
        "email": "doctor@hospital.com",
        "password": "wrongpassword123",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "invalid email or password" in response.json()["detail"].lower()


def test_login_nonexistent_user(client):
    # AC: Error Handling and Validation - unknown email returns 401
    payload = {
        "email": "nonexistent@hospital.com",
        "password": "somepassword123",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "invalid email or password" in response.json()["detail"].lower()


def test_login_missing_credentials(client):
    # AC: Error Handling and Validation - missing fields return 400 or 422
    response = client.post("/api/v1/auth/login", json={"email": "doc@hospital.com"})
    assert response.status_code == 422


def test_role_based_access_doctor_dashboard(client):
    # AC: Role-Based Redirection & Access Control - Doctor can access doctor dashboard
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "doctor@hospital.com", "password": "doctorpassword"},
    )
    doctor_token = login_res.json()["access_token"]

    response = client.get(
        "/api/v1/doctor/dashboard",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "doctor"


def test_role_based_access_patient_blocked_from_doctor_dashboard(client):
    # AC: Role-Based Redirection - Patient attempting doctor dashboard receives 403 Forbidden
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@hospital.com", "password": "patientpassword"},
    )
    patient_token = login_res.json()["access_token"]

    response = client.get(
        "/api/v1/doctor/dashboard",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert response.status_code == 403
    assert "access forbidden" in response.json()["detail"].lower()


def test_role_based_access_patient_dashboard(client):
    # AC: Role-Based Redirection & Access Control - Patient can access patient dashboard
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@hospital.com", "password": "patientpassword"},
    )
    patient_token = login_res.json()["access_token"]

    response = client.get(
        "/api/v1/patient/dashboard",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "patient"


def test_role_based_access_doctor_blocked_from_patient_dashboard(client):
    # AC: Role-Based Redirection - Doctor attempting patient dashboard receives 403 Forbidden
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "doctor@hospital.com", "password": "doctorpassword"},
    )
    doctor_token = login_res.json()["access_token"]

    response = client.get(
        "/api/v1/patient/dashboard",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert response.status_code == 403


def test_unauthenticated_dashboard_access_fails(client):
    # AC: Security - Unauthenticated access to protected routes returns 401
    response = client.get("/api/v1/doctor/dashboard")
    assert response.status_code == 401


def test_get_current_user_me(client):
    # AC: Authentication - Authenticated user can fetch their profile
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "doctor@hospital.com", "password": "doctorpassword"},
    )
    token = login_res.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "doctor@hospital.com"
    assert data["role"] == "doctor"


def test_user_registration_and_login(client):
    # AC: Role Selection and Authentication - Register new user then log in
    reg_payload = {
        "email": "newpatient@hospital.com",
        "password": "SecureP@ssword123",
        "role": "patient",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    assert reg_res.json()["email"] == "newpatient@hospital.com"

    # Login with new account
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "newpatient@hospital.com",
            "password": "SecureP@ssword123",
            "role": "patient",
        },
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["email"] == "newpatient@hospital.com"
