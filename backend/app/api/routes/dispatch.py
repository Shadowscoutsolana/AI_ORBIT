from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.integrations.linkedin.deeplink import profile_url
from app.models import User
from app.schemas.activity import ActivityRead, DispatchQueueItem
from app.services import dispatch
from app.services.suppression import SuppressedError

router = APIRouter(prefix="/dispatch", tags=["dispatch"])


@router.get("/queue", response_model=list[DispatchQueueItem])
def get_queue(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return [
        DispatchQueueItem(
            draft_id=d.id,
            founder_id=f.id,
            founder_name=f.name,
            linkedin_url=profile_url(f.linkedin_url),
            body=d.body,
            warnings=w,
        )
        for d, f, w in dispatch.queue(db)
    ]


@router.post("/{draft_id}/confirm", response_model=ActivityRead)
def confirm(
    draft_id: int,
    idempotency_key: str = Header(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return dispatch.confirm_human_assisted_send(
            db,
            draft_id=draft_id,
            actor_id=current_user.id,
            idempotency_key=idempotency_key,
        )
    except (dispatch.DispatchBlocked, SuppressedError) as e:
        raise HTTPException(409, str(e))