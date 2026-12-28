"""The shape of data going in and out of the API.

Node equivalent: Zod schemas. FastAPI validates every request against these, sends a 422
error when one doesn't match, and builds the page at /docs from them.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models import (
    Action,
    Author,
    Category,
    Language,
    ReviewStatus,
    Role,
    TicketSource,
    TicketStatus,
    Urgency,
)


class FromDatabase(BaseModel):
    """from_attributes lets Pydantic read a database row as well as a dict."""

    model_config = ConfigDict(from_attributes=True)


# ---- What Claude must return from triage -------------------------------------------


class TriageResult(BaseModel):
    """Claude fills this in. The descriptions are sent to Claude as instructions."""

    category: Category
    urgency: Urgency = Field(
        description="emergency: danger to people or active flooding. high: home hard to live "
        "in. normal: needs a repair soon. low: cosmetic or a question."
    )
    language: Language = Field(description="The main language of the tenant's message.")
    summary_en: str = Field(description="One plain English sentence, under 20 words.")
    summary_ar: str = Field(description="The same sentence in Modern Standard Arabic.")
    needs_human: bool = Field(
        description="True for safety risks, legal threats, money disputes, or unclear requests."
    )


# ---- API responses -----------------------------------------------------------------


class BuildingOut(FromDatabase):
    id: int
    name_en: str
    name_ar: str


class UnitOut(FromDatabase):
    id: int
    floor: int
    number: str
    building: BuildingOut


class HomeOut(UnitOut):
    tenant_name: str


class TenantOut(FromDatabase):
    id: int
    name: str
    preferred_language: Language


class SlotOut(FromDatabase):
    id: int
    technician: str
    category: Category
    starts_at: datetime


class DraftOut(FromDatabase):
    id: int
    body_en: str
    body_ar: str
    status: ReviewStatus
    steps: list[str]
    edited: bool
    proposed_slot: SlotOut | None
    created_at: datetime


class TicketOut(FromDatabase):
    id: int
    text: str
    status: TicketStatus
    category: Category | None
    urgency: Urgency | None
    language: Language | None
    summary_en: str | None
    summary_ar: str | None
    needs_human: bool
    source: TicketSource
    contact_name: str | None
    has_new_message: bool
    created_at: datetime
    tenant: TenantOut
    unit: UnitOut


class HistoryOut(FromDatabase):
    id: int
    created_at: datetime
    action: Action
    actor: str | None
    ticket_id: int | None
    unit_number: str | None
    details: dict


class MessageOut(FromDatabase):
    id: int
    author: Author
    staff_name: str | None
    body: str
    created_at: datetime


class TicketDetailOut(TicketOut):
    reporter_is_on_lease: bool
    reply_language: Language
    booked_visit: SlotOut | None
    messages: list[MessageOut]
    contact_phone: str | None
    external_reference: str | None
    drafts: list[DraftOut]


class UnitView(BaseModel):
    id: int
    floor: int
    number: str
    tenant_name: str | None


class LitHome(BaseModel):
    unit_id: int
    ticket_id: int
    urgency: Urgency | None
    answered: bool


class BuildingView(BaseModel):
    """One building to draw, with the homes whose windows are lit."""

    id: int
    name_en: str
    name_ar: str
    units: list[UnitView]
    lit: list[LitHome]


class Page[Item](BaseModel):
    """One page of a list. `Page[TicketOut]` is a generic, like Page<Ticket> in TypeScript."""

    items: list[Item]
    total: int
    page: int
    page_size: int


class BoardOut(Page[TicketOut]):
    homes_waiting: int
    counts: dict[Urgency, int]
    skyline: list[BuildingView]


class ModelCostOut(BaseModel):
    model: str
    purpose: str
    calls: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cost_usd: float
    average_latency_ms: int


class CostReportOut(BaseModel):
    daily_budget_usd: float
    spent_today_usd: float
    total_usd: float
    rows: list[ModelCostOut]


# ---- API requests ------------------------------------------------------------------


class TicketCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    unit_id: int
    text: str = Field(min_length=5, max_length=2000)


# ---- Staff and signing in ----------------------------------------------------------

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]
NewPassword = Annotated[str, StringConstraints(min_length=12, max_length=128)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class SignIn(BaseModel):
    email: Email
    password: str = Field(min_length=1, max_length=128)


class SignedInOut(BaseModel):
    token: str
    max_age_seconds: int


class StaffOut(FromDatabase):
    id: int
    email: str
    name: str
    role: Role
    is_active: bool
    must_change_password: bool


class MeOut(StaffOut):
    permissions: list[str]
    new_messages: int
    demo_mode: bool
    ai_limit_reached: bool


class DemoAccountOut(BaseModel):
    email: str
    name: str
    role: Role
    password: str


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: NewPassword


class StaffCreate(BaseModel):
    email: Email
    name: Name
    role: Role
    temporary_password: NewPassword


class StaffUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    role: Role | None = None
    is_active: bool | None = None
    temporary_password: NewPassword | None = None


# ---- Requests from the property company's website ----------------------------------


class IntakeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reference: str = Field(
        min_length=8, max_length=64, description="Your own unique number for this request."
    )
    building: str = Field(max_length=120, description="The building's name, English or Arabic.")
    unit: str = Field(min_length=1, max_length=20)
    name: Name
    phone: str | None = Field(default=None, max_length=30, pattern=r"^[0-9+() \-]*$")
    message: str = Field(min_length=5, max_length=2000)


class IntakeReceipt(BaseModel):
    """Says only that the request arrived. It never confirms who lives in a home."""

    reference: str
    ticket_id: int
    track_token: str = Field(description="The secret part of the tenant's link.")


class BuildingName(FromDatabase):
    name_en: str
    name_ar: str


# ---- Import ------------------------------------------------------------------------


class ImportProblem(BaseModel):
    row: int
    column: str | None
    problem: str


class ImportReport(BaseModel):
    saved: bool
    rows: int
    new_buildings: int = 0
    new_homes: int = 0
    new_leases: int = 0
    updated_leases: int = 0
    problem_count: int = 0
    problems: list[ImportProblem] = []


# ---- Chat --------------------------------------------------------------------------


class MessageText(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    body: str = Field(min_length=1, max_length=2000)


class TrackedMessage(FromDatabase):
    """What the tenant sees of a message: from the team, but not which person."""

    id: int
    author: Author
    body: str
    created_at: datetime


class TrackedVisit(FromDatabase):
    technician: str
    starts_at: datetime


class TrackedTicket(FromDatabase):
    """What the tenant sees of a request. No summary, no draft and no lease details."""

    id: int
    text: str
    status: TicketStatus
    category: Category | None
    urgency: Urgency | None
    created_at: datetime
    unit: UnitOut
    booked_visit: TrackedVisit | None
    messages: list[TrackedMessage]


# ---- Questions about requests ------------------------------------------------------


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=2, max_length=300)
    language: Language


class Answer(BaseModel):
    answer: str
    tickets: list[TicketOut]
