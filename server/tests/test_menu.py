def get_auth_token(client, email="admin@example.com", password="adminpassword"):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]


def test_list_categories(client):
    # AC: Customers and users can view menu categories
    response = client.get("/api/v1/menu/categories")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    category_names = [c["name"] for c in data]
    assert "Pizzas" in category_names


def test_admin_create_and_delete_category(client):
    # AC: Admins and staff can create and delete menu categories
    admin_token = get_auth_token(client, "admin@example.com", "adminpassword")

    # Create category
    response = client.post(
        "/api/v1/menu/categories",
        json={"name": "Desserts", "description": "Sweet treats and pastries"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 201
    cat_data = response.json()
    assert cat_data["name"] == "Desserts"
    cat_id = cat_data["id"]

    # Delete category
    del_res = client.delete(
        f"/api/v1/menu/categories/{cat_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert del_res.status_code == 204


def test_customer_cannot_create_category(client):
    # AC: Customers receive 403 Forbidden when attempting to create categories
    user_token = get_auth_token(client, "test@example.com", "testpassword")

    response = client.post(
        "/api/v1/menu/categories",
        json={"name": "Secret Menu", "description": "Unauthorized"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 403


def test_duplicate_category_rejected(client):
    # AC: Duplicate category names return 409 Conflict
    admin_token = get_auth_token(client, "admin@example.com", "adminpassword")

    response = client.post(
        "/api/v1/menu/categories",
        json={"name": "Pizzas", "description": "Duplicate category"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 409


def test_staff_create_menu_item(client):
    # AC: Staff can add a new menu item under a category
    staff_token = get_auth_token(client, "staff@example.com", "staffpassword")

    # Get category id for Pizzas
    cat_res = client.get("/api/v1/menu/categories")
    cat_id = next(c["id"] for c in cat_res.json() if c["name"] == "Pizzas")

    response = client.post(
        "/api/v1/menu/items",
        json={
            "category_id": cat_id,
            "name": "Quattro Formaggi",
            "description": "Four cheese blend with gorgonzola and mozzarella",
            "price": 15.50,
            "is_available": True,
        },
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert response.status_code == 201
    item = response.json()
    assert item["name"] == "Quattro Formaggi"
    assert item["price"] == 15.50


def test_customer_cannot_create_menu_item(client):
    # AC: Customers receive 403 when creating menu items
    user_token = get_auth_token(client, "test@example.com", "testpassword")

    cat_res = client.get("/api/v1/menu/categories")
    cat_id = cat_res.json()[0]["id"]

    response = client.post(
        "/api/v1/menu/items",
        json={
            "category_id": cat_id,
            "name": "Free Pizza",
            "price": 0.01,
        },
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 403


def test_toggle_item_availability(client):
    # AC: Staff can toggle availability of menu items
    staff_token = get_auth_token(client, "staff@example.com", "staffpassword")

    items_res = client.get("/api/v1/menu/items")
    assert items_res.status_code == 200
    item = items_res.json()[0]
    item_id = item["id"]

    # Toggle to unavailable
    toggle_res = client.patch(
        f"/api/v1/menu/items/{item_id}/availability",
        json={"is_available": False},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert toggle_res.status_code == 200
    assert toggle_res.json()["is_available"] is False

    # Toggle back to available
    toggle_res2 = client.patch(
        f"/api/v1/menu/items/{item_id}/availability",
        json={"is_available": True},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert toggle_res2.status_code == 200
    assert toggle_res2.json()["is_available"] is True


def test_get_menu_overview(client):
    # AC: Customers can view available menu items grouped by category
    response = client.get("/api/v1/menu")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "items" in data[0]
