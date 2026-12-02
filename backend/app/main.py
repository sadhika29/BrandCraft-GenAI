import io
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.database import engine, Base, SessionLocal, get_db
from app.config import UPLOADS_DIR
from app.models import User, GeneratedLogo
from app.auth import get_password_hash

from app.api import (
    auth_router,
    generator_router,
    logo_router,
    content_router,
    sentiment_router,
    assistant_router
)

logger = logging.getLogger(__name__)

# ============================================================
# DIRECTORIES
# ============================================================

# backend/
BACKEND_PATH = Path(__file__).resolve().parent.parent

# backend/uploads/
UPLOADS_PATH = Path(UPLOADS_DIR)

# frontend/
FRONTEND_PATH = BACKEND_PATH.parent / "frontend"

# Make sure uploads directory exists
UPLOADS_PATH.mkdir(parents=True, exist_ok=True)


# ============================================================
# DATABASE & DEMO SEED
# ============================================================

Base.metadata.create_all(bind=engine)


def ensure_demo_user():
    """Ensure a ready-to-use demo account exists for quick exploration."""
    db = SessionLocal()
    try:
        demo_email = "demo@brandcraft.ai"
        existing = db.query(User).filter(User.email == demo_email).first()
        if not existing:
            demo_user = User(
                name="Demo Creator",
                email=demo_email,
                hashed_password=get_password_hash("Demo@1234"),
                is_active=True,
                verification_token=None,
            )
            db.add(demo_user)
            db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning(f"Could not seed demo user: {exc}")
    finally:
        db.close()


ensure_demo_user()


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="BrandCraft AI API",
    description="Backend API for BrandCraft Generative AI Branding Automation System",
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# API ROUTERS
# ============================================================

app.include_router(auth_router.router)
app.include_router(generator_router.router)
app.include_router(logo_router.router)
app.include_router(content_router.router)
app.include_router(sentiment_router.router)
app.include_router(assistant_router.router)


# ============================================================
# LOGO FILE SERVING (WITH EPHEMERAL-DISK FALLBACK)
# ============================================================

def _serve_upload(filename: str, db: Session):
    safe_name = Path(filename).name
    if not safe_name or safe_name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = UPLOADS_PATH / safe_name
    if file_path.exists() and file_path.is_file():
        return FileResponse(str(file_path), media_type="image/png")

    # Regenerate on the fly if DB record exists (handles ephemeral container restarts)
    logo = (
        db.query(GeneratedLogo)
        .filter(GeneratedLogo.file_path.endswith(f"/{safe_name}"))
        .first()
    )
    if not logo:
        raise HTTPException(status_code=404, detail="Logo file not found")

    img = logo_router.draw_procedural_logo(
        logo.brand_name,
        logo.logo_type,
        logo.style,
        logo.colors,
        logo.logo_type,
        logo.id,
    )
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    img_bytes = buf.getvalue()

    try:
        UPLOADS_PATH.mkdir(parents=True, exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(img_bytes)
    except Exception:
        pass

    return StreamingResponse(io.BytesIO(img_bytes), media_type="image/png")


@app.get("/backend/uploads/{filename}")
def serve_backend_upload(filename: str, db: Session = Depends(get_db)):
    return _serve_upload(filename, db)


@app.get("/uploads/{filename}")
def serve_public_upload(filename: str, db: Session = Depends(get_db)):
    return _serve_upload(filename, db)


# ============================================================
# FRONTEND
# ============================================================

@app.get("/")
def read_root():
    index_file = FRONTEND_PATH / "index.html"

    if index_file.exists():
        return FileResponse(
            str(index_file),
            headers={"Cache-Control": "no-cache"}
        )

    return {
        "message": "BrandCraft API is online. Frontend files not found."
    }


@app.get("/styles.css")
def get_css():
    css_file = FRONTEND_PATH / "styles.css"

    if css_file.exists():
        return FileResponse(
            str(css_file),
            media_type="text/css",
            headers={"Cache-Control": "no-cache"}
        )

    raise HTTPException(status_code=404, detail="CSS not found")


@app.get("/app.js")
def get_js():
    js_file = FRONTEND_PATH / "app.js"

    if js_file.exists():
        return FileResponse(
            str(js_file),
            media_type="application/javascript",
            headers={"Cache-Control": "no-cache"}
        )

    raise HTTPException(status_code=404, detail="JS not found")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<circle cx="32" cy="32" r="30" fill="#C9758A"/>'
        '<text x="32" y="42" font-family="Georgia,serif" font-size="28" '
        'font-weight="bold" text-anchor="middle" fill="#FFFFFF">BC</text>'
        '</svg>'
    )
    return Response(content=svg, media_type="image/svg+xml")


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "uploads_directory": str(UPLOADS_PATH),
        "uploads_exists": UPLOADS_PATH.exists(),
        "frontend_exists": FRONTEND_PATH.exists()
    }
