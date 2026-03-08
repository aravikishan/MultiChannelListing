"""API route tests for the Multi-Channel Listing Generator."""

import pytest


class TestHealthEndpoint:
    def test_health_returns_ok(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("healthy", "degraded")
        assert "channels" in data


class TestProductEndpoints:
    def test_create_product(self, client):
        payload = {
            "name": "Test Widget",
            "brand": "Acme",
            "category": "Gadgets",
            "price": 19.99,
            "raw_description": "A fine widget.",
            "features": "Feature A, Feature B",
            "keywords": "widget, gadget, tool",
        }
        resp = client.post("/api/products", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Test Widget"
        assert data["id"] > 0

    def test_list_products(self, client):
        client.post("/api/products", json={"name": "Widget 1"})
        client.post("/api/products", json={"name": "Widget 2"})
        resp = client.get("/api/products")
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_get_product_not_found(self, client):
        resp = client.get("/api/products/99999")
        assert resp.status_code == 404

    def test_delete_product(self, client):
        create = client.post("/api/products", json={"name": "Delete Me"})
        pid = create.json()["id"]
        resp = client.delete(f"/api/products/{pid}")
        assert resp.status_code == 204
        assert client.get(f"/api/products/{pid}").status_code == 404

    def test_search_products(self, client):
        client.post("/api/products", json={"name": "Alpha Widget"})
        client.post("/api/products", json={"name": "Beta Gadget"})
        resp = client.get("/api/products?search=Alpha")
        assert resp.status_code == 200
        items = resp.json()
        assert any("Alpha" in p["name"] for p in items)


class TestGenerateEndpoint:
    def test_generate_single_channel(self, client):
        # Seed channels first
        from tests.conftest import TestSession, override_get_db
        from models.database import get_db
        from models.schemas import ChannelModel
        from services.channel_rules import ALL_CHANNEL_RULES
        from app import app

        app.dependency_overrides[get_db] = override_get_db
        db = TestSession()
        for slug, rule in ALL_CHANNEL_RULES.items():
            if not db.query(ChannelModel).filter(ChannelModel.slug == slug).first():
                db.add(ChannelModel(
                    slug=rule.slug, name=rule.name,
                    description="", icon="",
                    title_max_chars=rule.title_max_chars,
                    description_max_chars=rule.description_max_chars,
                    supports_html=1 if rule.supports_html else 0,
                    is_active=1,
                ))
        db.commit()
        db.close()

        # Create product
        create = client.post("/api/products", json={
            "name": "Test Product",
            "brand": "TestBrand",
            "category": "Test Category",
            "features": "Fast, Durable, Lightweight",
            "keywords": "test, product, sample",
            "price": 29.99,
        })
        pid = create.json()["id"]

        resp = client.post(
            f"/api/generate/{pid}",
            json={"channels": ["amazon"]},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["product_id"] == pid
        assert "amazon" in data["channels_generated"]
        assert len(data["listings"]) == 1

    def test_generate_product_not_found(self, client):
        resp = client.post("/api/generate/99999", json={"channels": ["amazon"]})
        assert resp.status_code == 404

    def test_generate_invalid_channel(self, client):
        create = client.post("/api/products", json={"name": "X"})
        pid = create.json()["id"]
        resp = client.post(
            f"/api/generate/{pid}",
            json={"channels": ["invalid_channel"]},
        )
        assert resp.status_code == 400


class TestListingEndpoints:
    def test_list_listings_empty(self, client):
        resp = client.get("/api/listings")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_listing_not_found(self, client):
        resp = client.get("/api/listings/99999")
        assert resp.status_code == 404
