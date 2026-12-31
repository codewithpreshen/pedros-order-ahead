"""Route for the collection board, on the TV at the counter."""

from fastapi import APIRouter

from app.dependencies import CurrentStore, Db
from app.schemas import BoardOut, StoreOut
from app.services.board import get_board

router = APIRouter(prefix="/api/stores/{slug}/board", tags=["board"])


@router.get("", response_model=BoardOut)
def show_board(store: CurrentStore, db: Db):
    preparing, ready = get_board(db, store)
    return BoardOut(
        store=StoreOut.model_validate(store), preparing=preparing, ready=ready
    )
