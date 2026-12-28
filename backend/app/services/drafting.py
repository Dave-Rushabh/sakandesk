"""Step 2 of the AI work: an agent loop that writes the reply.

The loop is the main idea of the course: send the conversation, run the tool that Claude
asks for, add the result, and repeat until the work is done.
"""

import json
import time
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Action, Draft, ReviewStatus, Staff, Ticket, TicketStatus, Urgency
from app.services import demo
from app.services.claude_client import (
    AIResponseError,
    check_before_call,
    get_client,
    record_run,
)
from app.services.history import record
from app.services.tools import TOOL_DEFINITIONS, Toolbox, ToolError

MAX_TURNS = 6  # A loop that calls a paid API always needs an upper limit.
REPLY_POLICY = (Path(__file__).parent.parent / "prompts" / "reply_policy.md").read_text("utf-8")


def is_simple(urgency: Urgency | None, needs_human: bool) -> bool:
    return urgency == Urgency.LOW and not needs_human


def choose_model(ticket: Ticket) -> str:
    """Routing: a cheap model for simple questions, the stronger one for everything else.

    Sorting has already read the message, so this is a plain `if` and costs nothing. When we aren't
    sure, for example because sorting failed, the stronger model answers.
    """
    settings = get_settings()
    simple = is_simple(ticket.urgency, ticket.needs_human)
    return settings.simple_draft_model if simple else settings.draft_model  # simple ? a : b


def run_agent(session: Session, ticket: Ticket, toolbox: Toolbox) -> None:
    model = choose_model(ticket)
    details = {
        "message": ticket.text,
        "category": ticket.category,
        "urgency": ticket.urgency,
        "needs_human": ticket.needs_human,
        "conversation": [{"from": x.author, "text": x.body} for x in ticket.messages[-20:]],
    }
    messages = [{"role": "user", "content": json.dumps(details, ensure_ascii=False)}]

    for _ in range(MAX_TURNS):  # like for (let i = 0; i < MAX_TURNS; i++)
        check_before_call(session, model)
        started = time.perf_counter()
        response = get_client().messages.create(
            model=model,
            max_tokens=4096,
            # Tools and policy are the same every time. cache_control lets Claude reuse them,
            # once they are longer than the model's minimum size for caching.
            system=[{"type": "text", "text": REPLY_POLICY, "cache_control": {"type": "ephemeral"}}],
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )
        record_run(
            session,
            ticket_id=ticket.id,
            purpose="draft",
            model=model,
            response=response,
            started=started,
        )
        if response.stop_reason != "tool_use":
            raise AIResponseError(f"Drafting stopped without a reply: {response.stop_reason}")

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            result = {"type": "tool_result", "tool_use_id": block.id}
            try:
                output = toolbox.run(block.name, block.input)
                result["content"] = json.dumps(output, ensure_ascii=False)
            except ToolError as error:
                # Tell Claude what went wrong so it can try again.
                result["content"] = str(error)
                result["is_error"] = True
            results.append(result)
        if toolbox.reply:
            return
        messages.append({"role": "user", "content": results})

    raise AIResponseError(f"No reply after {MAX_TURNS} turns")


def create_draft(session: Session, ticket: Ticket, staff: Staff | None = None) -> Draft:
    toolbox = Toolbox(session, ticket)
    if get_settings().demo_mode:
        demo.write_reply(ticket, toolbox)
    else:
        run_agent(session, ticket, toolbox)

    # A new draft replaces any older one that nobody has reviewed yet.
    for old in ticket.drafts:
        if old.status == ReviewStatus.PENDING:
            old.status = ReviewStatus.REJECTED

    body_en, body_ar = toolbox.reply
    draft = Draft(
        ticket=ticket,
        body_en=body_en,
        body_ar=body_ar,
        proposed_slot=toolbox.proposed_slot,
        steps=toolbox.steps,
    )
    ticket.status = TicketStatus.AWAITING_APPROVAL
    session.add(draft)
    record(session, Action.DRAFT_WRITTEN, staff=staff, ticket=ticket)
    session.commit()
    return draft
