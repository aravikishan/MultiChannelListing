"""REST API routes for the Multi-Channel Listing Generator."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models.database import get_db
from models.schemas import (
    ChannelModel,
    ChannelResponse,
    GenerateRequest,
    GenerationJobModel,
    GenerationJobResponse,
    GenerationResult,
    ListingModel,
    ListingResponse,
    ListingTemplateModel,
    ListingTemplateResponse,
    ProductCreate,
    ProductModel,
    ProductResponse,
    BulkProductCreate,
)
from services.channel_rules import ALL_CHANNEL_RULES
from services.listing_engine import generate_listings, get_listing_preview

router = APIRouter(prefix="/api", tags=["api"])


# ── Health ────────────────────────────────────────────────────────────────


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Return service health status."""
    try:
        db.execute(
            __import__("sqlalchemy").text("SELECT 1")
        )
        db_status = "connected"
    except Exception:
        db_status = "error"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "database": db_status,
        "channels": len(ALL_CHANNEL_RULES),
        "version": "1.0.0",
    }


# ── Products ──────────────────────────────────────────────────────────────


@router.post("/products", response_model=ProductResponse, status_code=201)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
):
    """Create a new product."""
    product = ProductModel(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return _product_to_response(product)


@router.post("/products/bulk", status_code=201)
def create_products_bulk(
    payload: BulkProductCreate,
    db: Session = Depends(get_db),
):
    """Create multiple products at once."""
    created = []
    for item in payload.products:
        product = ProductModel(**item.model_dump())
        db.add(product)
        db.flush()
        created.append(product)
    db.commit()
    return {
        "created": len(created),
        "products": [_product_to_response(p) for p in created],
    }


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    """List products with optional filtering."""
    query = db.query(ProductModel)
    if category:
        query = query.filter(ProductModel.category == category)
    if search:
        query = query.filter(ProductModel.name.ilike(f"%{search}%"))
    query = query.order_by(ProductModel.created_at.desc())
    products = query.offset(skip).limit(limit).all()
    return [_product_to_response(p) for p in products]


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Retrieve a single product by ID."""
    product = db.query(ProductModel).filter(
        ProductModel.id == product_id
    ).first()
    if not product:
        raise HTTPException(404, detail="Product not found")
    return _product_to_response(product)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Delete a product and all associated listings."""
    product = db.query(ProductModel).filter(
        ProductModel.id == product_id
    ).first()
    if not product:
        raise HTTPException(404, detail="Product not found")
    db.delete(product)
    db.commit()
    return None


# ── Generation ────────────────────────────────────────────────────────────


@router.post(
    "/generate/{product_id}", response_model=GenerationResult
)
def generate_product_listings(
    product_id: int,
    request: GenerateRequest | None = None,
    channel: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """Generate optimized listings for a product across channels.

    Accepts channel list via JSON body or ``?channel=`` query param.
    """
    product = db.query(ProductModel).filter(
        ProductModel.id == product_id
    ).first()
    if not product:
        raise HTTPException(404, detail="Product not found")

    if channel:
        channels = [channel]
    elif request and request.channels:
        channels = request.channels
    else:
        channels = list(ALL_CHANNEL_RULES.keys())

    for ch in channels:
        if ch not in ALL_CHANNEL_RULES:
            raise HTTPException(
                400,
                detail=f"Unsupported channel: {ch}. "
                       f"Supported: {list(ALL_CHANNEL_RULES)}",
            )

    try:
        result = generate_listings(db, product_id, channels)
    except ValueError as exc:
        raise HTTPException(400, detail=str(exc))

    return result


# ── Listings ──────────────────────────────────────────────────────────────


@router.get("/listings", response_model=list[ListingResponse])
def list_listings(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    channel: str | None = None,
    product_id: int | None = None,
    db: Session = Depends(get_db),
):
    """List generated listings with optional filtering."""
    query = db.query(ListingModel)
    if channel:
        query = query.filter(ListingModel.channel_slug == channel)
    if product_id:
        query = query.filter(ListingModel.product_id == product_id)
    query = query.order_by(ListingModel.created_at.desc())
    listings = query.offset(skip).limit(limit).all()
    return [_listing_to_response(lst) for lst in listings]


@router.get("/listings/{listing_id}", response_model=ListingResponse)
def get_listing(listing_id: int, db: Session = Depends(get_db)):
    """Retrieve a single listing by ID."""
    listing = db.query(ListingModel).filter(
        ListingModel.id == listing_id
    ).first()
    if not listing:
        raise HTTPException(404, detail="Listing not found")
    return _listing_to_response(listing)


@router.get("/listings/{listing_id}/preview")
def get_listing_preview_route(
    listing_id: int, db: Session = Depends(get_db)
):
    """Retrieve a listing preview with channel rule context."""
    listing = db.query(ListingModel).filter(
        ListingModel.id == listing_id
    ).first()
    if not listing:
        raise HTTPException(404, detail="Listing not found")
    return get_listing_preview(listing)


@router.delete("/listings/{listing_id}", status_code=204)
def delete_listing(listing_id: int, db: Session = Depends(get_db)):
    """Delete a listing."""
    listing = db.query(ListingModel).filter(
        ListingModel.id == listing_id
    ).first()
    if not listing:
        raise HTTPException(404, detail="Listing not found")
    db.delete(listing)
    db.commit()
    return None


# ── Channels ──────────────────────────────────────────────────────────────


@router.get("/channels", response_model=list[ChannelResponse])
def list_channels(db: Session = Depends(get_db)):
    """List all available sales channels."""
    channels = db.query(ChannelModel).order_by(ChannelModel.name).all()
    return [_channel_to_response(ch) for ch in channels]


@router.get("/channels/{slug}")
def get_channel_detail(slug: str, db: Session = Depends(get_db)):
    """Get channel details and its rules."""
    channel = db.query(ChannelModel).filter(
        ChannelModel.slug == slug
    ).first()
    if not channel:
        raise HTTPException(404, detail="Channel not found")
    rule = ALL_CHANNEL_RULES.get(slug, {})
    return {
        "channel": _channel_to_response(channel),
        "rules": {
            "title_max_chars": getattr(rule, "title_max_chars", 0),
            "description_max_chars": getattr(rule, "description_max_chars", 0),
            "supports_html": getattr(rule, "supports_html", False),
            "bullet_count": getattr(rule, "bullet_count", 0),
            "tags_max": getattr(rule, "tags_max", 0),
        } if rule else {},
    }


# ── Templates ─────────────────────────────────────────────────────────────


@router.get("/templates", response_model=list[ListingTemplateResponse])
def list_templates(
    channel: str | None = None,
    db: Session = Depends(get_db),
):
    """List listing templates, optionally filtered by channel."""
    query = db.query(ListingTemplateModel)
    if channel:
        query = query.filter(
            ListingTemplateModel.channel_slug == channel
        )
    return [_template_to_response(t) for t in query.all()]


# ── Generation jobs ──────────────────────────────────────────────────────


@router.get("/jobs", response_model=list[GenerationJobResponse])
def list_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List generation jobs."""
    jobs = (
        db.query(GenerationJobModel)
        .order_by(GenerationJobModel.started_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_job_to_response(j) for j in jobs]


@router.get("/jobs/{job_id}", response_model=GenerationJobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Get a specific generation job."""
    job = db.query(GenerationJobModel).filter(
        GenerationJobModel.id == job_id
    ).first()
    if not job:
        raise HTTPException(404, detail="Job not found")
    return _job_to_response(job)


# ── Stats ─────────────────────────────────────────────────────────────────


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """Dashboard statistics."""
    total_products = db.query(ProductModel).count()
    total_listings = db.query(ListingModel).count()
    total_jobs = db.query(GenerationJobModel).count()

    listings_by_channel: dict[str, int] = {}
    for slug in ALL_CHANNEL_RULES:
        count = db.query(ListingModel).filter(
            ListingModel.channel_slug == slug
        ).count()
        listings_by_channel[slug] = count

    avg_quality = 0.0
    all_listings = db.query(ListingModel).all()
    if all_listings:
        avg_quality = sum(
            lst.quality_score or 0 for lst in all_listings
        ) / len(all_listings)

    return {
        "total_products": total_products,
        "total_listings": total_listings,
        "total_jobs": total_jobs,
        "listings_by_channel": listings_by_channel,
        "average_quality_score": round(avg_quality, 1),
        "supported_channels": list(ALL_CHANNEL_RULES.keys()),
    }


# ── Response converters ──────────────────────────────────────────────────


def _product_to_response(p: ProductModel) -> ProductResponse:
    return ProductResponse(
        id=p.id,
        name=p.name,
        brand=p.brand or "",
        category=p.category or "",
        subcategory=p.subcategory or "",
        price=p.price or 0.0,
        currency=p.currency or "USD",
        raw_description=p.raw_description or "",
        features=p.features or "",
        keywords=p.keywords or "",
        sku=p.sku or "",
        upc=p.upc or "",
        weight=p.weight or "",
        dimensions=p.dimensions or "",
        material=p.material or "",
        color=p.color or "",
        size=p.size or "",
        image_url=p.image_url or "",
        created_at=str(p.created_at) if p.created_at else None,
        updated_at=str(p.updated_at) if p.updated_at else None,
    )


def _listing_to_response(lst: ListingModel) -> ListingResponse:
    return ListingResponse(
        id=lst.id,
        product_id=lst.product_id,
        channel_id=lst.channel_id,
        channel_slug=lst.channel_slug,
        title=lst.title,
        description=lst.description or "",
        bullet_points=lst.bullet_points or "",
        keywords_used=lst.keywords_used or "",
        backend_keywords=lst.backend_keywords or "",
        meta_title=lst.meta_title or "",
        meta_description=lst.meta_description or "",
        tags=lst.tags or "",
        handle=lst.handle or "",
        html_description=lst.html_description or "",
        structured_data=lst.structured_data or "",
        title_char_count=lst.title_char_count or 0,
        description_char_count=lst.description_char_count or 0,
        warnings=lst.warnings or "",
        quality_score=lst.quality_score or 0.0,
        version=lst.version or 1,
        status=lst.status or "generated",
        created_at=str(lst.created_at) if lst.created_at else None,
        updated_at=str(lst.updated_at) if lst.updated_at else None,
    )


def _channel_to_response(ch: ChannelModel) -> ChannelResponse:
    return ChannelResponse(
        id=ch.id,
        slug=ch.slug,
        name=ch.name,
        description=ch.description or "",
        icon=ch.icon or "",
        title_max_chars=ch.title_max_chars or 200,
        description_max_chars=ch.description_max_chars or 5000,
        supports_html=ch.supports_html or 0,
        is_active=ch.is_active if ch.is_active is not None else 1,
    )


def _template_to_response(t: ListingTemplateModel) -> ListingTemplateResponse:
    return ListingTemplateResponse(
        id=t.id,
        channel_id=t.channel_id,
        channel_slug=t.channel_slug,
        name=t.name,
        category=t.category or "general",
        title_template=t.title_template or "",
        description_template=t.description_template or "",
        bullet_template=t.bullet_template or "",
        tags_template=t.tags_template or "",
        is_default=t.is_default or 0,
    )


def _job_to_response(j: GenerationJobModel) -> GenerationJobResponse:
    return GenerationJobResponse(
        id=j.id,
        product_id=j.product_id,
        channels_requested=j.channels_requested or "",
        channels_completed=j.channels_completed or "",
        status=j.status or "pending",
        listings_generated=j.listings_generated or 0,
        errors=j.errors or "",
        started_at=str(j.started_at) if j.started_at else None,
        completed_at=str(j.completed_at) if j.completed_at else None,
    )
