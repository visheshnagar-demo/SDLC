def test_get_categories_public(client):
    response = client.get("/api/v1/menu/categories")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    category_names = [c["name"] for c in data]
    assert "Main Courses" in category_names


def test_create_category_admin_success(client, admin_headers):
    payload = {
        "name": "Chef Specials",
        "description": "Exclusive seasonal dishes prepared by our head chef",
        "display_order": 10,
    }
    response = client.post(
        "/api/v1/menu/categories", json=payload, headers=admin_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Chef Specials"
    assert data["is_active"] is True


def test_create_category_customer_forbidden(client, customer_headers):
    payload = {
        "name": "Customer Created Category",
        "description": "Should fail",
    }
    response = client.post(
        "/api/v1/menu/categories", json=payload, headers=customer_headers
    )
    assert response.status_code == 403


def test_update_category_admin(client, admin_headers):
    # Create category first
    create_res = client.post(
        "/api/v1/menu/categories",
        json={"name": "Temp Category", "description": "To be updated"},
        headers=admin_headers,
    )
    assert create_res.status_code == 201
    cat_id = create_res.json()["id"]

    update_res = client.put(
        f"/api/v1/menu/categories/{cat_id}",
        json={"name": "Updated Temp Category", "description": "Updated description"},
        headers=admin_headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["name"] == "Updated Temp Category"


def test_delete_category_admin(client, admin_headers):
    create_res = client.post(
        "/api/v1/menu/categories",
        json={"name": "To Delete Category", "description": "Will be deleted"},
        headers=admin_headers,
    )
    cat_id = create_res.json()["id"]

    del_res = client.delete(f"/api/v1/menu/categories/{cat_id}", headers=admin_headers)
    assert del_res.status_code == 204


def test_list_menu_items(client):
    response = client.get("/api/v1/menu/items")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    item_names = [item["name"] for item in data]
    assert "Margherita Gourmet Pizza" in item_names


def test_create_menu_item_staff_success(client, staff_headers):
    # Fetch a category id
    cats_res = client.get("/api/v1/menu/categories")
    cat_id = cats_res.json()[0]["id"]

    payload = {
        "category_id": cat_id,
        "name": "Truffle Mushroom Risotto",
        "description": "Arborio rice with wild forest mushrooms and black truffle oil",
        "price": 18.50,
        "is_available": True,
        "preparation_time_minutes": 22,
    }
    response = client.post("/api/v1/menu/items", json=payload, headers=staff_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Truffle Mushroom Risotto"
    assert data["price"] == 18.50


def test_create_menu_item_customer_forbidden(client, customer_headers):
    cats_res = client.get("/api/v1/menu/categories")
    cat_id = cats_res.json()[0]["id"]

    payload = {
        "category_id": cat_id,
        "name": "Hacked Item",
        "price": 1.00,
    }
    response = client.post("/api/v1/menu/items", json=payload, headers=customer_headers)
    assert response.status_code == 403


def test_update_menu_item_price_and_availability(client, admin_headers):
    items_res = client.get("/api/v1/menu/items")
    item_id = items_res.json()[0]["id"]

    update_payload = {
        "price": 19.99,
        "is_available": False,
    }
    response = client.put(
        f"/api/v1/menu/items/{item_id}", json=update_payload, headers=admin_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["price"] == 19.99
    assert data["is_available"] is False


def test_get_nonexistent_menu_item_404(client):
    response = client.get("/api/v1/menu/items/nonexistent-id")
    assert response.status_code == 404
