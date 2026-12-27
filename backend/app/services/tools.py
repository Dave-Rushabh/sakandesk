"""The tools Claude may use while it writes a reply.

Safety rules built in here, not left to the prompt:
1. A Toolbox belongs to one ticket. Claude can't ask for another tenant's data, because
   no tool accepts a tenant or unit id.
2. No tool books anything. `propose_visit` only remembers a suggestion for a person to approve.
"""

from datetime import date
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, Lease, TechnicianSlot, Ticket, utc_now

DUBAI = ZoneInfo("Asia/Dubai")
NO_INPUT = {"type": "object", "properties": {}, "additionalProperties": False}

# What Claude sees: a name, when to use it, and a JSON schema for the input.
TOOL_DEFINITIONS = [
    {
        "name": "get_tenant_and_lease",
        "description": "Get the person's name, unit, booked visit and, if they are on the lease, "
        "its repair-cost rule.",
        "input_schema": NO_INPUT,
    },
    {
        "name": "find_free_slots",
        "description": "List the next free technician visits for one kind of repair.",
        "input_schema": {
            "type": "object",
            "properties": {"category": {"type": "string", "enum": list(Category)}},
            "required": ["category"],
            "additionalProperties": False,
        },
    },
    {
        "name": "propose_visit",
        "description": "Suggest one free slot. Staff must approve it before it is booked.",
        "input_schema": {
            "type": "object",
            "properties": {"slot_id": {"type": "integer"}},
            "required": ["slot_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "submit_reply",
        "description": "Hand in the finished reply in both languages. Call this once, last.",
        "input_schema": {
            "type": "object",
            "properties": {
                "body_en": {"type": "string", "description": "The reply in English."},
                "body_ar": {"type": "string", "description": "The same reply in Arabic."},
            },
            "required": ["body_en", "body_ar"],
            "additionalProperties": False,
        },
    },
]


class ToolError(Exception):
    """A problem that Claude can read about and fix, such as a slot that doesn't exist."""


class Toolbox:
    def __init__(self, session: Session, ticket: Ticket):  # like a JS constructor
        self.session = session  # self is Python's `this`, written out as the first argument
        self.ticket = ticket
        self.proposed_slot: TechnicianSlot | None = None
        self.reply: tuple[str, str] | None = None
        self.steps: list[str] = []

    def run(self, name: str, arguments: dict) -> dict | list:
        """Find the tool by name and call it."""
        tools = {
            "get_tenant_and_lease": self.get_tenant_and_lease,
            "find_free_slots": self.find_free_slots,
            "propose_visit": self.propose_visit,
            "submit_reply": self.submit_reply,
        }
        if name not in tools:
            raise ToolError(f"There is no tool called {name}.")
        try:
            result = tools[name](**arguments)  # ** spreads a dict into named arguments
        except (TypeError, ValueError) as error:
            raise ToolError(f"Wrong input for {name}: {error}") from error
        self.steps.append(name)
        return result

    def get_tenant_and_lease(self) -> dict:
        today = date.today()
        lease = self.session.scalar(
            select(Lease).where(
                Lease.unit_id == self.ticket.unit_id,
                Lease.tenant_id == self.ticket.tenant_id,
                Lease.start_date <= today,
                Lease.end_date >= today,
            )
        )
        # The website doesn't prove who is writing. Someone who isn't on the lease must not learn
        # the tenant's name or lease terms from our reply.
        on_lease = self.ticket.reporter_is_on_lease
        visit = self.ticket.booked_visit
        return {
            "name": self.ticket.contact_name or self.ticket.tenant.name,
            "is_on_lease": on_lease,
            "booked_visit": visit and visit.starts_at.astimezone(DUBAI).strftime("%A %d %B, %H:%M"),
            "preferred_language": self.ticket.tenant.preferred_language,
            "unit": self.ticket.unit.number,
            "building": self.ticket.unit.building.name_en,
            "tenant_pays_repairs_below_aed": (
                lease.tenant_pays_below_aed if lease and on_lease else None
            ),
        }

    def find_free_slots(self, category: str) -> list[dict]:
        query = (
            select(TechnicianSlot)
            .where(
                TechnicianSlot.category == Category(category),
                TechnicianSlot.is_booked.is_(False),
                TechnicianSlot.starts_at > utc_now(),
            )
            .order_by(TechnicianSlot.starts_at)
            .limit(3)
        )
        # A list comprehension: Python's version of slots.map(slot => ({ ... }))
        return [
            {
                "slot_id": slot.id,
                "technician": slot.technician,
                "starts_at_dubai": slot.starts_at.astimezone(DUBAI).strftime("%A %d %B, %H:%M"),
            }
            for slot in self.session.scalars(query)
        ]

    def propose_visit(self, slot_id: int) -> dict:
        slot = self.session.get(TechnicianSlot, slot_id)
        if slot is None or slot.is_booked or slot.starts_at <= utc_now():
            raise ToolError("That slot is not free. Call find_free_slots and choose again.")
        self.proposed_slot = slot
        return {"status": "proposed", "note": "Booked when staff approve the reply."}

    def submit_reply(self, body_en: str, body_ar: str) -> dict:
        if not body_en.strip() or not body_ar.strip():
            raise ToolError("Both body_en and body_ar are required.")
        self.reply = (body_en.strip(), body_ar.strip())
        return {"status": "saved"}
