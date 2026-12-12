from fastapi.testclient import TestClient
from app.database import Base, engine, SessionLocal
from app.main import app
from app import models

client = TestClient(app)
TEST_ACCOUNT = {
    "full_name": "Canteen Tester",
    "email": "tester@example.com",
    "username": "canteen_tester",
    "password": "Secure-test-pass-42",
    "confirm_password": "Secure-test-pass-42",
}


def setup_function():
    client.cookies.clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    assert client.post("/api/v1/auth/register", json=TEST_ACCOUNT).status_code == 201
    assert client.post("/api/v1/auth/login", json={
        "identifier": TEST_ACCOUNT["username"],
        "password": TEST_ACCOUNT["password"],
    }).status_code == 200


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_menu_crud_validation():
    created = client.post("/api/v1/menu-items", json={"name":"Rice","category":"Main","active":True,"default_unit":"portion","cost_per_portion":2})
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert client.get(f"/api/v1/menu-items/{item_id}").status_code == 200
    assert client.post("/api/v1/menu-items", json={"name":"Rice"}).status_code == 409
    assert client.post("/api/v1/menu-items", json={"name":"","category":"Main"}).status_code == 422


def test_menu_update_duplicate_and_delete_protection():
    first = client.post("/api/v1/menu-items", json={"name":"Rice"}).json()
    second = client.post("/api/v1/menu-items", json={"name":"Soup"}).json()
    assert client.patch(
        f"/api/v1/menu-items/{second['id']}",
        json={"name":"Rice"},
    ).status_code == 409
    sale = client.post("/api/v1/sales", json={
        "menu_item_id": first["id"],
        "quantity_sold": 12,
        "record_date": "2026-12-11",
    })
    assert sale.status_code == 201
    assert client.delete(f"/api/v1/menu-items/{first['id']}").status_code == 409


def test_forecast_training_and_prediction_shape():
    item = client.post("/api/v1/menu-items", json={"name":"Rice"}).json()
    for day in range(1, 5):
        response = client.post("/api/v1/sales", json={
            "menu_item_id": item["id"],
            "quantity_sold": 10 + day,
            "record_date": f"2026-12-{day:02d}",
        })
        assert response.status_code == 201
    trained = client.post("/api/v1/forecasts/train")
    assert trained.status_code == 200
    forecast = client.get(f"/api/v1/forecasts/{item['id']}").json()
    assert forecast["forecasted"] is True
    assert len(forecast["predictions"]) == 7


def test_registration_hashes_password_and_prevents_duplicates():
    client.cookies.clear()
    account = {
        "full_name": "Another Manager",
        "email": "manager@example.com",
        "username": "manager_2",
        "password": "Another-secure-pass-43",
        "confirm_password": "Another-secure-pass-43",
    }
    created = client.post("/api/v1/auth/register", json=account)
    assert created.status_code == 201
    assert "password" not in created.json()
    assert "password_hash" not in created.json()

    duplicate_email = {**account, "username": "manager_3"}
    assert client.post(
        "/api/v1/auth/register", json=duplicate_email
    ).status_code == 409
    duplicate_username = {**account, "email": "another@example.com"}
    assert client.post(
        "/api/v1/auth/register", json=duplicate_username
    ).status_code == 409

    db = SessionLocal()
    try:
        user = db.query(models.User).filter_by(username="manager_2").one()
        assert user.password_hash.startswith("pbkdf2_sha256$")
        assert user.password_hash != account["password"]
    finally:
        db.close()


def test_registration_rejects_mismatched_passwords():
    client.cookies.clear()
    account = {**TEST_ACCOUNT, "email": "mismatch@example.com", "username": "mismatch"}
    account["confirm_password"] = "Not-the-same-password"
    response = client.post("/api/v1/auth/register", json=account)
    assert response.status_code == 422


def test_login_protection_and_logout():
    client.cookies.clear()
    assert client.get("/", follow_redirects=False).status_code == 303
    assert client.get("/api/v1/menu-items").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401

    invalid = client.post("/api/v1/auth/login", json={
        "identifier": TEST_ACCOUNT["email"],
        "password": "wrong-password",
    })
    assert invalid.status_code == 401
    assert "canteen_session" not in client.cookies

    valid = client.post("/api/v1/auth/login", json={
        "identifier": TEST_ACCOUNT["email"],
        "password": TEST_ACCOUNT["password"],
        "remember_me": True,
    })
    assert valid.status_code == 200
    assert client.cookies["canteen_session"]
    assert client.get("/api/v1/auth/me").json()["username"] == TEST_ACCOUNT["username"]
    assert client.get("/", follow_redirects=False).status_code == 200
    assert client.get("/api/v1/dashboard/summary").status_code == 200

    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/menu-items").status_code == 401
    assert client.get("/", follow_redirects=False).status_code == 303
