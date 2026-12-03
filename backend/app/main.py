"""
Reconcile: AI-Based Invoice Reconciliation System
Main FastAPI Application Entrypoint.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os

from .db.database import engine, Base, SessionLocal
from .db.models import SystemSettings, Invoice
from .routers import documents, reconciliation, dashboard, audit, settings, evaluation
from .routers.evaluation import seed_demo_data

FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables
    Base.metadata.create_all(bind=engine)
    
    # Auto-seed initial demo dataset if database has no invoices
    db = SessionLocal()
    try:
        inv_count = db.query(Invoice).count()
        if inv_count == 0:
            print("[Reconcile] Seeding initial demonstrative AP dataset...")
            seed_demo_data(db)
            print("[Reconcile] Initial dataset seeded successfully.")
    except Exception as e:
        print(f"[Reconcile] Startup check notice: {e}")
    finally:
        db.close()
    
    yield


app = FastAPI(
    title="Reconcile API",
    description="AI-Based Invoice Reconciliation & Three-Way Matching System",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(documents.router)
app.include_router(reconciliation.router)
app.include_router(dashboard.router)
app.include_router(audit.router)
app.include_router(settings.router)
app.include_router(evaluation.router)


@app.get("/api/health")
def health_check():
    return {
        "system": "Reconcile: AI-Based Invoice Reconciliation System",
        "status": "operational",
        "currency_standard": "Whole Paise (Integer)",
        "tolerance_default": "1% or Rs. 10"
    }


# Mount built React frontend static assets if dist exists
if os.path.exists(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        # Don't intercept API routes
        if full_path.startswith("api/") or full_path.startswith("docs") or full_path.startswith("openapi.json"):
            return None
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
