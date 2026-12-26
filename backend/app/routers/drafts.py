"""A person edits, approves or rejects what the AI wrote. Nothing is sent or booked before this."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db import SessionDep
from app.models import Action, Draft, Language, ReviewStatus, TechnicianSlot, TicketStatus, utc_now
from app.schemas import MessageText, TicketDetailOut
from app.security import RequestHandler, Reviewer
from app.services.chat import send_to_tenant, text_to_send
from app.services.history import record

router = APIRouter(prefix="/api/drafts", tags=["drafts"])


def claim_pending_draft(session: Session, draft_id: int, new_status: ReviewStatus) -> Draft:
    """Change pending -> new_status in one step, so two clicks can't both succeed."""
    changed = session.execute(
        update(Draft)
        .where(Draft.id == draft_id, Draft.status == ReviewStatus.PENDING)
        .values(status=new_status)
    )
    draft = session.get(Draft, draft_id)
    if draft is None:
        raise HTTPException(404, "Draft not found")
    if changed.rowcount == 0:
        raise HTTPException(409, "This draft was already reviewed")
    return draft


@router.patch("/{draft_id}")
def edit_draft(
    draft_id: int, body: MessageText, session: SessionDep, staff: RequestHandler
) -> TicketDetailOut:
    """Change the text that will be sent. The other language stays as the AI wrote it."""
    draft = session.get(Draft, draft_id)
    if draft is None:
        raise HTTPException(404, "Draft not found")
    column = "body_ar" if draft.ticket.reply_language == Language.AR else "body_en"
    changed = session.execute(
        update(Draft)
        .where(Draft.id == draft_id, Draft.status == ReviewStatus.PENDING)
        .values({column: body.body, "edited": True})
    )
    if changed.rowcount == 0:
        raise HTTPException(409, "This draft was already reviewed")
    record(session, Action.DRAFT_EDITED, staff=staff, ticket=draft.ticket)
    session.commit()
    session.refresh(draft)
    return draft.ticket


@router.post("/{draft_id}/approve")
def approve_draft(draft_id: int, session: SessionDep, staff: Reviewer) -> TicketDetailOut:
    draft = claim_pending_draft(session, draft_id, ReviewStatus.APPROVED)
    if draft.proposed_slot_id:
        booked = session.execute(
            update(TechnicianSlot)
            .where(
                TechnicianSlot.id == draft.proposed_slot_id,
                TechnicianSlot.is_booked.is_(False),
                TechnicianSlot.starts_at > utc_now(),
            )
            .values(is_booked=True)
        )
        if booked.rowcount == 0:
            session.rollback()  # Undo the approval too: both happen, or neither.
            raise HTTPException(409, "That visit time is no longer free. Write a new reply.")
    record(session, Action.DRAFT_APPROVED, staff=staff, ticket=draft.ticket)
    send_to_tenant(session, draft.ticket, text_to_send(draft), staff)
    session.commit()
    session.refresh(draft.ticket)
    return draft.ticket


@router.post("/{draft_id}/reject")
def reject_draft(draft_id: int, session: SessionDep, staff: Reviewer) -> TicketDetailOut:
    draft = claim_pending_draft(session, draft_id, ReviewStatus.REJECTED)
    draft.ticket.status = TicketStatus.TRIAGED
    record(session, Action.DRAFT_REJECTED, staff=staff, ticket=draft.ticket)
    session.commit()
    return draft.ticket
