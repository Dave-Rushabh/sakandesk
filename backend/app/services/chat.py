"""The chat between a tenant and the team.

Rules:
- What the AI writes needs a manager. What a person writes themselves is sent directly.
- A new message from the tenant makes an unsent draft outdated, so it is put aside.
"""

import logging

from anthropic import APIError
from sqlalchemy.orm import Session

from app.models import (
    Action,
    Author,
    Draft,
    Language,
    Message,
    ReviewStatus,
    Staff,
    Ticket,
    TicketStatus,
    Urgency,
)
from app.services.claude_client import AIResponseError, BudgetExceededError
from app.services.history import record
from app.services.triage import triage_text

logger = logging.getLogger(__name__)
MOST_URGENT_FIRST = list(Urgency)


def put_drafts_aside(ticket: Ticket) -> None:
    for draft in ticket.drafts:
        if draft.status == ReviewStatus.PENDING:
            draft.status = ReviewStatus.REJECTED


def send_to_tenant(session: Session, ticket: Ticket, body: str, staff: Staff) -> None:
    """Add a message from the team. The caller commits."""
    session.add(Message(ticket_id=ticket.id, author=Author.TEAM, staff_id=staff.id, body=body))
    ticket.status = TicketStatus.APPROVED
    ticket.has_new_message = False
    ticket.solved_at = None
    record(session, Action.MESSAGE_SENT, staff=staff, ticket=ticket)


def receive_from_tenant(session: Session, ticket: Ticket, body: str) -> None:
    session.add(Message(ticket_id=ticket.id, author=Author.TENANT, body=body))
    put_drafts_aside(ticket)
    if ticket.status != TicketStatus.NEW:
        ticket.status = TicketStatus.TRIAGED
    ticket.has_new_message = True
    ticket.solved_at = None
    record(session, Action.MESSAGE_RECEIVED, ticket=ticket)


def raise_urgency_if_needed(session: Session, ticket: Ticket, body: str) -> None:
    """ "Now there are sparks" must move a normal request up. The AI may never move one down."""
    try:
        result = triage_text(session, body, ticket_id=ticket.id)
    except APIError, AIResponseError, BudgetExceededError:
        # Nobody has checked this message, and it could say "sparks". Ask a person to read it.
        logger.exception("Could not check a follow-up message on ticket %s", ticket.id)
        ticket.needs_human = True
        session.commit()
        return
    # "I want a refund" isn't urgent, but it does need a person.
    ticket.needs_human = ticket.needs_human or result.needs_human
    before = ticket.urgency or Urgency.LOW
    if MOST_URGENT_FIRST.index(result.urgency) < MOST_URGENT_FIRST.index(before):
        ticket.urgency = result.urgency
        record(session, Action.REQUEST_SORTED, ticket=ticket, urgency=result.urgency)
    session.commit()


def text_to_send(draft: Draft) -> str:
    return draft.body_ar if draft.ticket.reply_language == Language.AR else draft.body_en
