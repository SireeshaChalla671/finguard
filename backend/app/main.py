from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.gateway import router as gateway_router
from app.api.v1.webhooks import router as webhooks_router
from app.api.v1.refunds import router as refunds_router
from app.api.v1.demo import router as demo_router
from app.core.exceptions import FinGuardException

app = FastAPI(
    title="FinGuard — AI Financial Agent Safety Gateway",
    version="0.1.0",
    description="Security gateway between AI agent and financial APIs"
)

# Enable CORS for local UI development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(FinGuardException)
async def finguard_exception_handler(request: Request, exc: FinGuardException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message}
    )

# Health endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}

# Mount v1 API Routers
app.include_router(gateway_router, prefix="/api/v1")
app.include_router(webhooks_router, prefix="/api/v1")
app.include_router(refunds_router, prefix="/api/v1")
app.include_router(demo_router, prefix="/api/v1")

# Static frontend serving if built
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "health":
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        file_path = frontend_dist / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(frontend_dist / "index.html")

