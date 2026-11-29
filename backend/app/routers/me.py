"""Mi amigo asignado: revelación individual con clic y vista posterior.

El sorteo completo se genera en secreto con el PRIMER clic que reciba (o
cuando el admin lo lanza); cada participante al tocar "Sortear" solo
revela la asignación que ya le correspondía. Así ningún receptor se
repite, nadie se regala a sí mismo y el último de la fila también
tiene a alguien válido.
"""

from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..draw import get_assignment, run_draw
from ..models import Assignment, Player, utcnow
from ..schemas import ReceiverOut, WishlistItemOut
from ..security import get_current_player
from .participants import get_settings

router = APIRouter(prefix="/api", tags=["draw"])

# Un solo proceso: evita que dos clics simultáneos creen dos sorteos
_sorteo_lock = Lock()


@router.post("/sortear", response_model=ReceiverOut)
def sortear(db: Session = Depends(get_db), player: Player = Depends(get_current_player)):
    """Revela a quién le regalo yo. Si el sorteo no existe aún, se crea.

    Solo funciona con el interruptor del admin activado; si está apagado,
    el mensaje depende de en qué momento del evento estemos.
    """
    with _sorteo_lock:
        s = get_settings(db)
        assignment = get_assignment(db, player.id)

        if not s.sorteo_habilitado:
            if s.draw_done and assignment is not None:
                # Ya tiene asignación: mostrarla igual (cerrar no borra lo visto)
                pass
            elif s.draw_done:
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN,
                    "El sorteo está cerrado por ahora. "
                    "Si no pudiste participar, habla con Ernesto. 🙏",
                )
            else:
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN,
                    "🎄 El sorteo aún no comienza: espera el aviso de Ernesto "
                    "y mientras tanto arma tu lista de deseos.",
                )

        if not s.draw_done:
            player_ids = [p.id for p in db.query(Player).all()]
            try:
                run_draw(db, player_ids)
            except ValueError as exc:
                raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
            s.draw_done = True
            s.draw_done_at = utcnow()
            db.commit()
            assignment = get_assignment(db, player.id)
        elif assignment is None:
            # Llegó tarde: colarse en el sorteo sin romper nada
            candidatos = (
                db.query(Assignment)
                .join(Player, Player.id == Assignment.giver_id)
                .filter(Assignment.giver_id != player.id, Assignment.revealed_at.is_(None))
                .all()
            )
            if not candidatos:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    "Todos los participantes ya vieron su resultado; "
                    "pide a Ernesto deshacer y rehacer el sorteo",
                )
            elegido = candidatos[0]
            nuevo = Assignment(giver_id=player.id, receiver_id=elegido.receiver_id, revealed_at=utcnow())
            elegido.receiver_id = player.id
            db.add(nuevo)
            db.commit()
            assignment = get_assignment(db, player.id)

    if assignment.revealed_at is None:
        assignment.revealed_at = utcnow()
        db.commit()

    receiver = db.get(Player, assignment.receiver_id)
    return ReceiverOut(
        name=receiver.name,
        wishlist=[WishlistItemOut.model_validate(i) for i in receiver.wishlist],
    )


@router.get("/mi-amigo", response_model=ReceiverOut)
def mi_amigo(db: Session = Depends(get_db), player: Player = Depends(get_current_player)):
    """A quién le regalo yo, con su lista de deseos (tras haber sorteado)."""
    assignment = get_assignment(db, player.id)
    if not assignment or assignment.revealed_at is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Aún no has realizado tu sorteo",
        )
    receiver = db.get(Player, assignment.receiver_id)
    return ReceiverOut(
        name=receiver.name,
        wishlist=[WishlistItemOut.model_validate(i) for i in receiver.wishlist],
    )
