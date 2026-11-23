ORDER = {
    "client_name": "Анна",
    "contact": "@anna",
    "description": "Нужен Telegram-бот для записи клиентов",
    "amount": "5000.00",
    "source": "telegram",
}


def create(client, **overrides):
    payload = {**ORDER, **overrides}
    response = client.post("/api/v1/orders", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_auth_required(client):
    response = client.get("/api/v1/orders", headers={"X-API-Key": "wrong"})
    assert response.status_code == 401


def test_create_order(client):
    data = create(client)
    assert data["public_id"]
    assert data["status"] == "new"
    assert data["client_name"] == "Анна"
    assert data["amount"] == "5000.00"


def test_validation_rejects_negative_amount(client):
    response = client.post("/api/v1/orders", json={**ORDER, "amount": "-1"})
    assert response.status_code == 422


def test_validation_rejects_short_description(client):
    response = client.post("/api/v1/orders", json={**ORDER, "description": "ой"})
    assert response.status_code == 422


def test_list_and_filter(client):
    first = create(client, client_name="Первый")
    create(client, client_name="Второй")

    response = client.get("/api/v1/orders")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["limit"] == 20
    assert body["offset"] == 0

    client.patch(
        f"/api/v1/orders/{first['public_id']}/status",
        json={"status": "in_progress"},
    )
    filtered = client.get("/api/v1/orders", params={"status": "in_progress"})
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["public_id"] == first["public_id"]


def test_pagination(client):
    for index in range(3):
        create(client, client_name=f"Клиент {index}")
    page = client.get("/api/v1/orders", params={"limit": 2, "offset": 2})
    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 1


def test_get_order_and_404(client):
    created = create(client)
    response = client.get(f"/api/v1/orders/{created['public_id']}")
    assert response.status_code == 200
    assert response.json()["public_id"] == created["public_id"]

    missing = client.get("/api/v1/orders/does-not-exist")
    assert missing.status_code == 404


def test_status_flow(client):
    created = create(client)
    url = f"/api/v1/orders/{created['public_id']}/status"

    response = client.patch(url, json={"status": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    response = client.patch(url, json={"status": "done"})
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_invalid_transition(client):
    created = create(client)
    url = f"/api/v1/orders/{created['public_id']}/status"

    jump = client.patch(url, json={"status": "done"})
    assert jump.status_code == 409

    assert client.patch(url, json={"status": "in_progress"}).status_code == 200
    assert client.patch(url, json={"status": "done"}).status_code == 200

    back = client.patch(url, json={"status": "in_progress"})
    assert back.status_code == 409


def test_stats(client):
    first = create(client, amount="1000.00")
    create(client, amount="500.00")
    client.patch(
        f"/api/v1/orders/{first['public_id']}/status",
        json={"status": "in_progress"},
    )

    response = client.get("/api/v1/stats")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["by_status"]["new"] == 1
    assert body["by_status"]["in_progress"] == 1
    assert body["total_amount"] == "1500.00"
