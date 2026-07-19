from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from server.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables
    init_db()
    yield
    # Shutdown: cleanup if needed


def create_app() -> FastAPI:
    app = FastAPI(
        title="Anchor Social OS",
        description="Social media content engine for The Anchor Group",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    from server.routers import discovery, drafts, scheduler, health
    app.include_router(discovery.router, prefix="/api/discovery", tags=["discovery"])
    app.include_router(drafts.router, prefix="/api/drafts", tags=["drafts"])
    app.include_router(scheduler.router, prefix="/api/scheduled", tags=["scheduled"])
    app.include_router(health.router, prefix="/api", tags=["system"])

    # Serve frontend build if it exists
    dist_path = Path(__file__).parent.parent / "frontend" / "dist"
    if dist_path.exists():
        app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="frontend")

    return app
