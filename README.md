# Multi-Channel Listing Generator

> Generate optimized product listings for multiple sales channels from a single product input.

[![CI](https://github.com/your-org/multichannel-listing/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/multichannel-listing/actions)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Overview

Multi-Channel Listing Generator is a web application that takes a single
product description and generates optimized listings for five major sales
channels:

| Channel          | Title Limit | Key Features                                    |
|------------------|-------------|------------------------------------------------|
| **Amazon**       | 200 chars   | 5 bullet points, backend search terms, A+       |
| **eBay**         | 80 chars    | HTML description, item specifics, subtitle       |
| **Shopify**      | 255 chars   | SEO title (60), meta desc (155), URL handle      |
| **Etsy**         | 140 chars   | 13 tags (20 chars each), materials, occasions    |
| **Google Shopping** | 150 chars | GTIN/MPN, product_type, structured attributes   |

No external AI APIs are used.  All listing generation is **template-based**,
applying channel-specific formatting rules, keyword injection, character
limit enforcement, and quality scoring.

---

## Features

- **Single Input, Multiple Outputs** -- Enter product details once,
  generate optimized listings for all channels simultaneously
- **Channel-Specific Rules** -- Each channel enforces its own title
  length, description format, keyword limits, and content structure
- **Keyword Optimization** -- Automatically injects relevant keywords
  per channel while respecting character limits
- **Quality Scoring** -- Every listing receives a 0-100 quality score
  based on title utilisation, description depth, keyword coverage, and
  content completeness
- **Side-by-Side Preview** -- Compare generated listings across
  channels in a visual preview grid
- **Character Count Enforcement** -- Real-time warnings when titles
  or descriptions exceed channel limits
- **Generation History** -- Track all generation jobs with status,
  timestamps, and error reporting
- **Bulk Product Import** -- Create multiple products at once via
  the bulk API endpoint
- **Seed Data** -- Ships with 10 sample products covering electronics,
  clothing, kitchen, toys, sports, and stationery

---

## Tech Stack

| Layer      | Technology                       |
|------------|----------------------------------|
| Backend    | FastAPI 0.109 + Uvicorn          |
| Frontend   | React-style SPA (vanilla JS)     |
| Database   | SQLite via SQLAlchemy 2.0        |
| Validation | Pydantic 2.5                     |
| Testing    | pytest + httpx TestClient        |
| CI/CD      | GitHub Actions                   |
| Container  | Docker + docker-compose          |

---

## Quick Start

### Prerequisites

- Python 3.11 or later
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/multichannel-listing.git
cd multichannel-listing

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running

```bash
uvicorn app:app --host 0.0.0.0 --port 8031 --reload
```

Open **http://localhost:8031** in your browser.

### Using start.sh

```bash
chmod +x start.sh
./start.sh
```

---

## API Reference

### Health

| Method | Endpoint       | Description           |
|--------|----------------|-----------------------|
| GET    | `/api/health`  | Service health status |

### Products

| Method | Endpoint                 | Description              |
|--------|--------------------------|--------------------------|
| POST   | `/api/products`          | Create a new product     |
| POST   | `/api/products/bulk`     | Create multiple products |
| GET    | `/api/products`          | List products            |
| GET    | `/api/products/{id}`     | Get product by ID        |
| DELETE | `/api/products/{id}`     | Delete product           |

### Generation

| Method | Endpoint                     | Description                          |
|--------|------------------------------|--------------------------------------|
| POST   | `/api/generate/{product_id}` | Generate listings (channels in body) |

**Query parameter:** `?channel=amazon` to generate for a single channel.

**Request body:**
```json
{
  "channels": ["amazon", "ebay", "shopify", "etsy", "google_shopping"]
}
```

### Listings

| Method | Endpoint                    | Description             |
|--------|-----------------------------|-------------------------|
| GET    | `/api/listings`             | List all listings       |
| GET    | `/api/listings/{id}`        | Get listing by ID       |
| GET    | `/api/listings/{id}/preview`| Get listing with rules  |
| DELETE | `/api/listings/{id}`        | Delete a listing        |

### Channels & Templates

| Method | Endpoint             | Description              |
|--------|----------------------|--------------------------|
| GET    | `/api/channels`      | List all channels        |
| GET    | `/api/channels/{slug}`| Channel detail + rules   |
| GET    | `/api/templates`     | List listing templates   |

### Stats & Jobs

| Method | Endpoint         | Description              |
|--------|------------------|--------------------------|
| GET    | `/api/stats`     | Dashboard statistics     |
| GET    | `/api/jobs`      | List generation jobs     |
| GET    | `/api/jobs/{id}` | Get job details          |

---

## Frontend Routes (SPA)

| Hash Route      | Page                                          |
|-----------------|-----------------------------------------------|
| `#/`            | Dashboard with stats and quick actions         |
| `#/products`    | Product list with search, add, delete          |
| `#/product/:id` | Product detail with listing history            |
| `#/generate`    | Channel selector, generation, preview grid     |
| `#/listings`    | All generated listings across channels         |

---

## Channel Rules Deep Dive

### Amazon

- **Title:** Brand + Name + Category + Keywords (up to 200 chars)
- **Bullets:** 5 bullets with ALL-CAPS headers (up to 500 chars each)
- **Backend Keywords:** Up to 249 bytes, excludes title/brand words
- **Description:** Plain text up to 2000 chars with A+ content structure

### eBay

- **Title:** Brand + Name + Keywords (up to 80 chars)
- **Description:** Full HTML with styled sections
- **Item Specifics:** Brand, Type, Material, Color, Size, Features
- **Subtitle:** Optional 55-character subtitle support

### Shopify

- **Product Title:** Brand + Name (up to 255 chars)
- **SEO Title:** Name + Brand + Category (up to 60 chars)
- **Meta Description:** Auto-generated with keyword injection (155 chars)
- **Handle:** URL-safe slug generation
- **Body HTML:** Structured with headings, lists, and keyword links
- **Tags:** Unlimited (practical max 250)

### Etsy

- **Title:** Name + Material + Keywords, pipe-separated (140 chars)
- **Tags:** Up to 13 tags, each max 20 characters
- **Description:** Warm, personal tone with unicode section headers
- **Materials:** Up to 13 material entries

### Google Shopping

- **Title:** Brand + Name + Color + Size (150 chars)
- **Description:** Factual, attribute-rich, no promotional language
- **Structured Data:** GTIN, MPN, product_type, availability, condition
- **Attributes:** Color, size, material, shipping weight

---

## Quality Scoring

Each listing receives a score from 0 to 100 based on four criteria:

| Criterion            | Max Points | Evaluation                                |
|----------------------|------------|-------------------------------------------|
| Title Utilisation    | 25         | Percentage of max chars used              |
| Description Depth    | 25         | Percentage of max chars used              |
| Keyword Coverage     | 25         | Fraction of keywords used in content      |
| Content Completeness | 25         | Presence of bullets, tags, meta fields    |

Warnings are generated for:
- Title or description exceeding channel limits
- Very short titles or descriptions
- Low keyword coverage
- Missing optional fields

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=. --cov-report=term-missing

# Run specific test file
pytest tests/test_channel_rules.py -v
```

---

## Docker

```bash
# Build and run
docker-compose up --build

# Or use Docker directly
docker build -t multichannel-listing .
docker run -p 8031:8031 multichannel-listing
```

---

## Project Structure

```
multichannel-listing/
├── app.py                        # FastAPI application entry point
├── config.py                     # Configuration and channel limits
├── requirements.txt              # Python dependencies
├── models/
│   ├── __init__.py
│   ├── database.py               # SQLAlchemy engine and session
│   └── schemas.py                # ORM models and Pydantic schemas
├── routes/
│   ├── __init__.py
│   ├── api.py                    # REST API endpoints
│   └── views.py                  # SPA HTML serving
├── services/
│   ├── __init__.py
│   ├── channel_rules.py          # Channel-specific rules and formatters
│   └── listing_engine.py         # Listing generation orchestration
├── frontend/
│   ├── index.html                # SPA shell
│   └── static/
│       ├── css/app.css           # Application styles
│       └── js/app.js             # SPA client logic
├── tests/
│   ├── conftest.py               # Shared fixtures
│   ├── test_api.py               # API endpoint tests
│   ├── test_models.py            # Database model tests
│   ├── test_services.py          # Listing engine tests
│   └── test_channel_rules.py     # Channel rules tests
├── seed_data/
│   └── data.json                 # 10 sample products
├── Dockerfile
├── docker-compose.yml
├── start.sh
├── LICENSE
├── .gitignore
└── .github/workflows/ci.yml
```

---

## Environment Variables

| Variable       | Default | Description                    |
|----------------|---------|--------------------------------|
| `MCL_PORT`     | 8031  | Server port                    |
| `MCL_DEBUG`    | false   | Enable debug mode              |
| `DATABASE_URL` | sqlite  | Database connection string     |

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License -- see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) for the modern Python web framework
- [SQLAlchemy](https://www.sqlalchemy.org/) for the ORM and database toolkit
- [Pydantic](https://docs.pydantic.dev/) for data validation
- Channel documentation from Amazon Seller Central, eBay, Shopify,
  Etsy, and Google Merchant Center
