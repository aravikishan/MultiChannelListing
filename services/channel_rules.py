"""Channel-specific rules for each sales platform.

Each channel has precise formatting requirements, character limits,
supported fields, and content guidelines.  This module encapsulates
all of that knowledge so the listing engine can remain channel-agnostic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ChannelRule:
    """Describes the constraints for a single sales channel."""

    slug: str
    name: str
    title_max_chars: int
    description_max_chars: int
    supports_html: bool = False
    bullet_count: int = 0
    bullet_max_chars: int = 0
    backend_keywords_max_bytes: int = 0
    meta_title_max_chars: int = 0
    meta_description_max_chars: int = 0
    handle_max_chars: int = 0
    tags_max: int = 0
    tag_max_chars: int = 0
    materials_max: int = 0
    supports_subtitle: bool = False
    subtitle_max_chars: int = 0
    item_specifics_max: int = 0
    supports_gtin: bool = False
    supports_mpn: bool = False
    product_type_max_chars: int = 0
    icon: str = ""
    description_text: str = ""


# ── Channel rule definitions ──────────────────────────────────────────────

AMAZON_RULES = ChannelRule(
    slug="amazon",
    name="Amazon",
    title_max_chars=200,
    description_max_chars=2000,
    supports_html=False,
    bullet_count=5,
    bullet_max_chars=500,
    backend_keywords_max_bytes=249,
    icon="shopping-cart",
    description_text=(
        "Amazon Marketplace with A+ Content support. "
        "Titles up to 200 characters, 5 bullet points, "
        "and backend search terms limited to 249 bytes."
    ),
)

EBAY_RULES = ChannelRule(
    slug="ebay",
    name="eBay",
    title_max_chars=80,
    description_max_chars=10000,
    supports_html=True,
    supports_subtitle=True,
    subtitle_max_chars=55,
    item_specifics_max=15,
    icon="tag",
    description_text=(
        "eBay marketplace with HTML description support. "
        "Title limited to 80 characters with optional subtitle. "
        "Supports item specifics for better search visibility."
    ),
)

SHOPIFY_RULES = ChannelRule(
    slug="shopify",
    name="Shopify",
    title_max_chars=255,
    description_max_chars=50000,
    supports_html=True,
    meta_title_max_chars=60,
    meta_description_max_chars=155,
    handle_max_chars=255,
    tags_max=250,
    icon="shopping-bag",
    description_text=(
        "Shopify storefront with SEO metadata. "
        "SEO title limited to 60 characters, meta description "
        "to 155 characters, with auto-generated URL handle."
    ),
)

ETSY_RULES = ChannelRule(
    slug="etsy",
    name="Etsy",
    title_max_chars=140,
    description_max_chars=10000,
    supports_html=False,
    tags_max=13,
    tag_max_chars=20,
    materials_max=13,
    icon="heart",
    description_text=(
        "Etsy marketplace optimized for handmade and vintage items. "
        "Title limited to 140 characters with up to 13 tags "
        "(20 chars each) and 13 materials."
    ),
)

GOOGLE_SHOPPING_RULES = ChannelRule(
    slug="google_shopping",
    name="Google Shopping",
    title_max_chars=150,
    description_max_chars=5000,
    supports_html=False,
    supports_gtin=True,
    supports_mpn=True,
    product_type_max_chars=750,
    icon="search",
    description_text=(
        "Google Shopping feed with structured attributes. "
        "Requires GTIN/MPN, product type taxonomy, and "
        "titles up to 150 characters."
    ),
)


ALL_CHANNEL_RULES: dict[str, ChannelRule] = {
    "amazon": AMAZON_RULES,
    "ebay": EBAY_RULES,
    "shopify": SHOPIFY_RULES,
    "etsy": ETSY_RULES,
    "google_shopping": GOOGLE_SHOPPING_RULES,
}


def get_channel_rule(channel_slug: str) -> ChannelRule:
    """Look up the rule set for *channel_slug*, or raise ValueError."""
    rule = ALL_CHANNEL_RULES.get(channel_slug)
    if rule is None:
        raise ValueError(
            f"Unknown channel: {channel_slug!r}. "
            f"Supported: {list(ALL_CHANNEL_RULES)}"
        )
    return rule


def list_channel_rules() -> list[ChannelRule]:
    """Return every registered channel rule (stable order)."""
    return list(ALL_CHANNEL_RULES.values())


# ── Title formatters ──────────────────────────────────────────────────────


def format_amazon_title(
    name: str,
    brand: str,
    category: str,
    keywords: list[str],
    max_chars: int = 200,
) -> str:
    """Build an Amazon-style title: Brand + Name + key attributes.

    Amazon recommends: Brand + Model + Product Type + Key Feature.
    We inject keywords where space permits.
    """
    parts: list[str] = []
    if brand:
        parts.append(brand)
    parts.append(name)
    if category:
        parts.append(f"- {category}")

    base = " ".join(parts)

    for kw in keywords:
        candidate = f"{base}, {kw}"
        if len(candidate) <= max_chars:
            base = candidate
        else:
            break

    return base[:max_chars]


def format_ebay_title(
    name: str,
    brand: str,
    keywords: list[str],
    max_chars: int = 80,
) -> str:
    """Build an eBay-style title with tight character limit.

    eBay titles benefit from keyword-rich content with no filler.
    """
    parts: list[str] = []
    if brand:
        parts.append(brand)
    parts.append(name)

    base = " ".join(parts)

    for kw in keywords:
        if kw.lower() in base.lower():
            continue
        candidate = f"{base} {kw}"
        if len(candidate) <= max_chars:
            base = candidate
        else:
            break

    return base[:max_chars]


def format_shopify_title(
    name: str,
    brand: str,
    max_chars: int = 255,
) -> str:
    """Build a Shopify product title -- clean and brand-forward."""
    if brand:
        title = f"{brand} {name}"
    else:
        title = name
    return title[:max_chars]


def format_shopify_seo_title(
    name: str,
    brand: str,
    category: str,
    max_chars: int = 60,
) -> str:
    """Build the Shopify SEO meta title (<=60 chars ideal)."""
    if brand and category:
        title = f"{name} by {brand} | {category}"
    elif brand:
        title = f"{name} by {brand}"
    elif category:
        title = f"{name} | {category}"
    else:
        title = name
    return title[:max_chars]


def format_shopify_handle(name: str, brand: str) -> str:
    """Generate a URL-safe Shopify handle."""
    raw = f"{brand} {name}" if brand else name
    handle = raw.lower().strip()
    handle = re.sub(r"[^a-z0-9\s-]", "", handle)
    handle = re.sub(r"[\s]+", "-", handle)
    handle = re.sub(r"-+", "-", handle)
    handle = handle.strip("-")
    return handle[:255]


def format_shopify_meta_description(
    description: str,
    keywords: list[str],
    max_chars: int = 155,
) -> str:
    """Build a Shopify meta description, injecting a keyword if room."""
    text = description.strip()
    if not text:
        text = "Shop this product at a great price."
    if len(text) > max_chars:
        text = text[: max_chars - 3].rsplit(" ", 1)[0] + "..."
    if keywords and len(text) < max_chars - 20:
        kw = keywords[0]
        if kw.lower() not in text.lower():
            text = f"{text} {kw}."
            if len(text) > max_chars:
                text = text[:max_chars]
    return text[:max_chars]


def format_etsy_title(
    name: str,
    keywords: list[str],
    material: str = "",
    max_chars: int = 140,
) -> str:
    """Build an Etsy-style title with keywords and optional material.

    Etsy favors keyword-packed, descriptive titles separated by pipes
    or commas -- up to 140 characters.
    """
    parts: list[str] = [name]
    if material:
        parts.append(material)

    base = " | ".join(parts)

    for kw in keywords:
        if kw.lower() in base.lower():
            continue
        candidate = f"{base} | {kw}"
        if len(candidate) <= max_chars:
            base = candidate
        else:
            break

    return base[:max_chars]


def format_google_title(
    name: str,
    brand: str,
    color: str = "",
    size: str = "",
    max_chars: int = 150,
) -> str:
    """Build a Google Shopping title with structured attributes."""
    parts: list[str] = []
    if brand:
        parts.append(brand)
    parts.append(name)
    if color:
        parts.append(f"- {color}")
    if size:
        parts.append(f"- {size}")

    title = " ".join(parts)
    return title[:max_chars]


# ── Bullet-point generators ──────────────────────────────────────────────


def generate_amazon_bullets(
    features: list[str],
    keywords: list[str],
    count: int = 5,
    max_chars: int = 500,
) -> list[str]:
    """Generate Amazon-style bullet points from features.

    Each bullet starts with an ALL-CAPS header, followed by a dash
    and the feature description.  Keywords are woven into bullets
    where they fit naturally.
    """
    bullets: list[str] = []
    headers = [
        "PREMIUM QUALITY",
        "VERSATILE DESIGN",
        "EASY TO USE",
        "PERFECT FIT",
        "SATISFACTION GUARANTEED",
        "DURABLE CONSTRUCTION",
        "GREAT VALUE",
        "INNOVATIVE FEATURES",
    ]

    for i in range(count):
        header = headers[i % len(headers)]
        if i < len(features):
            feat = features[i].strip()
        else:
            feat = "Designed with quality and customer satisfaction in mind"

        bullet = f"{header} - {feat}"

        if i < len(keywords):
            kw = keywords[i]
            if kw.lower() not in bullet.lower():
                bullet = f"{bullet}. Perfect for {kw}."

        bullet = bullet[:max_chars]
        bullets.append(bullet)

    return bullets


def generate_ebay_item_specifics(
    brand: str,
    category: str,
    material: str,
    color: str,
    size: str,
    features: list[str],
) -> dict[str, str]:
    """Build eBay item specifics dictionary."""
    specifics: dict[str, str] = {}
    if brand:
        specifics["Brand"] = brand
    if category:
        specifics["Type"] = category
    if material:
        specifics["Material"] = material
    if color:
        specifics["Color"] = color
    if size:
        specifics["Size"] = size
    if features:
        specifics["Features"] = ", ".join(features[:3])
    specifics["Condition"] = "New"
    return specifics


# ── Description generators ────────────────────────────────────────────────


def generate_amazon_description(
    raw_description: str,
    features: list[str],
    keywords: list[str],
    brand: str = "",
    max_chars: int = 2000,
) -> str:
    """Generate a plain-text Amazon product description."""
    paragraphs: list[str] = []

    if brand:
        paragraphs.append(
            f"From {brand}, a trusted name in quality products."
        )

    if raw_description:
        paragraphs.append(raw_description.strip())

    if features:
        feat_text = "Key features include: " + "; ".join(
            f.strip() for f in features[:5]
        ) + "."
        paragraphs.append(feat_text)

    if keywords:
        kw_sentence = (
            "Perfect for " + ", ".join(keywords[:3]) + " and more."
        )
        paragraphs.append(kw_sentence)

    paragraphs.append(
        "Order now and experience the difference that quality makes."
    )

    description = "\n\n".join(paragraphs)
    return description[:max_chars]


def generate_ebay_html_description(
    raw_description: str,
    features: list[str],
    item_specifics: dict[str, str],
    brand: str = "",
    name: str = "",
    max_chars: int = 10000,
) -> str:
    """Generate an HTML-formatted eBay listing description."""
    sections: list[str] = []

    sections.append(
        f'<div style="font-family:Arial,sans-serif;max-width:800px;'
        f'margin:0 auto;padding:20px;">'
    )

    if name:
        sections.append(f'<h1 style="color:#333;border-bottom:2px solid '
                        f'#e74c3c;padding-bottom:10px;">{name}</h1>')

    if brand:
        sections.append(
            f'<p style="color:#666;font-size:14px;">'
            f'Brand: <strong>{brand}</strong></p>'
        )

    if raw_description:
        sections.append(
            f'<div style="margin:15px 0;line-height:1.6;">'
            f'<h2 style="color:#444;">Description</h2>'
            f'<p>{raw_description}</p></div>'
        )

    if features:
        sections.append(
            '<div style="margin:15px 0;">'
            '<h2 style="color:#444;">Features</h2><ul>'
        )
        for feat in features[:8]:
            sections.append(
                f'<li style="margin:5px 0;">{feat.strip()}</li>'
            )
        sections.append("</ul></div>")

    if item_specifics:
        sections.append(
            '<div style="margin:15px 0;">'
            '<h2 style="color:#444;">Item Specifics</h2>'
            '<table style="border-collapse:collapse;width:100%;">'
        )
        for key, val in item_specifics.items():
            sections.append(
                f'<tr><td style="border:1px solid #ddd;padding:8px;'
                f'background:#f9f9f9;font-weight:bold;">{key}</td>'
                f'<td style="border:1px solid #ddd;padding:8px;">'
                f'{val}</td></tr>'
            )
        sections.append("</table></div>")

    sections.append("</div>")

    html = "\n".join(sections)
    return html[:max_chars]


def generate_shopify_html_description(
    raw_description: str,
    features: list[str],
    keywords: list[str],
    brand: str = "",
    max_chars: int = 50000,
) -> str:
    """Generate Shopify body HTML with SEO-friendly structure."""
    parts: list[str] = []

    if brand:
        parts.append(f"<p><strong>By {brand}</strong></p>")

    if raw_description:
        paras = raw_description.split("\n")
        for para in paras:
            stripped = para.strip()
            if stripped:
                parts.append(f"<p>{stripped}</p>")

    if features:
        parts.append("<h3>Features</h3>\n<ul>")
        for feat in features:
            parts.append(f"  <li>{feat.strip()}</li>")
        parts.append("</ul>")

    if keywords:
        kw_text = ", ".join(keywords[:5])
        parts.append(f"<p><em>Related: {kw_text}</em></p>")

    html = "\n".join(parts)
    return html[:max_chars]


def generate_etsy_description(
    raw_description: str,
    features: list[str],
    keywords: list[str],
    material: str = "",
    max_chars: int = 10000,
) -> str:
    """Generate an Etsy-style plain-text description.

    Etsy descriptions tend to be warm, personal, and detail-oriented.
    """
    paragraphs: list[str] = []

    if raw_description:
        paragraphs.append(raw_description.strip())

    if features:
        paragraphs.append("✦ Details ✦")
        for feat in features:
            paragraphs.append(f"• {feat.strip()}")

    if material:
        paragraphs.append(f"\n✦ Materials ✦\n• {material}")

    if keywords:
        paragraphs.append(
            "\n✦ Perfect For ✦\n• "
            + "\n• ".join(keywords[:5])
        )

    paragraphs.append(
        "\n✦ Shipping ✦\n"
        "All items are carefully packed and shipped with tracking. "
        "Please allow 1-3 business days for processing."
    )

    description = "\n".join(paragraphs)
    return description[:max_chars]


def generate_google_description(
    raw_description: str,
    features: list[str],
    brand: str = "",
    max_chars: int = 5000,
) -> str:
    """Generate a Google Shopping product description.

    Google prefers factual, attribute-rich descriptions without
    promotional language.
    """
    parts: list[str] = []

    if brand:
        parts.append(f"{brand}.")

    if raw_description:
        parts.append(raw_description.strip())

    if features:
        feat_text = "Features: " + ". ".join(
            f.strip() for f in features[:5]
        ) + "."
        parts.append(feat_text)

    description = " ".join(parts)
    return description[:max_chars]


# ── Tag generators ────────────────────────────────────────────────────────


def generate_etsy_tags(
    name: str,
    category: str,
    keywords: list[str],
    material: str = "",
    color: str = "",
    max_tags: int = 13,
    max_tag_chars: int = 20,
) -> list[str]:
    """Generate Etsy tags from product attributes.

    Each tag must be <= 20 characters.  We collect from keywords,
    category, material, and color, then deduplicate.
    """
    candidates: list[str] = []

    for kw in keywords:
        tag = kw.strip()[:max_tag_chars]
        if tag:
            candidates.append(tag)

    if category:
        for part in category.split(","):
            tag = part.strip()[:max_tag_chars]
            if tag:
                candidates.append(tag)

    if material:
        tag = material.strip()[:max_tag_chars]
        if tag:
            candidates.append(tag)

    if color:
        tag = color.strip()[:max_tag_chars]
        if tag:
            candidates.append(tag)

    name_words = name.split()
    for word in name_words:
        tag = word.strip()[:max_tag_chars]
        if len(tag) > 2:
            candidates.append(tag)

    seen: set[str] = set()
    tags: list[str] = []
    for tag in candidates:
        lower = tag.lower()
        if lower not in seen:
            seen.add(lower)
            tags.append(tag)
        if len(tags) >= max_tags:
            break

    return tags


def generate_shopify_tags(
    category: str,
    keywords: list[str],
    brand: str = "",
) -> list[str]:
    """Generate Shopify tags from product attributes."""
    tags: list[str] = []
    if brand:
        tags.append(brand)
    if category:
        tags.append(category)
    for kw in keywords:
        tag = kw.strip()
        if tag and tag not in tags:
            tags.append(tag)
    return tags[:250]


# ── Backend keywords ──────────────────────────────────────────────────────


def generate_amazon_backend_keywords(
    keywords: list[str],
    name: str,
    brand: str,
    max_bytes: int = 249,
) -> str:
    """Generate Amazon backend search terms.

    Backend keywords must not exceed 249 bytes.  We exclude words
    already in the product title and brand to avoid redundancy.
    """
    title_words = set(name.lower().split())
    if brand:
        title_words.update(brand.lower().split())

    filtered: list[str] = []
    for kw in keywords:
        words = kw.lower().split()
        new_words = [w for w in words if w not in title_words]
        if new_words:
            filtered.append(" ".join(new_words))

    result = ""
    for kw in filtered:
        candidate = f"{result} {kw}".strip() if result else kw
        if len(candidate.encode("utf-8")) <= max_bytes:
            result = candidate
        else:
            break

    return result


# ── Structured data for Google Shopping ───────────────────────────────────


def generate_google_structured_data(
    name: str,
    brand: str,
    category: str,
    price: float,
    currency: str,
    upc: str = "",
    sku: str = "",
    color: str = "",
    size: str = "",
    material: str = "",
    weight: str = "",
) -> dict:
    """Build Google Shopping structured attributes."""
    data: dict = {
        "title": name,
        "brand": brand,
        "product_type": category,
        "price": f"{price:.2f} {currency}",
        "availability": "in_stock",
        "condition": "new",
    }
    if upc:
        data["gtin"] = upc
    if sku:
        data["mpn"] = sku
    if color:
        data["color"] = color
    if size:
        data["size"] = size
    if material:
        data["material"] = material
    if weight:
        data["shipping_weight"] = weight
    return data


# ── Quality scoring ──────────────────────────────────────────────────────


def calculate_listing_quality(
    title: str,
    title_max: int,
    description: str,
    description_max: int,
    keywords_used: list[str],
    total_keywords: list[str],
    bullet_points: list[str] | None = None,
    tags: list[str] | None = None,
) -> tuple[float, list[str]]:
    """Score a listing from 0-100 and return warnings.

    Scoring criteria:
    - Title length utilisation (0-25 pts)
    - Description length utilisation (0-25 pts)
    - Keyword coverage (0-25 pts)
    - Content completeness (0-25 pts)
    """
    score = 0.0
    warnings: list[str] = []

    # Title scoring
    title_len = len(title)
    if title_len == 0:
        warnings.append("Title is empty")
    elif title_len > title_max:
        warnings.append(
            f"Title exceeds limit: {title_len}/{title_max} chars"
        )
        score += 10
    else:
        ratio = title_len / title_max
        if ratio >= 0.5:
            score += 25
        elif ratio >= 0.3:
            score += 15
            warnings.append("Title could be longer for better visibility")
        else:
            score += 5
            warnings.append("Title is too short")

    # Description scoring
    desc_len = len(description)
    if desc_len == 0:
        warnings.append("Description is empty")
    elif desc_len > description_max:
        warnings.append(
            f"Description exceeds limit: {desc_len}/{description_max} chars"
        )
        score += 10
    else:
        ratio = desc_len / description_max if description_max else 0
        if ratio >= 0.2:
            score += 25
        elif ratio >= 0.1:
            score += 15
            warnings.append("Description could be more detailed")
        else:
            score += 5
            warnings.append("Description is very short")

    # Keyword coverage
    if total_keywords:
        used = len(keywords_used)
        total = len(total_keywords)
        coverage = used / total if total else 0
        if coverage >= 0.5:
            score += 25
        elif coverage >= 0.3:
            score += 15
        else:
            score += 5
            warnings.append(
                f"Only {used}/{total} keywords used"
            )
    else:
        score += 15
        warnings.append("No keywords provided for optimization")

    # Content completeness
    completeness = 0
    if title:
        completeness += 1
    if description:
        completeness += 1
    if bullet_points:
        completeness += 1
    if tags:
        completeness += 1

    if completeness >= 3:
        score += 25
    elif completeness >= 2:
        score += 15
    else:
        score += 5
        warnings.append("Listing is missing optional fields")

    return min(score, 100.0), warnings
