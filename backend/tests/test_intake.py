import pytest

from app.models import Ticket

KEY = {"X-Intake-Key": "intake-test-key"}
BODY = {
    "reference": "web-00000001", "building": "Dhow Tower", "unit": "201", "name": "Salem",
    "phone": "+971 50 123 4567", "message": "The AC stopped working this morning",
}  # fmt: skip


def send(visitor, **changes):
    return visitor.post("/api/intake/requests", json={**BODY, **changes}, headers=KEY)


def test_request_from_the_website_reaches_the_board_sorted(visitor, sign_in):
    ticket_id = send(visitor).json()["ticket_id"]
    ticket = sign_in("agent").get(f"/api/tickets/{ticket_id}").json()
    assert (ticket["source"], ticket["contact_name"], ticket["contact_phone"]) == (
        "website", "Salem", "+971 50 123 4567",
    )  # fmt: skip
    assert (ticket["unit"]["floor"], ticket["unit"]["number"]) == (2, "201")
    assert (ticket["status"], ticket["urgency"]) == ("triaged", "high")


def test_arabic_building_name_works(visitor):
    assert send(visitor, building="برج الداو").status_code == 201


def test_sending_twice_creates_one_ticket(visitor, session):
    before = session.query(Ticket).count()
    assert send(visitor).json() == send(visitor).json()
    assert session.query(Ticket).count() == before + 1


def test_the_answer_never_says_who_lives_there(visitor):
    answer = send(visitor)
    assert set(answer.json()) == {"reference", "ticket_id", "track_token"}
    assert "سالم" not in answer.text


@pytest.mark.parametrize("home", [{"unit": "202"}, {"unit": "9999"}, {"building": "Nowhere"}])
def test_empty_and_unknown_homes_get_the_same_answer(visitor, home):
    answer = send(visitor, **home)
    assert (answer.status_code, answer.json()["detail"]) == (
        422, "We can't find this home. Check the building and number.",
    )  # fmt: skip


def test_one_home_cannot_flood_the_board(visitor):
    codes = [send(visitor, reference=f"web-flood-{n}").status_code for n in range(6)]
    assert codes == [201] * 5 + [429]


def test_intake_key_opens_nothing_else(visitor):
    assert visitor.get("/api/tickets", headers=KEY).status_code == 401
    as_service = {"X-API-Key": "intake-test-key", "Authorization": "Bearer intake-test-key"}
    assert visitor.get("/api/tickets", headers=as_service).status_code == 401


def test_wrong_key_is_refused(visitor):
    wrong = {"X-Intake-Key": "wrong"}
    assert visitor.post("/api/intake/requests", json=BODY, headers=wrong).status_code == 401
