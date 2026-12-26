from app.models import TechnicianSlot


def first_leased_unit(client) -> dict:
    return client.get("/api/homes").json()["items"][0]


def new_ticket(client, text="The AC stopped working") -> dict:
    body = {"unit_id": first_leased_unit(client)["id"], "text": text}
    response = client.post("/api/tickets", json=body)
    assert response.status_code == 201
    return response.json()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_new_ticket_is_sorted(client):
    ticket = new_ticket(client)
    assert (ticket["status"], ticket["category"], ticket["urgency"]) == (
        "triaged", "cooling", "high",
    )  # fmt: skip


def test_arabic_ticket_is_recognised(client):
    ticket = new_ticket(client, "المكيف لا يعمل منذ الصباح")
    assert (ticket["language"], ticket["category"]) == ("ar", "cooling")


def test_short_text_is_refused(client):
    body = {"unit_id": first_leased_unit(client)["id"], "text": "  hi  "}
    assert client.post("/api/tickets", json=body).status_code == 422


def test_empty_unit_is_refused(client):
    units = client.get("/api/buildings/1").json()["units"]
    empty = next(unit for unit in units if not unit["tenant_name"])
    body = {"unit_id": empty["id"], "text": "Is anyone there?"}
    assert client.post("/api/tickets", json=body).status_code == 404


def test_filter_by_urgency(client):
    tickets = client.get("/api/tickets", params={"urgency": "emergency"}).json()["items"]
    assert [ticket["urgency"] for ticket in tickets] == ["emergency"]


def test_visit_is_booked_only_after_approval(client, session):
    ticket = new_ticket(client)
    drafted = client.post(f"/api/tickets/{ticket['id']}/draft").json()
    draft = drafted["drafts"][-1]
    slot = session.get(TechnicianSlot, draft["proposed_slot"]["id"])
    assert drafted["status"] == "awaiting_approval"
    assert slot.is_booked is False

    approved = client.post(f"/api/drafts/{draft['id']}/approve").json()
    session.refresh(slot)
    assert approved["status"] == "approved"
    assert slot.is_booked is True
    assert client.post(f"/api/drafts/{draft['id']}/approve").status_code == 409


def test_taken_slot_cancels_the_approval(client, session):
    ticket = new_ticket(client)
    draft = client.post(f"/api/tickets/{ticket['id']}/draft").json()["drafts"][-1]
    session.get(TechnicianSlot, draft["proposed_slot"]["id"]).is_booked = True
    session.commit()

    assert client.post(f"/api/drafts/{draft['id']}/approve").status_code == 409
    after = client.get(f"/api/tickets/{ticket['id']}").json()
    assert after["drafts"][-1]["status"] == "pending"


def test_new_draft_replaces_the_old_one(client):
    ticket = new_ticket(client)
    client.post(f"/api/tickets/{ticket['id']}/draft")
    drafts = client.post(f"/api/tickets/{ticket['id']}/draft").json()["drafts"]
    assert [draft["status"] for draft in drafts] == ["rejected", "pending"]


def test_wrong_service_key_is_refused(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("SERVICE_API_KEY", "correct")
    get_settings.cache_clear()
    try:
        assert client.get("/api/tickets").status_code == 401
        assert client.get("/api/tickets", headers={"X-API-Key": "wrong"}).status_code == 401
        assert client.get("/api/tickets", headers={"X-API-Key": "correct"}).status_code == 200
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


def test_search_finds_a_home_by_building_and_number(client):
    found = client.get("/api/tickets", params={"q": "dhow 504"}).json()
    assert [ticket["unit"]["number"] for ticket in found["items"]] == ["504"]
    assert found["homes_waiting"] == 7  # The headline ignores the search.


def test_search_works_in_arabic(client):
    found = client.get("/api/tickets", params={"q": "شرر"}).json()
    assert found["total"] == 1


def test_search_text_is_never_a_command(client):
    for text in ("%", "_", "' OR 1=1 --", "\\"):
        assert client.get("/api/tickets", params={"q": text}).json()["total"] == 0


def test_pages_cover_everything_once(client):
    seen = []
    for page in (1, 2, 3):
        found = client.get("/api/tickets", params={"page": page, "page_size": 3}).json()
        assert found["total"] == 7
        seen += [ticket["id"] for ticket in found["items"]]
    assert len(seen) == len(set(seen)) == 7


def test_most_urgent_comes_first(client):
    items = client.get("/api/tickets").json()["items"]
    order = ["emergency", "high", "high", "normal", "normal", "normal", "low"]
    assert [ticket["urgency"] for ticket in items] == order
