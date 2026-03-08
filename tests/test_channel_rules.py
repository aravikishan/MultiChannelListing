"""Tests for channel rules and formatting functions."""

import pytest

from services.channel_rules import (
    ALL_CHANNEL_RULES,
    calculate_listing_quality,
    format_amazon_title,
    format_ebay_title,
    format_etsy_title,
    format_google_title,
    format_shopify_handle,
    format_shopify_meta_description,
    format_shopify_seo_title,
    format_shopify_title,
    generate_amazon_backend_keywords,
    generate_amazon_bullets,
    generate_ebay_item_specifics,
    generate_etsy_tags,
    generate_google_structured_data,
    generate_shopify_tags,
    get_channel_rule,
    list_channel_rules,
)


class TestChannelRuleLookup:
    def test_get_known_channel(self):
        rule = get_channel_rule("amazon")
        assert rule.slug == "amazon"
        assert rule.title_max_chars == 200

    def test_get_unknown_channel(self):
        with pytest.raises(ValueError, match="Unknown channel"):
            get_channel_rule("wish")

    def test_list_all_rules(self):
        rules = list_channel_rules()
        assert len(rules) == 5
        slugs = [r.slug for r in rules]
        assert "amazon" in slugs
        assert "etsy" in slugs


class TestAmazonFormatting:
    def test_title_within_limit(self):
        title = format_amazon_title(
            "Widget Pro", "Acme", "Tools", ["durable", "steel"],
        )
        assert len(title) <= 200
        assert "Acme" in title
        assert "Widget Pro" in title

    def test_title_truncation(self):
        long_kw = ["keyword" * 10 for _ in range(20)]
        title = format_amazon_title("X", "B", "C", long_kw)
        assert len(title) <= 200

    def test_bullets_count(self):
        bullets = generate_amazon_bullets(
            ["Fast", "Durable"], ["tool", "widget"], count=5,
        )
        assert len(bullets) == 5
        assert all(len(b) <= 500 for b in bullets)

    def test_backend_keywords_byte_limit(self):
        kws = ["keyword" + str(i) for i in range(50)]
        result = generate_amazon_backend_keywords(
            kws, "product name", "brand",
        )
        assert len(result.encode("utf-8")) <= 249


class TestEbayFormatting:
    def test_title_within_limit(self):
        title = format_ebay_title(
            "Bluetooth Speaker", "JBL", ["portable", "waterproof"],
        )
        assert len(title) <= 80

    def test_item_specifics(self):
        specifics = generate_ebay_item_specifics(
            "Nike", "Shoes", "Leather", "Black", "10", ["Comfortable"],
        )
        assert specifics["Brand"] == "Nike"
        assert specifics["Condition"] == "New"
        assert "Material" in specifics


class TestShopifyFormatting:
    def test_title(self):
        title = format_shopify_title("Widget", "Acme")
        assert title == "Acme Widget"

    def test_seo_title_length(self):
        seo = format_shopify_seo_title(
            "Long Product Name", "BrandName", "Category",
        )
        assert len(seo) <= 60

    def test_handle_generation(self):
        handle = format_shopify_handle("Widget Pro 3000!", "Acme")
        assert " " not in handle
        assert handle.islower() or "-" in handle

    def test_meta_description(self):
        meta = format_shopify_meta_description(
            "A great product description that tells you everything.",
            ["widget"],
        )
        assert len(meta) <= 155

    def test_tags(self):
        tags = generate_shopify_tags(
            "Electronics", ["wireless", "bluetooth"], "Sony",
        )
        assert "Sony" in tags
        assert "Electronics" in tags


class TestEtsyFormatting:
    def test_title_within_limit(self):
        title = format_etsy_title(
            "Handmade Wooden Bowl", ["wood", "kitchen", "gift"],
            material="Oak",
        )
        assert len(title) <= 140

    def test_tags_limit(self):
        tags = generate_etsy_tags(
            "Bowl", "Kitchen", ["wood", "handmade", "gift", "home",
            "decor", "natural", "organic", "artisan", "craft",
            "rustic", "modern", "eco", "sustainable", "unique"],
        )
        assert len(tags) <= 13
        for tag in tags:
            assert len(tag) <= 20


class TestGoogleFormatting:
    def test_title(self):
        title = format_google_title(
            "Running Shoes", "Nike", "Red", "10",
        )
        assert len(title) <= 150
        assert "Nike" in title

    def test_structured_data(self):
        data = generate_google_structured_data(
            "Widget", "Acme", "Tools", 29.99, "USD",
            upc="012345678901", sku="WDG-001",
            color="Blue", size="Medium",
        )
        assert data["brand"] == "Acme"
        assert data["gtin"] == "012345678901"
        assert data["mpn"] == "WDG-001"
        assert data["availability"] == "in_stock"


class TestQualityScoring:
    def test_high_quality_listing(self):
        score, warnings = calculate_listing_quality(
            title="A" * 120, title_max=200,
            description="B" * 500, description_max=2000,
            keywords_used=["a", "b", "c"],
            total_keywords=["a", "b", "c", "d"],
            bullet_points=["bullet1", "bullet2"],
            tags=["tag1", "tag2"],
        )
        assert score >= 75
        assert len(warnings) <= 2

    def test_low_quality_listing(self):
        score, warnings = calculate_listing_quality(
            title="Hi", title_max=200,
            description="", description_max=2000,
            keywords_used=[],
            total_keywords=["a", "b", "c"],
        )
        assert score < 50
        assert len(warnings) >= 2

    def test_over_limit_warning(self):
        score, warnings = calculate_listing_quality(
            title="X" * 250, title_max=200,
            description="Y" * 100, description_max=50,
            keywords_used=["a"],
            total_keywords=["a"],
        )
        assert any("exceeds" in w for w in warnings)
