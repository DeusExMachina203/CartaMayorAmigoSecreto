"""Participantes visibles y configuración pública del evento."""

import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Assignment, Player, Setting
from ..schemas import ParticipantOut, ReceiverOut, SettingsOut, WishlistItemOut
from ..security import get_current_player

router = APIRouter(prefix="/api/participantes", tags=["participants"])


def generar_codigo_invitacion() -> str:
    """Código corto pero difícil de adivinar, pensado para compartirse en un enlace."""
    return secrets.token_urlsafe(9)  # ~12 caracteres amigables


def get_settings(db: Session) -> Setting:
    row = db.get(Setting, 1)
    if not row:
        row = Setting(id=1, invite_code=generar_codigo_invitacion())
        db.add(row)
        db.commit()
        db.refresh(row)
    elif not row.invite_code:
        row.invite_code = generar_codigo_invitacion()
        db.commit()
        db.refresh(row)
    return row


@router.get("", response_model=list[ParticipantOut])
def listar(db: Session = Depends(get_db)):
    """Lista de participantes confirmados (sin datos sensibles).

    'confirmed' = ya entró al menos una vez (ya tiene lista de deseos creada
    o marcado por el admin). Las asignaciones nunca se exponen aquí.
    """
    players = db.query(Player).order_by(Player.name).all()
    asignaciones = {a.giver_id: a.revealed_at is not None for a in db.query(Assignment).all()}
    return [
        ParticipantOut(
            id=p.id,
            name=p.name,
            confirmed=any(True for _ in p.wishlist),
            revelado=asignaciones.get(p.id, False),
        )
        for p in players
    ]


def armar_config(db: Session, s: Setting) -> SettingsOut:
    """Config con los conteos de la ruleta: cuántos ya vieron su amigo."""
    total = db.query(func.count(Player.id)).scalar() or 0
    revelados = (
        db.query(func.count(Assignment.id)).filter(Assignment.revealed_at.is_not(None)).scalar() or 0
    )
    return SettingsOut(
        presupuesto=s.presupuesto,
        event_date=s.event_date,
        draw_done=s.draw_done,
        revelados=revelados,
        total=total,
        sorteo_habilitado=s.sorteo_habilitado,
    )


@router.get("/{player_id}/lista", response_model=ReceiverOut)
def lista_de_participante(
    player_id: int,
    db: Session = Depends(get_db),
    jugador: Player = Depends(get_current_player),
):
    """La lista de deseos de cualquier participante (requiere sesión iniciada)."""
    p = db.get(Player, player_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Participante no encontrado")
    return ReceiverOut(
        name=p.name,
        wishlist=[WishlistItemOut.model_validate(i) for i in p.wishlist],
    )


@router.get("/config", response_model=SettingsOut)
def config(db: Session = Depends(get_db)):
    """Presupuesto, fecha y estado del sorteo, visibles para todos."""
    s = get_settings(db)
    return armar_config(db, s)
