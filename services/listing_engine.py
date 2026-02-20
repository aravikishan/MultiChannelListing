"""Listing generation engine.

Takes a product and produces channel-optimized listings by applying
the rules from ``channel_rules``.  No external AI APIs -- pure
template-based generation.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from models.schemas import (
    GenerationJobModel,
    ListingModel,
    ProductModel,
    ChannelModel,
    ListingPreview,
    GenerationResult,
)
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
    generate_amazon_description,
    generate_ebay_html_description,
    generate_ebay_item_specifics,
    generate_etsy_description,
    generate_etsy_tags,
    generate_google_description,
    generate_google_structured_data,
    generate_shopify_html_description,
    generate_shopify_tags,
    get_channel_rule,
)


# ── Helpers ───────────────────────────────────────────────────────────────


def _parse_csv(text: str | None) -> list[str]:
    """Split a comma/newline-separated string into a clean list."""
    if not text:
        return []
    items: list[str] = []
    for line in text.replace("\n", ",").split(","):
        item = line.strip()
        if item:
            items.append(item)
    return items


def _keywords_used_in_text(
    text: str, keywords: list[str]
) -> list[str]:
    """Return the subset of *keywords* found in *text* (case-insensitive)."""
    lower = text.lower()
    return [kw for kw in keywords if kw.lower() in lower]


# ── Per-channel generators ────────────────────────────────────────────────


def _generate_amazon_listing(
    product: ProductModel,
    features: list[str],
    keywords: list[str],
) -> dict[str, Any]:
    """Produce all Amazon listing fields."""
    rule = get_channel_rule("amazon")

    title = format_amazon_title(
        name=product.name,
        brand=product.brand or "",
        category=product.category or "",
        keywords=keywords,
        max_chars=rule.title_max_chars,
    )

    bullets = generate_amazon_bullets(
        features=features,
        keywords=keywords,
        count=rule.bullet_count,
        max_chars=rule.bullet_max_chars,
    )

    description = generate_amazon_description(
        raw_description=product.raw_description or "",
        features=features,
        keywords=keywords,
        brand=product.brand or "",
        max_chars=rule.description_max_chars,
    )

    backend_kw = generate_amazon_backend_keywords(
        keywords=keywords,
        name=product.name,
        brand=product.brand or "",
        max_bytes=rule.backend_keywords_max_bytes,
    )

    combined_text = f"{title} {description} {' '.join(bullets)}"
    kw_used = _keywords_used_in_text(combined_text, keywords)

    quality, warnings = calculate_listing_quality(
        title=title,
        title_max=rule.title_max_chars,
        description=description,
        description_max=rule.description_max_chars,
        keywords_used=kw_used,
        total_keywords=keywords,
        bullet_points=bullets,
    )

    return {
        "channel_slug": "amazon",
        "title": title,
        "description": description,
        "bullet_points": "\n".join(bullets),
        "keywords_used": ",".join(kw_used),
        "backend_keywords": backend_kw,
        "meta_title": "",
        "meta_description": "",
        "tags": "",
        "handle": "",
        "html_description": "",
        "structured_data": "",
        "title_char_count": len(title),
        "description_char_count": len(description),
        "warnings": "|".join(warnings),
        "quality_score": quality,
    }


def _generate_ebay_listing(
    product: ProductModel,
    features: list[str],
    keywords: list[str],
) -> dict[str, Any]:
    """Produce all eBay listing fields."""
    rule = get_channel_rule("ebay")

    title = format_ebay_title(
        name=product.name,
        brand=product.brand or "",
        keywords=keywords,
        max_chars=rule.title_max_chars,
    )

    item_specifics = generate_ebay_item_specifics(
        brand=product.brand or "",
        category=product.category or "",
        material=product.material or "",
        color=product.color or "",
        size=product.size or "",
        features=features,
    )

    html_desc = generate_ebay_html_description(
        raw_description=product.raw_description or "",
        features=features,
        item_specifics=item_specifics,
        brand=product.brand or "",
        name=product.name,
        max_chars=rule.description_max_chars,
    )

    plain_desc = product.raw_description or product.name
    combined_text = f"{title} {html_desc}"
    kw_used = _keywords_used_in_text(combined_text, keywords)

    quality, warnings = calculate_listing_quality(
        title=title,
        title_max=rule.title_max_chars,
        description=html_desc,
        description_max=rule.description_max_chars,
        keywords_used=kw_used,
        total_keywords=keywords,
    )

    return {
        "channel_slug": "ebay",
        "title": title,
        "description": plain_desc[:rule.description_max_chars],
        "bullet_points": "",
        "keywords_used": ",".join(kw_used),
        "backend_keywords": "",
        "meta_title": "",
        "meta_description": "",
        "tags": "",
        "handle": "",
        "html_description": html_desc,
        "structured_data": json.dumps(item_specifics),
        "title_char_count": len(title),
        "description_char_count": len(html_desc),
        "warnings": "|".join(warnings),
        "quality_score": quality,
    }


def _generate_shopify_listing(
    product: ProductModel,
    features: list[str],
    keywords: list[str],
) -> dict[str, Any]:
    """Produce all Shopify listing fields."""
    rule = get_channel_rule("shopify")

    title = format_shopify_title(
        name=product.name,
        brand=product.brand or "",
        max_chars=rule.title_max_chars,
    )

    seo_title = format_shopify_seo_title(
        name=product.name,
        brand=product.brand or "",
        category=product.category or "",
        max_chars=rule.meta_title_max_chars,
    )

    meta_desc = format_shopify_meta_description(
        description=product.raw_description or product.name,
        keywords=keywords,
        max_chars=rule.meta_description_max_chars,
    )

    handle = format_shopify_handle(
        name=product.name, brand=product.brand or ""
    )

    html_body = generate_shopify_html_description(
        raw_description=product.raw_description or "",
        features=features,
        keywords=keywords,
        brand=product.brand or "",
        max_chars=rule.description_max_chars,
    )

    tags = generate_shopify_tags(
        category=product.category or "",
        keywords=keywords,
        brand=product.brand or "",
    )

    combined_text = f"{title} {seo_title} {meta_desc} {html_body}"
    kw_used = _keywords_used_in_text(combined_text, keywords)

    quality, warnings = calculate_listing_quality(
        title=title,
        title_max=rule.title_max_chars,
        description=html_body,
        description_max=rule.description_max_chars,
        keywords_used=kw_used,
        total_keywords=keywords,
        tags=tags,
    )

    return {
        "channel_slug": "shopify",
        "title": title,
        "description": product.raw_description or "",
        "bullet_points": "",
        "keywords_used": ",".join(kw_used),
        "backend_keywords": "",
        "meta_title": seo_title,
        "meta_description": meta_desc,
        "tags": ",".join(tags),
        "handle": handle,
        "html_description": html_body,
        "structured_data": "",
        "title_char_count": len(title),
        "description_char_count": len(html_body),
        "warnings": "|".join(warnings),
        "quality_score": quality,
    }


def _generate_etsy_listing(
    product: ProductModel,
    features: list[str],
    keywords: list[str],
) -> dict[str, Any]:
    """Produce all Etsy listing fields."""
    rule = get_channel_rule("etsy")

    title = format_etsy_title(
        name=product.name,
        keywords=keywords,
        material=product.material or "",
        max_chars=rule.title_max_chars,
    )

    description = generate_etsy_description(
        raw_description=product.raw_description or "",
        features=features,
        keywords=keywords,
        material=product.material or "",
        max_chars=rule.description_max_chars,
    )

    tags = generate_etsy_tags(
        name=product.name,
        category=product.category or "",
        keywords=keywords,
        material=product.material or "",
        color=product.color or "",
        max_tags=rule.tags_max,
        max_tag_chars=rule.tag_max_chars,
    )

    combined_text = f"{title} {description}"
    kw_used = _keywords_used_in_text(combined_text, keywords)

    quality, warnings = calculate_listing_quality(
        title=title,
        title_max=rule.title_max_chars,
        description=description,
        description_max=rule.description_max_chars,
        keywords_used=kw_used,
        total_keywords=keywords,
        tags=tags,
    )

    return {
        "channel_slug": "etsy",
        "title": title,
        "description": description,
        "bullet_points": "",
        "keywords_used": ",".join(kw_used),
        "backend_keywords": "",
        "meta_title": "",
        "meta_description": "",
        "tags": ",".join(tags),
        "handle": "",
        "html_description": "",
        "structured_data": "",
        "title_char_count": len(title),
        "description_char_count": len(description),
        "warnings": "|".join(warnings),
        "quality_score": quality,
    }


def _generate_google_shopping_listing(
    product: ProductModel,
    features: list[str],
    keywords: list[str],
) -> dict[str, Any]:
    """Produce all Google Shopping listing fields."""
    rule = get_channel_rule("google_shopping")

    title = format_google_title(
        name=product.name,
        brand=product.brand or "",
        color=product.color or "",
        size=product.size or "",
        max_chars=rule.title_max_chars,
    )

    description = generate_google_description(
        raw_description=product.raw_description or "",
        features=features,
        brand=product.brand or "",
        max_chars=rule.description_max_chars,
    )

    structured = generate_google_structured_data(
        name=product.name,
        brand=product.brand or "",
        category=product.category or "",
        price=product.price or 0.0,
        currency=product.currency or "USD",
        upc=product.upc or "",
        sku=product.sku or "",
        color=product.color or "",
        size=product.size or "",
        material=product.material or "",
        weight=product.weight or "",
    )

    combined_text = f"{title} {description}"
    kw_used = _keywords_used_in_text(combined_text, keywords)

    quality, warnings = calculate_listing_quality(
        title=title,
        title_max=rule.title_max_chars,
        description=description,
        description_max=rule.description_max_chars,
        keywords_used=kw_used,
        total_keywords=keywords,
    )

    return {
        "channel_slug": "google_shopping",
        "title": title,
        "description": description,
        "bullet_points": "",
        "keywords_used": ",".join(kw_used),
        "backend_keywords": "",
        "meta_title": "",
        "meta_description": "",
        "tags": "",
        "handle": "",
        "html_description": "",
        "structured_data": json.dumps(structured),
        "title_char_count": len(title),
        "description_char_count": len(description),
        "warnings": "|".join(warnings),
        "quality_score": quality,
    }


# ── Dispatch table ────────────────────────────────────────────────────────

_GENERATORS: dict[str, Any] = {
    "amazon": _generate_amazon_listing,
    "ebay": _generate_ebay_listing,
    "shopify": _generate_shopify_listing,
    "etsy": _generate_etsy_listing,
    "google_shopping": _generate_google_shopping_listing,
}


# ── Public API ────────────────────────────────────────────────────────────


def generate_listing_for_channel(
    product: ProductModel,
    channel_slug: str,
) -> dict[str, Any]:
    """Generate a single channel listing (dict of fields).

    Raises ``ValueError`` for unsupported channels.
    """
    generator = _GENERATORS.get(channel_slug)
    if generator is None:
        raise ValueError(
            f"No generator for channel {channel_slug!r}. "
            f"Supported: {list(_GENERATORS)}"
        )

    features = _parse_csv(product.features)
    keywords = _parse_csv(product.keywords)

    return generator(product, features, keywords)


def generate_listings(
    db: Session,
    product_id: int,
    channels: list[str],
) -> GenerationResult:
    """Generate listings for *product_id* across the given *channels*.

    Creates ``ListingModel`` rows and a ``GenerationJobModel``, then
    returns a ``GenerationResult`` with previews.
    """
    product = db.query(ProductModel).filter(
        ProductModel.id == product_id
    ).first()
    if product is None:
        raise ValueError(f"Product {product_id} not found")

    # Create the generation job
    job = GenerationJobModel(
        product_id=product_id,
        channels_requested=",".join(channels),
        status="processing",
    )
    db.add(job)
    db.flush()

    previews: list[ListingPreview] = []
    completed: list[str] = []
    errors: list[str] = []

    for ch_slug in channels:
        try:
            data = generate_listing_for_channel(product, ch_slug)

            # Resolve channel_id
            channel_row = db.query(ChannelModel).filter(
                ChannelModel.slug == ch_slug
            ).first()
            channel_id = channel_row.id if channel_row else 0

            listing = ListingModel(
                product_id=product_id,
                channel_id=channel_id,
                **data,
            )
            db.add(listing)
            db.flush()

            rule = get_channel_rule(ch_slug)

            preview = ListingPreview(
                channel=ch_slug,
                channel_name=rule.name,
                title=data["title"],
                title_char_count=data["title_char_count"],
                title_max_chars=rule.title_max_chars,
                title_over_limit=data["title_char_count"] > rule.title_max_chars,
                description=data["description"],
                description_char_count=data["description_char_count"],
                description_max_chars=rule.description_max_chars,
                description_over_limit=(
                    data["description_char_count"] > rule.description_max_chars
                ),
                bullet_points=(
                    data["bullet_points"].split("\n")
                    if data["bullet_points"] else []
                ),
                keywords_used=(
                    data["keywords_used"].split(",")
                    if data["keywords_used"] else []
                ),
                backend_keywords=data["backend_keywords"],
                meta_title=data["meta_title"],
                meta_description=data["meta_description"],
                tags=(
                    data["tags"].split(",") if data["tags"] else []
                ),
                handle=data["handle"],
                html_description=data["html_description"],
                structured_data=(
                    json.loads(data["structured_data"])
                    if data["structured_data"] else {}
                ),
                warnings=(
                    data["warnings"].split("|")
                    if data["warnings"] else []
                ),
                quality_score=data["quality_score"],
            )
            previews.append(preview)
            completed.append(ch_slug)

        except Exception as exc:
            errors.append(f"{ch_slug}: {exc}")

    job.channels_completed = ",".join(completed)
    job.listings_generated = len(completed)
    job.status = "completed" if not errors else "partial"
    job.errors = "|".join(errors) if errors else ""
    job.completed_at = datetime.now(timezone.utc)
    db.commit()

    total_warnings = sum(len(p.warnings) for p in previews)
    avg_quality = (
        sum(p.quality_score for p in previews) / len(previews)
        if previews else 0.0
    )

    return GenerationResult(
        product_id=product_id,
        product_name=product.name,
        job_id=job.id,
        channels_generated=completed,
        listings=previews,
        total_warnings=total_warnings,
        average_quality_score=round(avg_quality, 1),
    )


def get_listing_preview(listing: ListingModel) -> ListingPreview:
    """Convert a persisted ``ListingModel`` into a ``ListingPreview``."""
    rule = get_channel_rule(listing.channel_slug)
    return ListingPreview(
        channel=listing.channel_slug,
        channel_name=rule.name,
        title=listing.title,
        title_char_count=listing.title_char_count or 0,
        title_max_chars=rule.title_max_chars,
        title_over_limit=(listing.title_char_count or 0) > rule.title_max_chars,
        description=listing.description or "",
        description_char_count=listing.description_char_count or 0,
        description_max_chars=rule.description_max_chars,
        description_over_limit=(
            (listing.description_char_count or 0) > rule.description_max_chars
        ),
        bullet_points=(
            listing.bullet_points.split("\n")
            if listing.bullet_points else []
        ),
        keywords_used=(
            listing.keywords_used.split(",")
            if listing.keywords_used else []
        ),
        backend_keywords=listing.backend_keywords or "",
        meta_title=listing.meta_title or "",
        meta_description=listing.meta_description or "",
        tags=(
            listing.tags.split(",") if listing.tags else []
        ),
        handle=listing.handle or "",
        html_description=listing.html_description or "",
        structured_data=(
            json.loads(listing.structured_data)
            if listing.structured_data else {}
        ),
        warnings=(
            listing.warnings.split("|")
            if listing.warnings else []
        ),
        quality_score=listing.quality_score or 0.0,
    )
