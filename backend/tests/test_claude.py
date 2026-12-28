"""Tests for the Claude code that never call Claude: a fake client gives scripted answers."""

from types import SimpleNamespace

import pytest

from app.models import AIRun, Category, Language, Ticket, Urgency
from app.schemas import TriageResult
from app.services import chat, drafting, triage
from app.services.claude_client import AIResponseError, calculate_cost
from app.services.tools import Toolbox, ToolError

USAGE = SimpleNamespace(
    input_tokens=1000,
    output_tokens=200,
    cache_creation_input_tokens=0,
    cache_read_input_tokens=None,
)


def tool_call(name, **arguments):
    block = SimpleNamespace(type="tool_use", id=f"id_{name}", name=name, input=arguments)
    return SimpleNamespace(content=[block], stop_reason="tool_use", usage=USAGE)


def stopped(reason):
    return SimpleNamespace(content=[], stop_reason=reason, usage=USAGE, parsed_output=None)


class FakeClaude:
    """Gives the prepared answers in order and remembers what it was sent."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []
        self.messages = self  # so that client.messages.create(...) works

    def create(self, **request):
        self.requests.append({**request, "messages": list(request["messages"])})
        return self.answers.pop(0)

    parse = create


def use(monkeypatch, module, fake):
    monkeypatch.setattr(module, "get_client", lambda: fake)
    return fake


def test_cost_for_one_call():
    assert calculate_cost("claude-haiku-5-5", 2000, 500) == pytest.approx(0.00045)


def test_triage_returns_the_checked_object(session, with_api_key, monkeypatch):
    expected = TriageResult(
        category=Category.PLUMBING, urgency=Urgency.LOW, language=Language.EN,
        summary_en="Tap drips.", summary_ar="الصنبور يقطر.", needs_human=False,
    )  # fmt: skip
    answer = SimpleNamespace(stop_reason="end_turn", usage=USAGE, parsed_output=expected)
    use(monkeypatch, triage, FakeClaude(answer))
    assert triage.triage_text(session, "The tap drips") == expected
    assert session.query(AIRun).one().purpose == "triage"


@pytest.mark.parametrize("reason", ["max_tokens", "refusal", "schema_enforcement_failed"])
def test_unfinished_triage_is_an_error(session, with_api_key, monkeypatch, reason):
    use(monkeypatch, triage, FakeClaude(stopped(reason)))
    with pytest.raises(AIResponseError):
        triage.triage_text(session, "The tap drips")


def test_cut_off_answer_is_an_error(session, with_api_key, monkeypatch):
    class CutOff:
        messages = SimpleNamespace(
            parse=lambda **_: TriageResult.model_validate_json('{"category": "plumb')
        )

    use(monkeypatch, triage, CutOff())
    with pytest.raises(AIResponseError):
        triage.triage_text(session, "The tap drips")


def test_ticket_is_kept_when_triage_fails(client, session, with_api_key, monkeypatch):
    use(monkeypatch, triage, FakeClaude(stopped("refusal")))
    unit_id = session.query(Ticket).first().unit_id
    response = client.post("/api/tickets", json={"unit_id": unit_id, "text": "The tap drips"})
    assert (response.status_code, response.json()["status"]) == (201, "new")


def test_agent_loop_recovers_from_a_bad_slot(session, with_api_key, monkeypatch):
    ticket = session.query(Ticket).first()
    slot = Toolbox(session, ticket).find_free_slots("cooling")[0]
    fake = use(
        monkeypatch,
        drafting,
        FakeClaude(
            tool_call("get_tenant_and_lease"),
            tool_call("propose_visit", slot_id=99999),
            tool_call("propose_visit", slot_id=slot["slot_id"]),
            tool_call("submit_reply", body_en="Hello", body_ar="مرحباً"),
        ),
    )
    draft = drafting.create_draft(session, ticket)
    assert (draft.body_en, draft.proposed_slot_id) == ("Hello", slot["slot_id"])
    assert fake.requests[2]["messages"][-1]["content"][0]["is_error"] is True
    assert session.query(AIRun).count() == 4


def test_agent_loop_has_a_limit(session, with_api_key, monkeypatch):
    answers = [tool_call("get_tenant_and_lease") for _ in range(20)]
    fake = use(monkeypatch, drafting, FakeClaude(*answers))
    with pytest.raises(AIResponseError):
        drafting.create_draft(session, session.query(Ticket).first())
    assert len(fake.requests) == drafting.MAX_TURNS


def test_budget_stops_new_calls(client, session, with_api_key, monkeypatch):
    fake = use(monkeypatch, drafting, FakeClaude())
    session.add(
        AIRun(purpose="draft", model="claude-sonnet-5-6", input_tokens=0, output_tokens=0,
              cache_read_tokens=0, cache_write_tokens=0, cost_usd=5, latency_ms=0)
    )  # fmt: skip
    session.commit()
    ticket = session.query(Ticket).first()
    assert client.get("/api/auth/me").json()["ai_limit_reached"] is True
    assert client.post(f"/api/tickets/{ticket.id}/draft").status_code == 429
    assert fake.requests == []


def test_claude_cannot_choose_the_tenant(session):
    toolbox = Toolbox(session, session.query(Ticket).first())
    with pytest.raises(ToolError):
        toolbox.run("get_tenant_and_lease", {"tenant_id": 2})


# ---- Routing: which model writes the reply ----


@pytest.mark.parametrize(
    ("urgency", "needs_human", "model"),
    [
        (Urgency.LOW, False, "claude-haiku-5-5"),
        (Urgency.LOW, True, "claude-sonnet-5-6"),  # A refund isn't urgent, but it isn't simple.
        (Urgency.NORMAL, False, "claude-sonnet-5-6"),
        (Urgency.EMERGENCY, True, "claude-sonnet-5-6"),
        (None, False, "claude-sonnet-5-6"),  # Sorting failed, so we don't know.
    ],
)
def test_only_simple_requests_go_to_the_cheap_model(
    session, with_api_key, monkeypatch, urgency, needs_human, model
):
    ticket = session.query(Ticket).first()
    ticket.urgency, ticket.needs_human = urgency, needs_human
    answer = tool_call("submit_reply", body_en="Hello", body_ar="مرحباً")
    fake = use(monkeypatch, drafting, FakeClaude(answer))
    drafting.create_draft(session, ticket)
    assert fake.requests[0]["model"] == model
    assert session.query(AIRun).one().model == model


def simple_ticket(session):
    ticket = session.query(Ticket).first()
    ticket.urgency, ticket.needs_human = Urgency.LOW, False
    return ticket


def test_a_refund_in_a_follow_up_leaves_the_cheap_model(session, monkeypatch):
    ticket = simple_ticket(session)
    result = TriageResult(
        category=Category.OTHER, urgency=Urgency.LOW, language=Language.EN,
        summary_en="Wants a refund.", summary_ar="يريد استرداد المال.", needs_human=True,
    )  # fmt: skip
    monkeypatch.setattr(chat, "triage_text", lambda *_, **__: result)
    chat.raise_urgency_if_needed(session, ticket, "I want my money back")
    assert ticket.urgency == Urgency.LOW
    assert drafting.choose_model(ticket) == "claude-sonnet-5-6"


def test_an_unchecked_follow_up_asks_for_a_person(session, monkeypatch):
    def fail(*_, **__):
        raise AIResponseError("cut off")

    ticket = simple_ticket(session)
    monkeypatch.setattr(chat, "triage_text", fail)
    chat.raise_urgency_if_needed(session, ticket, "Now I see sparks")
    assert ticket.needs_human is True
    assert drafting.choose_model(ticket) == "claude-sonnet-5-6"
