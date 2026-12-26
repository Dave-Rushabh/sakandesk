"""Database tables. Node equivalent: schema.prisma, or your Mongoose schemas.

`Mapped[str]` is a required column and `Mapped[str | None]` may be empty (NULL).
"""

from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import JSON, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UtcDateTime


def utc_now() -> datetime:
    return datetime.now(UTC)


# StrEnum is close to a TypeScript string union: only these values are allowed.
class Language(StrEnum):
    EN = "en"
    AR = "ar"


class Category(StrEnum):
    COOLING = "cooling"
    PLUMBING = "plumbing"
    ELECTRICAL = "electrical"
    APPLIANCE = "appliance"
    ACCESS = "access"
    PEST = "pest"
    OTHER = "other"


class Urgency(StrEnum):
    EMERGENCY = "emergency"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class TicketStatus(StrEnum):
    NEW = "new"
    TRIAGED = "triaged"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"  # Answered: the tenant has a reply.
    SOLVED = "solved"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TicketSource(StrEnum):
    STAFF = "staff"
    WEBSITE = "website"


class Author(StrEnum):
    TENANT = "tenant"
    TEAM = "team"


class Role(StrEnum):
    AGENT = "agent"
    MANAGER = "manager"
    ADMIN = "admin"


class Action(StrEnum):
    """Everything the history records."""

    SIGNED_IN = "signed_in"
    SIGN_IN_FAILED = "sign_in_failed"
    SIGNED_OUT = "signed_out"
    PASSWORD_CHANGED = "password_changed"
    REQUEST_RECEIVED = "request_received"
    REQUEST_SORTED = "request_sorted"
    DRAFT_WRITTEN = "draft_written"
    DRAFT_EDITED = "draft_edited"
    DRAFT_APPROVED = "draft_approved"
    DRAFT_REJECTED = "draft_rejected"
    MESSAGE_SENT = "message_sent"
    MESSAGE_RECEIVED = "message_received"
    REQUEST_SOLVED = "request_solved"
    DATA_IMPORTED = "data_imported"
    STAFF_ADDED = "staff_added"
    STAFF_CHANGED = "staff_changed"
    PASSWORD_RESET = "password_reset"


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True)
    name_en: Mapped[str] = mapped_column(unique=True)
    name_ar: Mapped[str]
    units: Mapped[list[Unit]] = relationship(back_populates="building")


class Unit(Base):
    __tablename__ = "units"
    __table_args__ = (UniqueConstraint("building_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), index=True)
    floor: Mapped[int]
    number: Mapped[str]
    building: Mapped[Building] = relationship(back_populates="units")
    leases: Mapped[list[Lease]] = relationship(back_populates="unit")


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    preferred_language: Mapped[Language]


class Lease(Base):
    __tablename__ = "leases"

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"))
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), index=True)
    start_date: Mapped[date]
    end_date: Mapped[date]
    # Repairs that cost less than this are the tenant's responsibility.
    tenant_pays_below_aed: Mapped[int]
    tenant: Mapped[Tenant] = relationship()
    unit: Mapped[Unit] = relationship(back_populates="leases")


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (Index("ix_tickets_board", "status", "urgency", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"))
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(default=TicketStatus.NEW)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)

    source: Mapped[TicketSource] = mapped_column(default=TicketSource.STAFF)
    # Who reported it, when it came from the website. This may not be the person on the lease.
    contact_name: Mapped[str | None]
    contact_phone: Mapped[str | None]
    # The website's own number for this request, so sending it twice creates only one.
    external_reference: Mapped[str | None] = mapped_column(unique=True)

    # Empty until triage has run.
    category: Mapped[Category | None]
    urgency: Mapped[Urgency | None]
    language: Mapped[Language | None]
    summary_en: Mapped[str | None] = mapped_column(Text)
    summary_ar: Mapped[str | None] = mapped_column(Text)
    needs_human: Mapped[bool] = mapped_column(default=False)

    # True from the moment the tenant writes until someone answers.
    has_new_message: Mapped[bool] = mapped_column(default=False)
    solved_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    tenant: Mapped[Tenant] = relationship()
    unit: Mapped[Unit] = relationship()
    drafts: Mapped[list[Draft]] = relationship(back_populates="ticket", order_by="Draft.id")
    messages: Mapped[list[Message]] = relationship(order_by="Message.id")

    @property
    def reply_language(self) -> Language:
        """The language the tenant wrote in, or their usual one."""
        return self.language or self.tenant.preferred_language

    @property
    def reporter_is_on_lease(self) -> bool:
        """The website doesn't prove who is writing, so compare the names."""
        if self.contact_name is None:
            return True  # Added by staff, who know the tenant.
        return self.contact_name.casefold().split() == self.tenant.name.casefold().split()

    @property
    def booked_visit(self) -> TechnicianSlot | None:
        booked = [x.proposed_slot for x in self.drafts if x.status == ReviewStatus.APPROVED]
        return next((slot for slot in reversed(booked) if slot), None)


class TechnicianSlot(Base):
    __tablename__ = "technician_slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    technician: Mapped[str]
    category: Mapped[Category]
    starts_at: Mapped[datetime] = mapped_column(UtcDateTime)
    is_booked: Mapped[bool] = mapped_column(default=False)


class Draft(Base):
    """A reply written by AI, plus the visit it proposes. A person must approve both."""

    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), index=True)
    body_en: Mapped[str] = mapped_column(Text)
    body_ar: Mapped[str] = mapped_column(Text)
    status: Mapped[ReviewStatus] = mapped_column(default=ReviewStatus.PENDING)
    proposed_slot_id: Mapped[int | None] = mapped_column(ForeignKey("technician_slots.id"))
    # True when a person changed the text that will be sent.
    edited: Mapped[bool] = mapped_column(default=False)
    # Which tools were called, in order, so staff can see what the reply is based on.
    steps: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    ticket: Mapped[Ticket] = relationship(back_populates="drafts")
    proposed_slot: Mapped[TechnicianSlot | None] = relationship()


class Message(Base):
    """One message in the chat between the tenant and the team."""

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), index=True)
    author: Mapped[Author]
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    staff: Mapped[Staff | None] = relationship()

    @property
    def staff_name(self) -> str | None:
        return self.staff.name if self.staff else None


class AIRun(Base):
    """One row per Claude call. This is what the costs page and the budget use."""

    __tablename__ = "ai_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id"), index=True)
    purpose: Mapped[str]
    model: Mapped[str]
    input_tokens: Mapped[int]
    output_tokens: Mapped[int]
    cache_read_tokens: Mapped[int]
    cache_write_tokens: Mapped[int]
    cost_usd: Mapped[float]
    latency_ms: Mapped[int]
    stop_reason: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now, index=True)


class Staff(Base):
    __tablename__ = "staff"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)  # Always lower case.
    name: Mapped[str]
    role: Mapped[Role]
    password_hash: Mapped[str]
    must_change_password: Mapped[bool] = mapped_column(default=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    failed_sign_ins: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)


class StaffSession(Base):
    """One signed-in browser. Deleting the row signs it out at once."""

    __tablename__ = "staff_sessions"

    # A fingerprint of the token, never the token: a stolen database can't be used to sign in.
    token_hash: Mapped[str] = mapped_column(primary_key=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    last_used_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    staff: Mapped[Staff] = relationship()


class HistoryEvent(Base):
    """Who did what, and when. The database itself refuses to change or delete these rows."""

    __tablename__ = "history"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now, index=True)
    action: Mapped[Action] = mapped_column(index=True)
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"), index=True)
    # The name at that moment, so the history stays true if someone is renamed later.
    actor: Mapped[str | None]
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id"), index=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    ticket: Mapped[Ticket | None] = relationship()

    @property
    def unit_number(self) -> str | None:
        return self.ticket.unit.number if self.ticket else None
