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


def test_export_csv(client):
    create(client, client_name="Анна")
    create(client, client_name="Игорь", amount="300.00")

    response = client.get("/api/v1/orders/export.csv")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]

    text = response.content.decode("utf-8-sig")
    lines = text.splitlines()
    assert len(lines) == 3, text
    assert lines[0].startswith("ID;Дата;Клиент")
    assert "Анна" in text
    assert "Игорь" in text
    assert "5000.00" in text
    assert "300.00" in text


def test_export_csv_requires_key(client):
    response = client.get("/api/v1/orders/export.csv", headers={"X-API-Key": "wrong"})
    assert response.status_code == 401
