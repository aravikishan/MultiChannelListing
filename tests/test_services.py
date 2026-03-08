"""Service-layer tests for the listing engine."""

import pytest

from models.schemas import ProductModel
from services.listing_engine import (
    _parse_csv,
    _keywords_used_in_text,
    generate_listing_for_channel,
    generate_listings,
)


class TestHelpers:
    def test_parse_csv_simple(self):
        result = _parse_csv("a, b, c")
        assert result == ["a", "b", "c"]

    def test_parse_csv_newlines(self):
        result = _parse_csv("one\ntwo\nthree")
        assert result == ["one", "two", "three"]

    def test_parse_csv_empty(self):
        assert _parse_csv("") == []
        assert _parse_csv(None) == []

    def test_keywords_used_in_text(self):
        text = "This is a wireless bluetooth headphone review"
        keywords = ["wireless", "bluetooth", "noise cancelling"]
        used = _keywords_used_in_text(text, keywords)
        assert "wireless" in used
        assert "bluetooth" in used
        assert "noise cancelling" not in used


class TestGenerateListingForChannel:
    def test_generate_amazon_listing(self, db, sample_product):
        result = generate_listing_for_channel(sample_product, "amazon")
        assert result["channel_slug"] == "amazon"
        assert len(result["title"]) <= 200
        assert result["title_char_count"] > 0
        assert result["quality_score"] > 0
        bullets = result["bullet_points"].split("\n")
        assert len(bullets) == 5

    def test_generate_ebay_listing(self, db, sample_product):
        result = generate_listing_for_channel(sample_product, "ebay")
        assert result["channel_slug"] == "ebay"
        assert len(result["title"]) <= 80
        assert result["html_description"] != ""

    def test_generate_shopify_listing(self, db, sample_product):
        result = generate_listing_for_channel(sample_product, "shopify")
        assert result["channel_slug"] == "shopify"
        assert result["meta_title"] != ""
        assert result["meta_description"] != ""
        assert result["handle"] != ""
        assert result["tags"] != ""

    def test_generate_etsy_listing(self, db, sample_product):
        result = generate_listing_for_channel(sample_product, "etsy")
        assert result["channel_slug"] == "etsy"
        assert len(result["title"]) <= 140
        tags = result["tags"].split(",")
        assert len(tags) <= 13
        for tag in tags:
            assert len(tag) <= 20

    def test_generate_google_shopping_listing(self, db, sample_product):
        result = generate_listing_for_channel(
            sample_product, "google_shopping"
        )
        assert result["channel_slug"] == "google_shopping"
        assert result["structured_data"] != ""
        assert len(result["title"]) <= 150

    def test_generate_invalid_channel(self, db, sample_product):
        with pytest.raises(ValueError, match="No generator"):
            generate_listing_for_channel(sample_product, "nonexistent")


class TestGenerateListings:
    def test_generate_all_channels(
        self, db, seed_channels, sample_product
    ):
        result = generate_listings(
            db, sample_product.id,
            ["amazon", "ebay", "shopify", "etsy", "google_shopping"],
        )
        assert result.product_id == sample_product.id
        assert len(result.channels_generated) == 5
        assert len(result.listings) == 5
        assert result.average_quality_score > 0

    def test_generate_product_not_found(self, db):
        with pytest.raises(ValueError, match="not found"):
            generate_listings(db, 99999, ["amazon"])
