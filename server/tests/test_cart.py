def test_get_cart_authenticated(client, customer_headers):
    # Clear cart first
    client.delete("/api/v1/cart", headers=customer_headers)
    response = client.get("/api/v1/cart", headers=customer_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total_items"] == 0
    assert data["total_amount"] == 0.0


def test_add_item_to_cart_and_get_totals(client, customer_headers):
    # Clear cart
    client.delete("/api/v1/cart", headers=customer_headers)

    # Get available item
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item = items_res.json()[0]
    item_id = item["id"]
    unit_price = item["price"]

    add_payload = {
        "item_id": item_id,
        "quantity": 2,
        "special_instructions": "Extra sauce on the side",
    }
    response = client.post(
        "/api/v1/cart/items", json=add_payload, headers=customer_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["total_items"] == 2
    expected_total = round(unit_price * 2, 2)
    assert abs(data["total_amount"] - expected_total) < 0.01
    assert data["items"][0]["special_instructions"] == "Extra sauce on the side"


def test_update_cart_item_quantity(client, customer_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item_id = items_res.json()[0]["id"]

    update_payload = {"quantity": 4, "special_instructions": "No ice"}
    response = client.put(
        f"/api/v1/cart/items/{item_id}",
        json=update_payload,
        headers=customer_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_items"] == 4


def test_remove_item_from_cart(client, customer_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item_id = items_res.json()[0]["id"]

    response = client.delete(f"/api/v1/cart/items/{item_id}", headers=customer_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_items"] == 0


def test_clear_cart(client, customer_headers):
    items_res = client.get("/api/v1/menu/items?is_available=true")
    item_id = items_res.json()[0]["id"]

    client.post(
        "/api/v1/cart/items",
        json={"item_id": item_id, "quantity": 1},
        headers=customer_headers,
    )
    del_res = client.delete("/api/v1/cart", headers=customer_headers)
    assert del_res.status_code == 204

    get_res = client.get("/api/v1/cart", headers=customer_headers)
    assert get_res.json()["total_items"] == 0
