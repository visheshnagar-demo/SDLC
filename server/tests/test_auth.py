def test_user_login_success(client):
    # AC: Users authenticate via /api/v1/auth/login with JWT and Role-Based Access Control
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "testpassword"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] in ["customer", "user"]
    assert data["user"]["email"] == "test@example.com"


def test_admin_login_success(client):
    # AC: Admin user authentication returns admin role
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "adminpassword"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "admin"
    assert data["user"]["role"] == "admin"


def test_staff_login_success(client):
    # AC: Staff user authentication returns staff role
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "staff@example.com", "password": "staffpassword"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "staff"


def test_login_invalid_password(client):
    # AC: Authentication failure on incorrect credentials returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


def test_login_nonexistent_user(client):
    # AC: Authentication failure on non-existent user returns 401
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@example.com", "password": "password123"},
    )
    assert response.status_code == 401


def test_user_registration_success(client):
    # AC: New users can register and receive JWT token
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newcustomer@example.com",
            "password": "securepassword123",
            "role": "customer",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "newcustomer@example.com"
    assert data["role"] == "customer"


def test_user_registration_duplicate_email(client):
    # AC: Duplicate registration returns 409 conflict
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "securepassword123",
        },
    )
    assert response.status_code == 409


def test_get_me_authenticated(client):
    # AC: Authenticated user can retrieve their profile details via /api/v1/auth/me
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "testpassword"},
    )
    token = login_res.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_get_me_unauthorized(client):
    # AC: Unauthenticated request to /api/v1/auth/me returns 401
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_logout(client):
    # AC: Authenticated user can log out
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "testpassword"},
    )
    token = login_res.json()["access_token"]

    response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
