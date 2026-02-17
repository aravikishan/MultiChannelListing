"""Application configuration for Multi-Channel Listing Generator."""

import os

# Server
HOST = "0.0.0.0"
PORT = int(os.environ.get("MCL_PORT", 8031))
DEBUG = os.environ.get("MCL_DEBUG", "false").lower() == "true"

# Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "instance", "multichannel_listing.db")
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL", f"sqlite:///{DATABASE_PATH}"
)

# Application
APP_NAME = "Multi-Channel Listing Generator"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "Generate optimized product listings for multiple sales channels "
    "from a single product input"
)

# Supported channels
SUPPORTED_CHANNELS = ["amazon", "ebay", "shopify", "etsy", "google_shopping"]

# Channel display names
CHANNEL_LABELS = {
    "amazon": "Amazon",
    "ebay": "eBay",
    "shopify": "Shopify",
    "etsy": "Etsy",
    "google_shopping": "Google Shopping",
}

# Amazon channel rules
AMAZON_TITLE_MAX_CHARS = 200
AMAZON_BULLET_COUNT = 5
AMAZON_BULLET_MAX_CHARS = 500
AMAZON_BACKEND_KEYWORDS_MAX_BYTES = 249
AMAZON_DESCRIPTION_MAX_CHARS = 2000

# eBay channel rules
EBAY_TITLE_MAX_CHARS = 80
EBAY_DESCRIPTION_HTML = True
EBAY_SUBTITLE_MAX_CHARS = 55
EBAY_ITEM_SPECIFICS_MAX = 15

# Shopify channel rules
SHOPIFY_SEO_TITLE_MAX_CHARS = 60
SHOPIFY_META_DESCRIPTION_MAX_CHARS = 155
SHOPIFY_HANDLE_MAX_CHARS = 255
SHOPIFY_TAGS_MAX = 250
SHOPIFY_BODY_HTML = True

# Etsy channel rules
ETSY_TITLE_MAX_CHARS = 140
ETSY_TAGS_MAX = 13
ETSY_TAG_MAX_CHARS = 20
ETSY_DESCRIPTION_MAX_CHARS = 10000
ETSY_MATERIALS_MAX = 13
ETSY_SECTIONS_MAX = 10

# Google Shopping rules
GOOGLE_TITLE_MAX_CHARS = 150
GOOGLE_DESCRIPTION_MAX_CHARS = 5000
GOOGLE_PRODUCT_TYPE_MAX_CHARS = 750

# Keyword optimization
MAX_KEYWORDS_PER_LISTING = 25
KEYWORD_DENSITY_TARGET = 0.02
KEYWORD_DENSITY_MAX = 0.04

# Pagination
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# Testing
TESTING = False
