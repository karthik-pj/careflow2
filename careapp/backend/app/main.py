import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from .config import get_settings
from .database import SessionLocal, ensure_schemas_exist
from .routes import router
from .seed import seed_database


settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger("careapp")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_schemas_exist()
    if settings.auto_seed_on_startup:
        db: Session = SessionLocal()
        try:
            seed_database(db, overwrite_defaults=settings.seed_overwrite_defaults)
        finally:
            db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(router)


@app.middleware("http")
async def api_request_logger(request: Request, call_next):
    started_at = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = int((time.perf_counter() - started_at) * 1000)
    if request.url.path.startswith("/api"):
        logger.info("%s %s %s in %sms", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        return JSONResponse(status_code=exc.status_code, content=detail)
    return JSONResponse(status_code=exc.status_code, content={"message": str(detail)})


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server error", exc_info=exc)
    return JSONResponse(status_code=500, content={"message": "Internal server error"})


def frontend_dist() -> Path:
    return settings.frontend_dist_dir


@app.get("/", include_in_schema=False)
async def serve_root():
    index_file = frontend_dist() / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse(
        {
            "message": "CareApp backend is running. Build the frontend to serve the SPA from FastAPI."
        }
    )


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        return JSONResponse(status_code=404, content={"message": "Not Found"})
    dist_dir = frontend_dist()
    if dist_dir.exists():
        requested = dist_dir / full_path
        if full_path and requested.is_file():
            return FileResponse(requested)
        index_file = dist_dir / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
    return JSONResponse(status_code=404, content={"message": "Not Found"})


def run() -> None:
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.environment == "development",
    )


if __name__ == "__main__":
    run()
