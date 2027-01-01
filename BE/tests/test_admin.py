from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "test-password")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-with-more-than-32-characters")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db() -> Generator[Session, None, None]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def admin_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@example.test", "password": "test-password"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_admin_auth_and_catalog_inventory_workflow(client: TestClient) -> None:
    assert client.get("/api/v1/admin/categories").status_code == 401
    headers = admin_headers(client)

    category_response = client.post(
        "/api/v1/admin/categories",
        headers=headers,
        json={"name": "Xe đạp địa hình"},
    )
    assert category_response.status_code == 201
    category = category_response.json()
    assert category["slug"] == "xe-dap-dia-hinh"

    product_response = client.post(
        "/api/v1/admin/products",
        headers=headers,
        json={"category_id": category["id"], "name": "Trail 1"},
    )
    assert product_response.status_code == 201
    product = product_response.json()

    variant_response = client.post(
        f"/api/v1/admin/products/{product['id']}/variants",
        headers=headers,
        json={
            "color": "Black",
            "size": "M",
            "sku": "TRAIL1-BLK-M",
            "price": "12500000",
            "stock": 3,
        },
    )
    assert variant_response.status_code == 201
    variant = variant_response.json()
    assert variant["stock"] == 3

    low_stock = client.get("/api/v1/admin/inventory/low-stock", headers=headers)
    assert low_stock.status_code == 200
    assert low_stock.json()[0]["id"] == product["id"]

    movement = client.post(
        "/api/v1/admin/inventory/adjustments",
        headers=headers,
        json={"variant_id": variant["id"], "quantity_change": 4, "reason": "Nhập hàng"},
    )
    assert movement.status_code == 201
    assert movement.json()["stock_after"] == 7
    assert movement.json()["admin_email"] == "admin@example.test"

    rejected = client.post(
        "/api/v1/admin/inventory/adjustments",
        headers=headers,
        json={"variant_id": variant["id"], "quantity_change": -8, "reason": "Điều chỉnh"},
    )
    assert rejected.status_code == 409


def test_voucher_validation_and_category_delete_guard(client: TestClient) -> None:
    headers = admin_headers(client)
    category = client.post(
        "/api/v1/admin/categories",
        headers=headers,
        json={"name": "Phụ tùng"},
    ).json()
    product = client.post(
        "/api/v1/admin/products",
        headers=headers,
        json={"category_id": category["id"], "name": "Đèn xe"},
    )
    assert product.status_code == 201
    assert client.delete(
        f"/api/v1/admin/categories/{category['id']}",
        headers=headers,
    ).status_code == 409

    invalid_voucher = client.post(
        "/api/v1/admin/vouchers",
        headers=headers,
        json={
            "code": "OVER100",
            "discount_type": "percent",
            "discount_value": "101",
            "starts_at": "2027-01-01T00:00:00",
            "ends_at": "2027-02-01T00:00:00",
        },
    )
    assert invalid_voucher.status_code == 422

    voucher = client.post(
        "/api/v1/admin/vouchers",
        headers=headers,
        json={
            "code": "newyear",
            "discount_type": "percent",
            "discount_value": "10",
            "min_order_total": "500000",
            "starts_at": "2027-01-01T00:00:00",
            "ends_at": "2027-02-01T00:00:00",
            "usage_limit": 50,
        },
    )
    assert voucher.status_code == 201
    assert voucher.json()["code"] == "NEWYEAR"
