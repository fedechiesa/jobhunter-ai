from ipaddress import ip_address

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.api import applications, cv, discovery, health, jobs, operations, preparation, profile
from app.core.config import ROOT, Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or get_settings()
    application = FastAPI(title="JobHunter AI", version="0.1.0")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "If-Match"],
    )

    @application.middleware("http")
    async def local_access(request: Request, call_next):
        try:
            local = request.client is not None and ip_address(request.client.host).is_loopback
        except ValueError:
            local = False
        origin = request.headers.get("origin")
        if (
            not local
            or request.url.hostname not in {"127.0.0.1", "localhost", "::1", "[::1]"}
            or (origin and origin not in config.cors_origins and request.method != "OPTIONS")
        ):
            return JSONResponse(status_code=403, content={"detail": "Local access only"})
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @application.exception_handler(SQLAlchemyError)
    async def database_error(_request: Request, _error: SQLAlchemyError) -> JSONResponse:
        # Avoid returning connection strings, SQL statements or submitted data.
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    application.include_router(health.router)
    application.include_router(jobs.router)
    application.include_router(profile.router)
    application.include_router(discovery.router)
    application.include_router(applications.router)
    application.include_router(cv.router)
    application.include_router(preparation.router)
    application.include_router(operations.router)
    if config.serve_frontend:
        distribution = ROOT / "frontend" / "dist"
        if not (distribution / "index.html").is_file():
            raise RuntimeError("Build the frontend before starting the Windows application")
        application.mount("/assets", StaticFiles(directory=distribution / "assets"), name="assets")

        @application.get("/", include_in_schema=False)
        def dashboard_page():
            return FileResponse(distribution / "index.html")

    return application
