"""Shared test fixtures for the Multi-Channel Listing Generator."""

import os
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import config
config.TESTING = True

from models.database import Base, get_db
from models.schemas import ChannelModel, ProductModel

# In-memory SQLite for tests
TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_database():
    """Create and tear down tables for every test."""
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture()
def db():
    """Provide a database session."""
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    """Provide a FastAPI test client."""
    from app import app
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def seed_channels(db):
    """Insert all channels into the test database."""
    from services.channel_rules import ALL_CHANNEL_RULES
    for slug, rule in ALL_CHANNEL_RULES.items():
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


@pytest.fixture()
def sample_product(db):
    """Insert a sample product and return it."""
    product = ProductModel(
        name="Premium Wireless Bluetooth Headphones",
        brand="SoundMax",
        category="Electronics, Audio",
        subcategory="Over-Ear Headphones",
        price=79.99,
        currency="USD",
        raw_description=(
            "Experience crystal-clear audio with SoundMax Premium "
            "Wireless Bluetooth Headphones. Featuring advanced noise "
            "cancellation, 30-hour battery life, and ultra-comfortable "
            "memory foam ear cushions. Perfect for music lovers, "
            "commuters, and professionals."
        ),
        features=(
            "Active Noise Cancellation,"
            "30-hour battery life,"
            "Bluetooth 5.3 connectivity,"
            "Memory foam ear cushions,"
            "Foldable design for portability,"
            "Built-in microphone for calls,"
            "Quick charge - 5 min for 2 hours"
        ),
        keywords=(
            "wireless headphones,bluetooth headphones,"
            "noise cancelling,over-ear headphones,"
            "comfortable headphones,long battery life,"
            "work from home,travel headphones"
        ),
        sku="SM-WBH-001",
        upc="012345678901",
        weight="250g",
        dimensions="20x18x8 cm",
        material="Plastic, Memory Foam, Steel",
        color="Matte Black",
        size="One Size",
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product
