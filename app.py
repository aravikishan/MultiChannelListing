"""FastAPI application entry point for Multi-Channel Listing Generator.

Start with:
    uvicorn app:app --host 0.0.0.0 --port 8031 --reload
"""

from __future__ import annotations

import json
import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import config
from models.database import Base, SessionLocal, engine, init_db
from models.schemas import ChannelModel, ListingTemplateModel, ProductModel
from routes.api import router as api_router
from routes.views import router as views_router
from services.channel_rules import ALL_CHANNEL_RULES

app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description=config.APP_DESCRIPTION,
)


# ── Routes ────────────────────────────────────────────────────────────────

app.include_router(api_router)
app.include_router(views_router)

# ── Static files ──────────────────────────────────────────────────────────

_static_dir = os.path.join(os.path.dirname(__file__), "frontend", "static")
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")


# ── Startup ───────────────────────────────────────────────────────────────


def _seed_channels(db) -> None:
    """Ensure all supported channels exist in the database."""
    for slug, rule in ALL_CHANNEL_RULES.items():
        existing = db.query(ChannelModel).filter(
            ChannelModel.slug == slug
        ).first()
        if not existing:
            ch = ChannelModel(
                slug=rule.slug,
                name=rule.name,
                description=rule.description_text,
                icon=rule.icon,
                title_max_chars=rule.title_max_chars,
                description_max_chars=rule.description_max_chars,
                supports_html=1 if rule.supports_html else 0,
                is_active=1,
            )
            db.add(ch)
    db.commit()


def _seed_templates(db) -> None:
    """Insert default listing templates for each channel."""
    templates = [
        {
            "channel_slug": "amazon",
            "name": "Standard Amazon Template",
            "category": "general",
            "title_template": "{brand} {name} - {category}",
            "description_template": (
                "From {brand}. {description}. "
                "Key features: {features}."
            ),
            "bullet_template": "FEATURE - {feature}",
            "is_default": 1,
        },
        {
            "channel_slug": "ebay",
            "name": "Standard eBay Template",
            "category": "general",
            "title_template": "{brand} {name}",
            "description_template": (
                "<h2>{name}</h2><p>{description}</p>"
            ),
            "is_default": 1,
        },
        {
            "channel_slug": "shopify",
            "name": "Standard Shopify Template",
            "category": "general",
            "title_template": "{brand} {name}",
            "description_template": (
                "<p>{description}</p>"
                "<h3>Features</h3><ul>{features_html}</ul>"
            ),
            "is_default": 1,
        },
        {
            "channel_slug": "etsy",
            "name": "Standard Etsy Template",
            "category": "general",
            "title_template": "{name} | {material} | {keywords}",
            "description_template": (
                "{description}\n\n"
                "Details:\n{features}"
            ),
            "is_default": 1,
        },
        {
            "channel_slug": "google_shopping",
            "name": "Standard Google Shopping Template",
            "category": "general",
            "title_template": "{brand} {name} - {color} - {size}",
            "description_template": (
                "{brand}. {description}. "
                "Features: {features}."
            ),
            "is_default": 1,
        },
    ]

    for tpl_data in templates:
        slug = tpl_data["channel_slug"]
        existing = db.query(ListingTemplateModel).filter(
            ListingTemplateModel.channel_slug == slug,
            ListingTemplateModel.is_default == 1,
        ).first()
        if existing:
            continue
        channel = db.query(ChannelModel).filter(
            ChannelModel.slug == slug
        ).first()
        if not channel:
            continue
        tpl = ListingTemplateModel(
            channel_id=channel.id,
            channel_slug=slug,
            name=tpl_data["name"],
            category=tpl_data["category"],
            title_template=tpl_data.get("title_template", ""),
            description_template=tpl_data.get("description_template", ""),
            bullet_template=tpl_data.get("bullet_template", ""),
            tags_template=tpl_data.get("tags_template", ""),
            is_default=tpl_data.get("is_default", 0),
        )
        db.add(tpl)
    db.commit()


def _seed_sample_products(db) -> None:
    """Load sample products from seed_data/data.json if it exists."""
    seed_path = os.path.join(
        os.path.dirname(__file__), "seed_data", "data.json"
    )
    if not os.path.exists(seed_path):
        return
    if db.query(ProductModel).count() > 0:
        return
    with open(seed_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    for item in data.get("products", []):
        product = ProductModel(
            name=item.get("name", ""),
            brand=item.get("brand", ""),
            category=item.get("category", ""),
            subcategory=item.get("subcategory", ""),
            price=item.get("price", 0.0),
            currency=item.get("currency", "USD"),
            raw_description=item.get("raw_description", ""),
            features=item.get("features", ""),
            keywords=item.get("keywords", ""),
            sku=item.get("sku", ""),
            upc=item.get("upc", ""),
            weight=item.get("weight", ""),
            dimensions=item.get("dimensions", ""),
            material=item.get("material", ""),
            color=item.get("color", ""),
            size=item.get("size", ""),
            image_url=item.get("image_url", ""),
        )
        db.add(product)
    db.commit()


@app.on_event("startup")
def startup_event():
    """Initialize database, seed channels and sample data."""
    init_db()
    db = SessionLocal()
    try:
        _seed_channels(db)
        _seed_templates(db)
        _seed_sample_products(db)
    finally:
        db.close()
