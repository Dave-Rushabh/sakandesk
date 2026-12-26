"""The chat, the tenant's secret link, live updates, and questions about requests."""

from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.models import Ticket, utc_now
from app.security import track_token
from app.services import ask, live
from tests.test_claude import FakeClaude, tool_call, use
from tests.test_intake import KEY, send


@pytest.fixture
def tenant(visitor):
    """A tenant (Salem, Dhow Tower 201) who has just sent a request."""
    receipt = send(visitor, name="سالم الحمادي").json()
    path = f"/api/intake/track/{receipt['track_token']}"
    return SimpleNamespace(
        id=receipt["ticket_id"],
        path=path,
        look=lambda: visitor.get(path, headers=KEY).json(),
        write=lambda text: visitor.post(f"{path}/messages", json={"body": text}, headers=KEY),
    )


def test_approved_reply_reaches_the_tenant(tenant, sign_in):
    manager = sign_in("manager")
    draft = manager.post(f"/api/tickets/{tenant.id}/draft").json()["drafts"][-1]
    assert tenant.look()["messages"] == []  # Nothing is visible before approval.
    manager.post(f"/api/drafts/{draft['id']}/approve")
    seen = tenant.look()
    assert [x["body"] for x in seen["messages"]] == [draft["body_en"]]
    assert seen["booked_visit"]["technician"] == "Imran"


def test_agent_edits_the_draft_and_the_edited_text_is_sent(tenant, sign_in):
    agent, manager = sign_in("agent"), sign_in("manager")
    draft = agent.post(f"/api/tickets/{tenant.id}/draft").json()["drafts"][-1]
    edited = agent.patch(f"/api/drafts/{draft['id']}", json={"body": "My own words"}).json()
    assert (edited["drafts"][-1]["body_en"], edited["drafts"][-1]["edited"]) == (
        "My own words", True,
    )  # fmt: skip
    manager.post(f"/api/drafts/{draft['id']}/approve")
    assert tenant.look()["messages"][-1]["body"] == "My own words"
    again = agent.patch(f"/api/drafts/{draft['id']}", json={"body": "Too late"})
    assert again.status_code == 409


def test_a_person_can_reply_without_the_ai(tenant, sign_in):
    agent = sign_in("agent")
    agent.post(f"/api/tickets/{tenant.id}/draft")
    ticket = agent.post(f"/api/tickets/{tenant.id}/messages", json={"body": "On my way"}).json()
    assert ticket["status"] == "approved"
    assert ticket["drafts"][-1]["status"] == "rejected"  # The unsent AI draft is put aside.
    assert tenant.look()["messages"][-1]["body"] == "On my way"


def test_tenant_answer_brings_the_request_back(tenant, sign_in):
    agent = sign_in("agent")
    agent.post(f"/api/tickets/{tenant.id}/messages", json={"body": "Is it better now?"})
    assert agent.post(f"/api/tickets/{tenant.id}/solve").json()["status"] == "solved"
    assert tenant.write("No, it stopped again").status_code == 201
    ticket = agent.get(f"/api/tickets/{tenant.id}").json()
    assert (ticket["status"], ticket["has_new_message"]) == ("triaged", True)
    assert agent.get("/api/auth/me").json()["new_messages"] == 1


def test_a_dangerous_follow_up_raises_the_urgency_but_never_lowers_it(tenant, sign_in):
    agent = sign_in("agent")
    tenant.write("Now there are sparks")
    assert agent.get(f"/api/tickets/{tenant.id}").json()["urgency"] == "emergency"
    tenant.write("Thank you")
    assert agent.get(f"/api/tickets/{tenant.id}").json()["urgency"] == "emergency"


def test_tenant_does_not_see_internal_information(tenant, sign_in):
    sign_in("agent").post(f"/api/tickets/{tenant.id}/messages", json={"body": "Hello"})
    seen = tenant.look()
    assert set(seen) == {
        "id", "text", "status", "category", "urgency", "created_at", "unit", "booked_visit",
        "messages",
    }  # fmt: skip
    assert set(seen["messages"][0]) == {"id", "author", "body", "created_at"}  # No staff name.


@pytest.mark.parametrize(
    "guess", ["1", "1-", "1-abc", "999999-abc", "-1", "x-y", "²-abc", "1" * 60 + "-a"]
)
def test_guessed_links_do_not_work(visitor, guess):
    assert visitor.get(f"/api/intake/track/{guess}", headers=KEY).status_code == 404


def test_one_link_opens_only_its_own_request(tenant, visitor):
    signature = track_token(tenant.id).split("-", 1)[1]
    assert visitor.get(f"/api/intake/track/1-{signature}", headers=KEY).status_code == 404


def test_link_needs_the_website_key_too(tenant, visitor):
    assert visitor.get(tenant.path).status_code == 401


def test_link_stops_working_a_month_after_solving(tenant, session):
    ticket = session.get(Ticket, tenant.id)
    ticket.solved_at = utc_now() - timedelta(days=31)
    session.commit()
    assert tenant.write("Hello?").status_code == 404


def test_messages_are_limited(tenant):
    codes = [tenant.write(f"Message {n}").status_code for n in range(21)]
    assert codes == [201] * 20 + [429]


def test_a_stranger_does_not_learn_who_lives_there(visitor, sign_in):
    """Someone who isn't on the lease reports a problem and gets a reply."""
    stranger = send(visitor, name="Curious Person").json()
    manager = sign_in("manager")
    ticket = manager.post(f"/api/tickets/{stranger['ticket_id']}/draft").json()
    assert ticket["reporter_is_on_lease"] is False
    manager.post(f"/api/drafts/{ticket['drafts'][-1]['id']}/approve")
    path = f"/api/intake/track/{stranger['track_token']}"
    text = visitor.get(path, headers=KEY).text
    assert "Curious" in text
    assert "سالم" not in text


# ---- Live updates ------------------------------------------------------------------


@pytest.fixture
def short_stream(monkeypatch):
    monkeypatch.setattr(live, "STREAM_LENGTH", 0.05)
    monkeypatch.setattr(live, "CHECK_EVERY", 0.1)


def test_live_says_changed_after_a_break(tenant, visitor, short_stream):
    first = visitor.get(f"{tenant.path}/live", headers=KEY).text
    assert "event: ready" in first
    last_id = first.split("id: ")[1].split("\n")[0]
    headers = {**KEY, "Last-Event-ID": last_id}
    assert "changed" not in visitor.get(f"{tenant.path}/live", headers=headers).text
    tenant.write("Something new")
    assert "data: changed" in visitor.get(f"{tenant.path}/live", headers=headers).text


def test_open_tab_does_not_keep_an_idle_person_signed_in(sign_in, session, short_stream):
    from app.models import StaffSession

    agent = sign_in("agent")
    before = utc_now() - timedelta(minutes=30)
    session.query(StaffSession).one().last_used_at = before
    session.commit()
    assert agent.get("/api/live").status_code == 200
    session.expire_all()
    assert session.query(StaffSession).one().last_used_at == before


# ---- Questions ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "language", "expected"),
    [
        ("What is the status of ticket 1?", "en", "Ticket 1 for home 504 needs a reply."),
        ("any news about 504", "en", "Ticket 1 for home 504"),
        ("ما حالة 504؟", "ar", "504"),
        ("How many requests are open?", "en", "7 requests are open."),
        ("Tell me a joke", "en", "Demo mode only understands"),
    ],
)
def test_demo_answers(client, question, language, expected):
    body = {"question": question, "language": language}
    assert expected in client.post("/api/ask", json=body).json()["answer"]


def test_claude_can_only_link_requests_it_really_found(client, with_api_key, monkeypatch):
    fake = use(
        monkeypatch,
        ask,
        FakeClaude(
            tool_call("find_requests", words="504", answered=False),
            tool_call("submit_answer", answer="It needs a reply.", ticket_ids=[1, 7, 999]),
        ),
    )
    body = {"question": "504?", "language": "en"}
    answer = client.post("/api/ask", json=body).json()
    assert [x["id"] for x in answer["tickets"]] == [1]
    assert len(fake.requests) == 2


def test_questions_cannot_change_anything():
    assert {tool["name"] for tool in ask.TOOLS} == {
        "find_requests", "get_request", "submit_answer",
    }  # fmt: skip
