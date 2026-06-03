from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer, DateTime, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import string
import random
import os
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime

#same code here
# ── Database setup ──────────────────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/urlshortener"
)

engine = create_engine(DATABASE_URL)          
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ── Model ────────────────────────────────────────────────────────────────────
class URL(Base):
    __tablename__ = "urls"

    id = Column(Integer, primary_key=True, index=True)
    original_url = Column(String, nullable=False)
    short_code = Column(String, unique=True, index=True, nullable=False)
    clicks = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


# ── Schemas ──────────────────────────────────────────────────────────────────
class ShortenRequest(BaseModel):
    url: str
    custom_code: str | None = None


class URLResponse(BaseModel):
    short_code: str
    short_url: str
    original_url: str
    clicks: int
    created_at: datetime

    class Config:
        from_attributes = True


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="URL Shortener API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")


# ── Helpers ──────────────────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def generate_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=length))


# ── Routes ───────────────────────────────────────────────────────────────────
@app.post("/shorten", response_model=URLResponse)
def shorten_url(payload: ShortenRequest, db: Session = Depends(get_db)):
    print("DEBUG: enter shorten_url", payload)
    try:
        # Validate URL
        url = payload.url.strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        # Determine short code
        code = payload.custom_code.strip() if payload.custom_code else None

        if code:
            try:
                existing = db.query(URL).filter(URL.short_code == code).first()
                if existing:
                    raise HTTPException(status_code=409, detail="Custom code already taken")
            except HTTPException:
                raise  # Re-raise HTTP exceptions as-is
            except Exception as e:
                print(f"[DB ERROR] Checking custom code failed: {type(e).__name__}: {e}")
                raise HTTPException(status_code=500, detail="Database error while checking custom code")
        else:
            try:
                for _ in range(10):
                    code = generate_code()
                    if not db.query(URL).filter(URL.short_code == code).first():
                        break
                else:
                    raise HTTPException(status_code=500, detail="Could not generate unique code")
            except HTTPException:
                raise
            except Exception as e:
                print(f"[DB ERROR] Code uniqueness check failed: {type(e).__name__}: {e}")
                raise HTTPException(status_code=500, detail="Database error during code generation")

        try:
            record = URL(original_url=url, short_code=code)
            db.add(record)
            db.commit()
            db.refresh(record)
        except Exception as e:
            db.rollback()  # Important: undo partial write
            print(f"[DB ERROR] Saving URL record failed: {type(e).__name__}: {e}")
            raise HTTPException(status_code=500, detail="Failed to save URL to database")

        try:
            return URLResponse(
                short_code=record.short_code,
                short_url=f"{BASE_URL}/r/{record.short_code}",
                original_url=record.original_url,
                clicks=record.clicks,
                created_at=record.created_at,
            )
        except Exception as e:
            print(f"[RESPONSE ERROR] Building response failed: {type(e).__name__}: {e}")
            raise HTTPException(status_code=500, detail="Failed to build response")

    except HTTPException:
        raise  # Always let FastAPI handle HTTP exceptions normally
    except Exception as e:
        print(f"[UNEXPECTED ERROR] {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.get("/r/{code}")
def redirect(code: str, db: Session = Depends(get_db)):
    print("DEBUG: enter redirect", code)
    record = db.query(URL).filter(URL.short_code == code).first()
    if not record:
        raise HTTPException(status_code=404, detail="Short URL not found")
    record.clicks += 1
    db.commit()
    return RedirectResponse(url=record.original_url, status_code=302)


@app.get("/stats/{code}", response_model=URLResponse)
def get_stats(code: str, db: Session = Depends(get_db)):
    print("DEBUG: enter get_stats", code)
    record = db.query(URL).filter(URL.short_code == code).first()
    if not record:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return URLResponse(
        short_code=record.short_code,
        short_url=f"{BASE_URL}/r/{record.short_code}",
        original_url=record.original_url,
        clicks=record.clicks,
        created_at=record.created_at,
    )


@app.get("/recent", response_model=list[URLResponse])
def recent_urls(limit: int = 10, db: Session = Depends(get_db)):
    print("DEBUG: enter recent_urls", limit)
    records = db.query(URL).order_by(URL.created_at.desc()).limit(limit).all()
    return [
        URLResponse(
            short_code=r.short_code,
            short_url=f"{BASE_URL}/r/{r.short_code}",
            original_url=r.original_url,
            clicks=r.clicks,
            created_at=r.created_at,
        )
        for r in records
    ]


@app.get("/health")
def health():
    print("DEBUG: enter health")
    return {"status": "ok"}
