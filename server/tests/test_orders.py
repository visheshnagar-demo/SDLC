def get_auth_token(client, email="test@example.com", password="testpassword"):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]


def test_customer_place_order_success(client):
    # AC: Customers can place orders with items and quantities, generating pending order
    user_token = get_auth_token(client, "test@example.com", "testpassword")

    # Get available items
    items_res = client.get("/api/v1/menu/items?available_only=true")
    items = items_res.json()
    assert len(items) >= 2
    item1 = items[0]
    item2 = items[1]

    payload = {
        "items": [
            {"menu_item_id": item1["id"], "quantity": 2},
            {"menu_item_id": item2["id"], "quantity": 1},
        ],
        "table_number": "Table 4",
        "special_instructions": "Extra napkins please",
    }

    response = client.post(
        "/api/v1/orders",
        json=payload,
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "pending"
    assert order["table_number"] == "Table 4"
    assert len(order["items"]) == 2

    expected_total = round(item1["price"] * 2 + item2["price"] * 1, 2)
    assert abs(order["total_amount"] - expected_total) < 0.01


def test_order_unavailable_item_rejected(client):
    # AC: Unavailable menu items cannot be ordered (returns 400 Bad Request)
    staff_token = get_auth_token(client, "staff@example.com", "staffpassword")
    user_token = get_auth_token(client, "test@example.com", "testpassword")

    # Make first item unavailable
    items_res = client.get("/api/v1/menu/items")
    item = items_res.json()[0]
    item_id = item["id"]

    client.patch(
        f"/api/v1/menu/items/{item_id}/availability",
        json={"is_available": False},
        headers={"Authorization": f"Bearer {staff_token}"},
    )

    # Attempt to order unavailable item
    order_res = client.post(
        "/api/v1/orders",
        json={"items": [{"menu_item_id": item_id, "quantity": 1}]},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert order_res.status_code == 400
    assert "currently unavailable" in order_res.json()["detail"]

    # Restore item availability
    client.patch(
        f"/api/v1/menu/items/{item_id}/availability",
        json={"is_available": True},
        headers={"Authorization": f"Bearer {staff_token}"},
    )


def test_order_status_workflow(client):
    # AC: Order status transitions follow workflow: pending -> preparing -> ready -> delivered
    user_token = get_auth_token(client, "test@example.com", "testpassword")
    staff_token = get_auth_token(client, "staff@example.com", "staffpassword")

    items_res = client.get("/api/v1/menu/items?available_only=true")
    item_id = items_res.json()[0]["id"]

    # 1. Place order
    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"menu_item_id": item_id, "quantity": 1}]},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert create_res.status_code == 201
    order_id = create_res.json()["id"]

    # 2. Staff updates to preparing
    step1 = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "preparing"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert step1.status_code == 200
    assert step1.json()["status"] == "preparing"

    # 3. Staff updates to ready
    step2 = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "ready"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert step2.status_code == 200
    assert step2.json()["status"] == "ready"

    # 4. Staff updates to delivered
    step3 = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "delivered"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert step3.status_code == 200
    assert step3.json()["status"] == "delivered"


def test_customer_can_cancel_pending_order(client):
    # AC: Customer can cancel their own order when status is pending
    user_token = get_auth_token(client, "test@example.com", "testpassword")

    items_res = client.get("/api/v1/menu/items?available_only=true")
    item_id = items_res.json()[0]["id"]

    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"menu_item_id": item_id, "quantity": 1}]},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    order_id = create_res.json()["id"]

    cancel_res = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "cancelled"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"


def test_customer_cannot_view_other_customer_order(client):
    # AC: Customers receive 403 Forbidden when attempting to view another customer's order
    user1_res = client.post(
        "/api/v1/auth/register",
        json={"email": "cust1@example.com", "password": "password123"},
    )
    token1 = user1_res.json()["access_token"]

    user2_res = client.post(
        "/api/v1/auth/register",
        json={"email": "cust2@example.com", "password": "password123"},
    )
    token2 = user2_res.json()["access_token"]

    items_res = client.get("/api/v1/menu/items?available_only=true")
    item_id = items_res.json()[0]["id"]

    # Cust1 places order
    order_res = client.post(
        "/api/v1/orders",
        json={"items": [{"menu_item_id": item_id, "quantity": 1}]},
        headers={"Authorization": f"Bearer {token1}"},
    )
    order_id = order_res.json()["id"]

    # Cust2 tries to view Cust1's order
    view_res = client.get(
        f"/api/v1/orders/{order_id}",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert view_res.status_code == 403
