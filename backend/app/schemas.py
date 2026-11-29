"""Esquemas Pydantic de entrada/salida de la API."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

# ---------- Auth ----------


class CodeRequest(BaseModel):
    email: EmailStr
    # Solo para registrarse por primera vez (el correo aún no existe):
    name: str = Field(default="", max_length=120)
    invite_code: str = Field(default="", max_length=50)


class CodeVerify(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class MeOut(BaseModel):
    id: int
    email: str
    name: str
    is_admin: bool


# ---------- Lista de deseos ----------


class WishlistItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    notes: str = ""
    price_hint: str = Field(default="", max_length=50)
    image_url: str = ""
    amazon_url: str = ""


class WishlistItemOut(BaseModel):
    id: int
    name: str
    notes: str
    price_hint: str
    image_url: str
    amazon_url: str
    asin: str

    model_config = {"from_attributes": True}


class EnrichRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


class EnrichOut(BaseModel):
    name: str = ""
    image_url: str = ""
    asin: str = ""


# ---------- Participantes ----------


class ParticipantOut(BaseModel):
    id: int
    name: str
    confirmed: bool  # tiene regalos en su wishlist
    revelado: bool  # ya hizo su sorteo y sabe a quién le regala

    model_config = {"from_attributes": True}


class SettingsOut(BaseModel):
    presupuesto: float | None
    event_date: str
    draw_done: bool
    # Cuántos ya vieron su amigo secreto, de cuántos participantes hay
    revelados: int
    total: int
    # ¿Está abierto el sorteo de nombres?
    sorteo_habilitado: bool


class AdminSettingsOut(SettingsOut):
    """Lo que ve el admin: incluye el código de invitación."""

    invite_code: str


# ---------- Amigo asignado ----------


class ReceiverOut(BaseModel):
    name: str
    wishlist: list[WishlistItemOut]


# ---------- Admin ----------


class AdminLogin(BaseModel):
    password: str


class PlayerIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)


class PlayerUpdate(BaseModel):
    name: str | None = None


class PlayerOut(PlayerIn):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class SettingsIn(BaseModel):
    presupuesto: float | None = Field(default=None, ge=0)
    event_date: str = ""
    sorteo_habilitado: bool = False


class DrawResultOut(BaseModel):
    ok: bool
    total: int
