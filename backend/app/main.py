"""Punto de entrada de la API del Amigo Secreto.

Para desarrollo:
    uvicorn app.main:app --reload

La documentación interactiva queda en http://localhost:8000/docs
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import admin, auth, imagenes, me, participants, wishlist

logging.basicConfig(level=logging.INFO)

# En desarrollo el frontend (Astro) corre en otro puerto: permitir CORS.
# Las cookies de sesión usan samesite=lax, suficiente para fetch desde el mismo site
# en producción (mismo dominio tras el proxy). En dev se permiten orígenes locales.
app = FastAPI(
    title="Amigo Secreto API",
    description="API para organizar un intercambio de regalos entre amigos 🎁",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4321",  # dev server de Astro
        "http://localhost:8000",
        settings.frontend_url,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(wishlist.router)
app.include_router(imagenes.router)
app.include_router(participants.router)
app.include_router(me.router)
app.include_router(admin.admin_auth)
app.include_router(admin.router)


@app.middleware("http")
async def api_sin_cache(request, call_next):
    """Las respuestas de la API nunca se cachean: el estado de la sesión
    y de las listas debe ser siempre fresco (evita menús/vistas viejas)."""
    response = await call_next(request)
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.on_event("startup")
def startup() -> None:    # Prototipo: crea las tablas si no existen. En producción usar Alembic.
    Base.metadata.create_all(engine)
    # Migración idempotente: columna revelada_at (clic individual del sorteo)
    from sqlalchemy import text

    try:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE assignments ADD COLUMN revealed_at TIMESTAMP"))
    except Exception:
        pass  # ya existe
    # Migración: presupuesto único (antes era mínimo/máximo)
    try:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE settings ADD COLUMN presupuesto FLOAT"))
            conn.execute(text("UPDATE settings SET presupuesto = budget_max WHERE presupuesto IS NULL"))
    except Exception:
        pass  # ya existe
    # Migración: interruptor del sorteo de nombres
    try:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE settings ADD COLUMN sorteo_habilitado INTEGER NOT NULL DEFAULT 0"))
    except Exception:
        pass  # ya existe


@app.get("/api/salud", tags=["meta"])
def salud():
    return {"estado": "ok", "sorteo": "pendiente de Navidad 🎄"}


@app.get("/health", tags=["meta"], include_in_schema=False)
def health():
    """Endpoint de health-check para monitores locales (dev/upertools)."""
    return {"status": "ok"}


@app.get("/v1/models", tags=["meta"], include_in_schema=False)
def modelos():
    """Lista de "modelos" estilo OpenAI para herramientas locales que la piden."""
    return {
        "object": "list",
        "data": [
            {
                "id": "amigo-secreto-v1",
                "object": "model",
                "created": 1765430400,
                "owned_by": "cartamayor",
            }
        ],
    }

