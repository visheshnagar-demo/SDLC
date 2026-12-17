def test_place_order_from_items_list(client, customer_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]

    payload = {
        "items": [
            {
                "item_id": item["id"],
                "quantity": 2,
                "special_instructions": "Make it crispy",
            }
        ],
        "delivery_address": "123 Main Street, Apt 4B",
        "customer_phone": "+1-555-0199",
        "notes": "Leave at front door",
        "payment_method": "card",
    }
    response = client.post("/api/v1/orders", json=payload, headers=customer_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "Pending"
    assert data["delivery_address"] == "123 Main Street, Apt 4B"
    assert len(data["items"]) == 1
    assert data["items"][0]["quantity"] == 2
    assert abs(data["total_amount"] - round(item["price"] * 2, 2)) < 0.01
    assert len(data["status_history"]) >= 1
    assert data["status_history"][0]["to_status"] == "Pending"


def test_place_order_from_cart(client, customer_headers):
    # Clear cart first
    client.delete("/api/v1/cart", headers=customer_headers)

    items_res = client.get("/api/v1/menu/items?is_available=true")
    item1 = items_res.json()[0]
    item2 = items_res.json()[1]

    client.post(
        "/api/v1/cart/items",
        json={"item_id": item1["id"], "quantity": 1},
        headers=customer_headers,
    )
    client.post(
        "/api/v1/cart/items",
        json={"item_id": item2["id"], "quantity": 1},
        headers=customer_headers,
    )

    order_payload = {
        "use_cart": True,
        "delivery_address": "456 Elm Ave",
    }
    response = client.post(
        "/api/v1/orders", json=order_payload, headers=customer_headers
    )
    assert response.status_code == 201
    order_data = response.json()
    assert order_data["status"] == "Pending"
    assert len(order_data["items"]) == 2

    # Cart should now be empty
    cart_res = client.get("/api/v1/cart", headers=customer_headers)
    assert cart_res.json()["total_items"] == 0


def test_get_order_details(client, customer_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]

    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"item_id": item["id"], "quantity": 1}]},
        headers=customer_headers,
    )
    order_id = create_res.json()["id"]

    get_res = client.get(f"/api/v1/orders/{order_id}", headers=customer_headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == order_id


def test_list_orders_for_customer(client, customer_headers):
    response = client.get("/api/v1/orders", headers=customer_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_staff_update_order_status_transitions(client, customer_headers, staff_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]

    # Customer places order
    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"item_id": item["id"], "quantity": 1}]},
        headers=customer_headers,
    )
    order_id = create_res.json()["id"]

    # Staff transitions to Preparing
    prep_res = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Preparing", "notes": "Kitchen started cooking"},
        headers=staff_headers,
    )
    assert prep_res.status_code == 200
    assert prep_res.json()["status"] == "Preparing"

    # Staff transitions to Ready
    ready_res = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Ready", "notes": "Order ready for delivery/pickup"},
        headers=staff_headers,
    )
    assert ready_res.status_code == 200
    assert ready_res.json()["status"] == "Ready"

    # Staff transitions to Completed
    complete_res = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Completed", "notes": "Customer received order"},
        headers=staff_headers,
    )
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "Completed"


def test_customer_cancel_pending_order_success(client, customer_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]

    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"item_id": item["id"], "quantity": 1}]},
        headers=customer_headers,
    )
    order_id = create_res.json()["id"]

    cancel_res = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Cancelled", "notes": "Placed by mistake"},
        headers=customer_headers,
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "Cancelled"


def test_customer_cancel_preparing_order_fails(client, customer_headers, staff_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]

    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"item_id": item["id"], "quantity": 1}]},
        headers=customer_headers,
    )
    order_id = create_res.json()["id"]

    # Staff sets to Preparing
    client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Preparing"},
        headers=staff_headers,
    )

    # Customer tries to cancel after preparing starts -> fails
    cancel_res = client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Cancelled"},
        headers=customer_headers,
    )
    assert cancel_res.status_code == 400


def test_order_tracking_endpoint(client, customer_headers, staff_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]

    create_res = client.post(
        "/api/v1/orders",
        json={"items": [{"item_id": item["id"], "quantity": 1}]},
        headers=customer_headers,
    )
    order_id = create_res.json()["id"]

    # Advance status
    client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Preparing", "notes": "In the oven"},
        headers=staff_headers,
    )

    tracking_res = client.get(
        f"/api/v1/orders/{order_id}/tracking", headers=customer_headers
    )
    assert tracking_res.status_code == 200
    track_data = tracking_res.json()
    assert track_data["order_id"] == order_id
    assert track_data["status"] == "Preparing"
    assert len(track_data["status_history"]) == 2
