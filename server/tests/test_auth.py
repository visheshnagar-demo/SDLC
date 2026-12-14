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
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == "doctor"
    assert data["user"]["email"] == "doctor@hospital.com"


def test_patient_login_success(client):
    # AC: Role-Based Authentication: Patient logging in with valid credentials
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@hospital.com",
            "password": "patientpassword",
            "role": "patient",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["role"] == "patient"
    assert data["user"]["medical_record_number"] == "MRN-10002"


def test_login_by_medical_record_number(client):
    # AC: Role-Based Authentication: Patient logging in via MRN
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "MRN-10002",
            "password": "patientpassword",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "patient@hospital.com"


def test_login_invalid_password(client):
    # AC: Role-Based Authentication: Invalid credentials returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "doctor@hospital.com",
            "password": "wrongpassword",
        },
    )
    assert response.status_code == 401
    assert "detail" in response.json()


def test_login_user_not_found(client):
    # AC: Role-Based Authentication: Unknown user returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "unknown@hospital.com",
            "password": "somepassword",
        },
    )
    assert response.status_code == 401


def test_login_role_mismatch(client):
    # AC: Role-Based Authentication: Patient credential used under Doctor role toggle returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "patient@hospital.com",
            "password": "patientpassword",
            "role": "doctor",
        },
    )
    assert response.status_code == 401
    assert "different role" in response.json()["detail"].lower()


def test_token_auth_me_and_logout(client):
    # AC: Token-Based Session Management: JWT used in Authorization header
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "doctor@hospital.com", "password": "doctorpassword"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Verify /me with token
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "doctor@hospital.com"

    # Logout
    logout_res = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_res.status_code == 200
    assert "logged out" in logout_res.json()["message"].lower()


def test_invalid_and_missing_token(client):
    # AC: Token-Based Session Management: Expired/tampered or missing token rejected
    no_token_res = client.get("/api/v1/auth/me")
    assert no_token_res.status_code == 401

    invalid_token_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.token.payload"},
    )
    assert invalid_token_res.status_code == 401


def test_user_registration(client):
    # AC: Password Security and Hashing: User registration with bcrypt hashing
    new_user = {
        "email": "dr.smith@hospital.com",
        "name": "Dr. Smith",
        "password": "SecurePassword123!",
        "role": "doctor",
        "medical_record_number": "DOC-99999",
    }
    response = client.post("/api/v1/auth/register", json=new_user)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "dr.smith@hospital.com"
    assert "hashed_password" not in data  # password hash is never exposed

    # Test login with newly registered user
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "dr.smith@hospital.com", "password": "SecurePassword123!"},
    )
    assert login_res.status_code == 200


def test_registration_duplicate_email(client):
    # AC: Password Security: Duplicate email registration rejected
    duplicate_user = {
        "email": "doctor@hospital.com",
        "name": "Duplicate Doctor",
        "password": "password123",
        "role": "doctor",
    }
    response = client.post("/api/v1/auth/register", json=duplicate_user)
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()


def test_health_endpoints(client):
    # AC: Full-Stack Implementation: Service health check
    res1 = client.get("/health")
    assert res1.status_code == 200
    assert res1.json()["status"] == "ok"

    res2 = client.get("/api/v1/health")
    assert res2.status_code == 200
    assert res2.json()["status"] == "healthy"
