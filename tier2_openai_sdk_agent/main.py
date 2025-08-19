"""This module contains the main function as an entry point fot the FASTAPI application.
   It initializes routes, middleware, error handlers, and the database connection."""

import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from shared.config import config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging

ALLOWED_ORIGINS = config.ALLOWED_ORIGINS.split(",") if hasattr(config, 'ALLOWED_ORIGINS') else ["*"]
TRUSTED_HOSTS = config.TRUSTED_HOSTS.split(",") if hasattr(config, 'TRUSTED_HOSTS') else ["*"]
DEBUG = config.DEBUG

app = FastAPI(debug=DEBUG)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted Host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=TRUSTED_HOSTS
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")

# Global error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )

# Import and include API routes
try:
    from app.api.routes import router as api_router
    app.include_router(api_router)
except ImportError:
    logger.warning("API router not found. Skipping route inclusion.")

@app.get("/health")
async def health_check():
    return {"status": "ok"}
