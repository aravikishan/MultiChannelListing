"""Database model tests for the Multi-Channel Listing Generator."""

import pytest

from models.schemas import (
    ChannelModel,
    GenerationJobModel,
    ListingModel,
    ListingTemplateModel,
    ProductModel,
    ProductCreate,
    ProductResponse,
    ListingResponse,
    ChannelResponse,
    GenerateRequest,
    ListingPreview,
)


class TestProductModel:
    def test_create_product(self, db):
        product = ProductModel(
            name="Test Widget",
            brand="Acme",
            category="Gadgets",
            price=9.99,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        assert product.id is not None
        assert product.name == "Test Widget"
        assert product.brand == "Acme"
        assert product.price == 9.99

    def test_product_defaults(self, db):
        product = ProductModel(name="Minimal Product")
        db.add(product)
        db.commit()
        db.refresh(product)
        assert product.brand == ""
        assert product.price == 0.0
        assert product.currency == "USD"

    def test_product_relationships(self, db, seed_channels, sample_product):
        listing = ListingModel(
            product_id=sample_product.id,
            channel_id=1,
            channel_slug="amazon",
            title="Test Title",
        )
        db.add(listing)
        db.commit()
        db.refresh(sample_product)
        assert len(sample_product.listings) == 1


class TestChannelModel:
    def test_create_channel(self, db):
        channel = ChannelModel(
            slug="test_channel",
            name="Test Channel",
            description="A test channel",
            title_max_chars=100,
            description_max_chars=5000,
        )
        db.add(channel)
        db.commit()
        db.refresh(channel)
        assert channel.id is not None
        assert channel.slug == "test_channel"


class TestListingModel:
    def test_create_listing(self, db, seed_channels, sample_product):
        listing = ListingModel(
            product_id=sample_product.id,
            channel_id=1,
            channel_slug="amazon",
            title="Great Product Title for Amazon",
            description="Product description here.",
            bullet_points="QUALITY - Great build",
            title_char_count=33,
            description_char_count=26,
            quality_score=85.0,
        )
        db.add(listing)
        db.commit()
        db.refresh(listing)
        assert listing.id is not None
        assert listing.quality_score == 85.0


class TestPydanticSchemas:
    def test_product_create_schema(self):
        pc = ProductCreate(
            name="Schema Widget",
            brand="Test",
            price=5.0,
        )
        assert pc.name == "Schema Widget"
        assert pc.currency == "USD"

    def test_generate_request_defaults(self):
        req = GenerateRequest()
        assert "amazon" in req.channels
        assert "ebay" in req.channels
        assert len(req.channels) == 5

    def test_listing_preview_schema(self):
        preview = ListingPreview(
            channel="amazon",
            channel_name="Amazon",
            title="Test Title",
            title_char_count=10,
            title_max_chars=200,
            title_over_limit=False,
            description="Desc",
            description_char_count=4,
            description_max_chars=2000,
            description_over_limit=False,
            bullet_points=["Bullet 1"],
            keywords_used=["test"],
            backend_keywords="test kw",
            meta_title="",
            meta_description="",
            tags=[],
            handle="",
            html_description="",
            structured_data={},
            warnings=[],
            quality_score=80.0,
        )
        assert preview.channel == "amazon"
        assert preview.quality_score == 80.0
