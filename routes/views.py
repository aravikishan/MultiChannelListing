"""View routes -- serves the SPA entry point."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["views"])


@router.get("/")
async def index():
    """Serve the SPA shell."""
    return FileResponse("frontend/index.html")
