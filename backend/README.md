# SNIP — URL Shortener

A full-stack URL shortener built with **FastAPI**, **PostgreSQL**, and a pure HTML/JS frontend.

## Architecture

```
┌──────────────┐      HTTP       ┌──────────────────┐      SQLAlchemy      ┌─────────────┐
│   Frontend   │ ─────────────► │  FastAPI Backend  │ ───────────────────► │  PostgreSQL  │
│  (HTML/JS)   │                │   (Python 3.12)   │                      │   Database   │
└──────────────┘                └──────────────────┘                      └─────────────┘
   Port 3000                          Port 8000                               Port 5432
```

## Project Structure

```
url-shortener/
├── backend/
│   ├── main.py           # FastAPI app — routes, models, DB logic
│   ├── requirements.txt  # Python dependencies
│   └── Dockerfile
├── frontend/
│   └── index.html        # Single-page UI (no framework needed)
└── docker-compose.yml    # One-command startup
```

## Quick Start (Docker — recommended)

```bash
docker-compose up --build
```

Then open **http://localhost:3000** in your browser.

---

## Manual Setup (without Docker)

### 1. PostgreSQL

```bash
# Create DB
psql -U postgres -c "CREATE DATABASE urlshortener;"
```

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set env vars (or create a .env file)
export DATABASE_URL=postgresql://postgres:password@localhost:5432/urlshortener
export BASE_URL=http://localhost:8000

uvicorn main:app --reload --port 8000
```

### 3. Frontend

Serve the `frontend/` folder with any static server:

```bash
# Python
cd frontend && python -m http.server 3000

# Or just open frontend/index.html directly in your browser
```

---

## API Endpoints

| Method | Path             | Description                     |
|--------|------------------|---------------------------------|
| POST   | `/shorten`       | Create a short URL              |
| GET    | `/r/{code}`      | Redirect to original URL        |
| GET    | `/stats/{code}`  | Get click stats for a short URL |
| GET    | `/recent`        | List recent short URLs          |
| GET    | `/health`        | Health check                    |

### POST `/shorten`

```json
{
  "url": "https://example.com/very/long/path",
  "custom_code": "my-link"   // optional
}
```

Response:
```json
{
  "short_code": "my-link",
  "short_url": "http://localhost:8000/r/my-link",
  "original_url": "https://example.com/very/long/path",
  "clicks": 0,
  "created_at": "2026-05-06T10:00:00"
}
```

---

## Features

- ✂ Shorten any URL to a 6-character code
- 🏷 Custom aliases
- 📊 Click tracking per link
- 🕐 Recent links sidebar (auto-refreshes every 15s)
- 🔍 Stats lookup by code
- ✅ Automatic `https://` prefix if missing
- 🐘 PostgreSQL for persistence
- 🚀 FastAPI with async-ready SQLAlchemy
