"""SQLAlchemy ORM models and Pydantic schemas for the listing generator."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from models.database import Base


# ── SQLAlchemy ORM Models ──────────────────────────────────────────────────


class ProductModel(Base):
    """A product with raw data ready for listing generation."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(500), nullable=False)
    brand = Column(String(200), nullable=True, default="")
    category = Column(String(300), nullable=True, default="")
    subcategory = Column(String(300), nullable=True, default="")
    price = Column(Float, nullable=True, default=0.0)
    currency = Column(String(10), nullable=True, default="USD")
    raw_description = Column(Text, nullable=True, default="")
    features = Column(Text, nullable=True, default="")
    keywords = Column(Text, nullable=True, default="")
    sku = Column(String(100), nullable=True, default="")
    upc = Column(String(50), nullable=True, default="")
    weight = Column(String(50), nullable=True, default="")
    dimensions = Column(String(100), nullable=True, default="")
    material = Column(String(200), nullable=True, default="")
    color = Column(String(100), nullable=True, default="")
    size = Column(String(100), nullable=True, default="")
    image_url = Column(String(1000), nullable=True, default="")
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    listings = relationship(
        "ListingModel", back_populates="product", cascade="all, delete-orphan"
    )
    generation_jobs = relationship(
        "GenerationJobModel",
        back_populates="product",
        cascade="all, delete-orphan",
    )


class ChannelModel(Base):
    """A sales channel (Amazon, eBay, etc.)."""

    __tablename__ = "channels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True, default="")
    icon = Column(String(50), nullable=True, default="")
    title_max_chars = Column(Integer, nullable=True, default=200)
    description_max_chars = Column(Integer, nullable=True, default=5000)
    supports_html = Column(Integer, nullable=True, default=0)
    is_active = Column(Integer, nullable=True, default=1)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    listings = relationship(
        "ListingModel", back_populates="channel", cascade="all, delete-orphan"
    )
    templates = relationship(
        "ListingTemplateModel",
        back_populates="channel",
        cascade="all, delete-orphan",
    )


class ListingModel(Base):
    """A generated listing for a specific product + channel combination."""

    __tablename__ = "listings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    channel_slug = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True, default="")
    bullet_points = Column(Text, nullable=True, default="")
    keywords_used = Column(Text, nullable=True, default="")
    backend_keywords = Column(Text, nullable=True, default="")
    meta_title = Column(String(200), nullable=True, default="")
    meta_description = Column(String(500), nullable=True, default="")
    tags = Column(Text, nullable=True, default="")
    handle = Column(String(300), nullable=True, default="")
    html_description = Column(Text, nullable=True, default="")
    structured_data = Column(Text, nullable=True, default="")
    title_char_count = Column(Integer, nullable=True, default=0)
    description_char_count = Column(Integer, nullable=True, default=0)
    warnings = Column(Text, nullable=True, default="")
    quality_score = Column(Float, nullable=True, default=0.0)
    version = Column(Integer, nullable=True, default=1)
    status = Column(String(30), nullable=True, default="generated")
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    product = relationship("ProductModel", back_populates="listings")
    channel = relationship("ChannelModel", back_populates="listings")


class ListingTemplateModel(Base):
    """A template for generating listings on a specific channel."""

    __tablename__ = "listing_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    channel_slug = Column(String(50), nullable=False)
    name = Column(String(200), nullable=False)
    category = Column(String(200), nullable=True, default="general")
    title_template = Column(Text, nullable=True, default="")
    description_template = Column(Text, nullable=True, default="")
    bullet_template = Column(Text, nullable=True, default="")
    tags_template = Column(Text, nullable=True, default="")
    is_default = Column(Integer, nullable=True, default=0)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    channel = relationship("ChannelModel", back_populates="templates")


class GenerationJobModel(Base):
    """Tracks a listing generation request."""

    __tablename__ = "generation_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    channels_requested = Column(Text, nullable=False, default="")
    channels_completed = Column(Text, nullable=True, default="")
    status = Column(String(30), nullable=True, default="pending")
    listings_generated = Column(Integer, nullable=True, default=0)
    errors = Column(Text, nullable=True, default="")
    started_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    completed_at = Column(DateTime, nullable=True)

    product = relationship("ProductModel", back_populates="generation_jobs")


# ── Pydantic Schemas ──────────────────────────────────────────────────────


class ProductCreate(BaseModel):
    """Schema for creating a new product."""

    name: str
    brand: str = ""
    category: str = ""
    subcategory: str = ""
    price: float = 0.0
    currency: str = "USD"
    raw_description: str = ""
    features: str = ""
    keywords: str = ""
    sku: str = ""
    upc: str = ""
    weight: str = ""
    dimensions: str = ""
    material: str = ""
    color: str = ""
    size: str = ""
    image_url: str = ""


class ProductResponse(BaseModel):
    """Schema for product API responses."""

    id: int
    name: str
    brand: str
    category: str
    subcategory: str
    price: float
    currency: str
    raw_description: str
    features: str
    keywords: str
    sku: str
    upc: str
    weight: str
    dimensions: str
    material: str
    color: str
    size: str
    image_url: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class ListingResponse(BaseModel):
    """Schema for listing API responses."""

    id: int
    product_id: int
    channel_id: int
    channel_slug: str
    title: str
    description: str
    bullet_points: str
    keywords_used: str
    backend_keywords: str
    meta_title: str
    meta_description: str
    tags: str
    handle: str
    html_description: str
    structured_data: str
    title_char_count: int
    description_char_count: int
    warnings: str
    quality_score: float
    version: int
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class ChannelResponse(BaseModel):
    """Schema for channel API responses."""

    id: int
    slug: str
    name: str
    description: str
    icon: str
    title_max_chars: int
    description_max_chars: int
    supports_html: int
    is_active: int

    class Config:
        from_attributes = True


class ListingTemplateResponse(BaseModel):
    """Schema for listing template API responses."""

    id: int
    channel_id: int
    channel_slug: str
    name: str
    category: str
    title_template: str
    description_template: str
    bullet_template: str
    tags_template: str
    is_default: int

    class Config:
        from_attributes = True


class GenerationJobResponse(BaseModel):
    """Schema for generation job API responses."""

    id: int
    product_id: int
    channels_requested: str
    channels_completed: str
    status: str
    listings_generated: int
    errors: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None

    class Config:
        from_attributes = True


class GenerateRequest(BaseModel):
    """Schema for requesting listing generation."""

    channels: list[str] = Field(
        default_factory=lambda: [
            "amazon", "ebay", "shopify", "etsy", "google_shopping"
        ]
    )


class ListingPreview(BaseModel):
    """Schema for a single channel listing preview."""

    channel: str
    channel_name: str
    title: str
    title_char_count: int
    title_max_chars: int
    title_over_limit: bool
    description: str
    description_char_count: int
    description_max_chars: int
    description_over_limit: bool
    bullet_points: list[str]
    keywords_used: list[str]
    backend_keywords: str
    meta_title: str
    meta_description: str
    tags: list[str]
    handle: str
    html_description: str
    structured_data: dict
    warnings: list[str]
    quality_score: float


class GenerationResult(BaseModel):
    """Schema for the complete generation result."""

    product_id: int
    product_name: str
    job_id: int
    channels_generated: list[str]
    listings: list[ListingPreview]
    total_warnings: int
    average_quality_score: float


class BulkProductCreate(BaseModel):
    """Schema for bulk product creation."""

    products: list[ProductCreate]
