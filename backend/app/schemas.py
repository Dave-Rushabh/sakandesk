"""The shape of data going in and out of the API.

Node equivalent: Zod schemas. FastAPI validates every request against these, sends a 422
error when one doesn't match, and builds the page at /docs from them.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import Category, Language, ReviewStatus, TicketStatus, Urgency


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


class UnitWithTenantOut(UnitOut):
    tenant_name: str | None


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
    created_at: datetime
    tenant: TenantOut
    unit: UnitOut


class TicketDetailOut(TicketOut):
    drafts: list[DraftOut]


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
    demo_mode: bool
    daily_budget_usd: float
    spent_today_usd: float
    total_usd: float
    rows: list[ModelCostOut]


# ---- API requests ------------------------------------------------------------------


class TicketCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    unit_id: int
    text: str = Field(min_length=5, max_length=2000)
