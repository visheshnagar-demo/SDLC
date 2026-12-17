def test_register_customer_success(client):
    payload = {
        "email": "newcustomer@example.com",
        "password": "securepassword123",
        "full_name": "Jane Doe",
        "role": "customer",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "newcustomer@example.com"
    assert data["user"]["role"] == "customer"
    assert data["user"]["full_name"] == "Jane Doe"


def test_register_duplicate_email_fails(client):
    payload = {
        "email": "test@example.com",
        "password": "anotherpassword",
        "full_name": "Duplicate User",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]


def test_login_success(client):
    payload = {
        "email": "test@example.com",
        "password": "testpassword",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "test@example.com"


def test_login_invalid_password_fails(client):
    payload = {
        "email": "test@example.com",
        "password": "wrongpassword",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


def test_login_nonexistent_user_fails(client):
    payload = {
        "email": "nonexistent@example.com",
        "password": "testpassword",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401


def test_get_current_user_profile(client, customer_headers):
    response = client.get("/api/v1/auth/me", headers=customer_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["role"] == "customer"


def test_update_current_user_profile(client, customer_headers):
    response = client.patch(
        "/api/v1/auth/me",
        json={"full_name": "Updated Customer Name"},
        headers=customer_headers,
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Customer Name"


def test_unauthenticated_me_fails(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
