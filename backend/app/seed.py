"""Invented demo data: staff, two towers, their tenants, technician visits and requests."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Action,
    Building,
    Category,
    Language,
    Lease,
    Role,
    Staff,
    TechnicianSlot,
    Tenant,
    Ticket,
    TicketSource,
    TicketStatus,
    Unit,
    Urgency,
    utc_now,
)
from app.security import hasher
from app.services.history import record
from app.services.tools import DUBAI

# Public on purpose, for the demo. config.py refuses to start production with demo data.
DEMO_PASSWORD = "sakandesk-demo-2026"
DEMO_STAFF = [
    ("agent@demo.sakandesk.test", "Aisha Rahman", Role.AGENT),
    ("manager@demo.sakandesk.test", "Marcus Reid", Role.MANAGER),
    ("admin@demo.sakandesk.test", "Noura Saleh", Role.ADMIN),
]

FLOORS = 9
UNITS_PER_FLOOR = 4

# (building index, unit number, tenant, language)
TENANTS = [
    (0, "104", "Maya Fernandes", "en"), (0, "201", "سالم الحمادي", "ar"),
    (0, "303", "Daniel Okoro", "en"), (0, "402", "نورة الكعبي", "ar"),
    (0, "504", "Priya Nair", "en"), (0, "602", "خالد منصور", "ar"),
    (0, "701", "Elena Petrova", "en"), (0, "803", "Ahmed Raza", "en"),
    (0, "904", "ليلى حداد", "ar"),
    (1, "102", "Tom Becker", "en"), (1, "203", "ريم السويدي", "ar"),
    (1, "301", "Joyce Mwangi", "en"), (1, "404", "يوسف العلي", "ar"),
    (1, "503", "Karan Shah", "en"), (1, "601", "هند الشامسي", "ar"),
    (1, "702", "Grace Lim", "en"), (1, "804", "Omar Siddiqui", "en"),
    (1, "902", "مريم عبدالله", "ar"),
]  # fmt: skip

# (tenant, message, category, urgency, English summary, Arabic summary, needs human, hours ago)
TICKETS = [
    ("Priya Nair", "The AC in our bedroom stopped last night and we have a small baby. "
     "It is 31 degrees inside. Please send someone today.",
     Category.COOLING, Urgency.HIGH, "Bedroom AC has stopped; there is a baby in the home.",
     "توقف مكيف غرفة النوم ويوجد طفل رضيع في المنزل.", False, 3),
    ("خالد منصور", "يوجد شرر يخرج من مقبس المطبخ عند تشغيل الغلاية. أطفأت القاطع الآن.",
     Category.ELECTRICAL, Urgency.EMERGENCY,
     "Sparks from the kitchen socket; tenant has switched off the breaker.",
     "شرر من مقبس المطبخ، وقد فصل المستأجر القاطع.", True, 1),
    ("Tom Becker", "Water is dripping from under the kitchen sink. I put a bucket there, "
     "it fills up in about a day.",
     Category.PLUMBING, Urgency.NORMAL, "Slow leak under the kitchen sink, contained for now.",
     "تسرب بطيء تحت مغسلة المطبخ، وتمت السيطرة عليه مؤقتاً.", False, 20),
    ("ريم السويدي", "بطاقة الدخول لا تفتح باب الموقف منذ أمس، وأضطر للانتظار حتى يدخل أحد.",
     Category.ACCESS, Urgency.NORMAL, "Access card stopped opening the parking gate yesterday.",
     "بطاقة الدخول لا تفتح باب الموقف منذ أمس.", False, 26),
    ("Grace Lim", "Small ants keep coming in near the balcony door. Not urgent but it is annoying.",
     Category.PEST, Urgency.LOW, "Ants coming in near the balcony door.",
     "نمل يدخل من جهة باب الشرفة.", False, 48),
    ("مريم عبدالله", "الغسالة التابعة للشقة لا تصرف المياه، والملابس بداخلها منذ الصباح.",
     Category.APPLIANCE, Urgency.NORMAL, "The apartment's washing machine is not draining.",
     "غسالة الشقة لا تصرف المياه.", False, 6),
    ("Daniel Okoro", "Third time I report the bathroom leak. If it is not fixed this week I want "
     "a rent refund.",
     Category.PLUMBING, Urgency.HIGH, "Repeated bathroom leak; tenant is asking for a refund.",
     "تسرب متكرر في الحمام، والمستأجر يطالب باسترداد جزء من الإيجار.", True, 9),
]  # fmt: skip


def seed(session: Session) -> None:
    if session.scalar(select(Building.id).limit(1)):
        return  # Already filled in. Running this twice is safe.

    for email, name, role in DEMO_STAFF:
        session.add(
            Staff(
                email=email,
                name=name,
                role=role,
                password_hash=hasher.hash(DEMO_PASSWORD),
                must_change_password=False,
            )
        )

    buildings = [
        Building(name_en="Dhow Tower", name_ar="برج الداو"),
        Building(name_en="Ghaf Residence", name_ar="سكن الغاف"),
    ]
    session.add_all(buildings)
    units: dict[tuple[int, str], Unit] = {}
    for index, building in enumerate(buildings):  # enumerate gives (index, item)
        for floor in range(1, FLOORS + 1):  # range stops before its second number
            for position in range(1, UNITS_PER_FLOOR + 1):
                number = f"{floor}0{position}"
                units[index, number] = Unit(building=building, floor=floor, number=number)
    session.add_all(units.values())

    today = date.today()
    homes: dict[str, tuple[Tenant, Unit]] = {}
    for index, number, name, language in TENANTS:
        tenant = Tenant(name=name, preferred_language=Language(language))
        unit = units[index, number]
        homes[name] = (tenant, unit)
        session.add(
            Lease(
                tenant=tenant,
                unit=unit,
                start_date=today - timedelta(days=120),
                end_date=today + timedelta(days=245),
                tenant_pays_below_aed=500,
            )
        )

    technicians = {
        Category.COOLING: "Imran",
        Category.PLUMBING: "Joseph",
        Category.ELECTRICAL: "Faisal",
        Category.APPLIANCE: "Anil",
        Category.ACCESS: "Hassan",
        Category.PEST: "Lucia",
        Category.OTHER: "Hassan",
    }
    for days_ahead in range(1, 15):
        for order, (category, technician) in enumerate(technicians.items()):
            start = time(hour=9 + order)
            day = today + timedelta(days=days_ahead)
            session.add(
                TechnicianSlot(
                    technician=technician,
                    category=category,
                    starts_at=datetime.combine(day, start, tzinfo=DUBAI),
                )
            )

    for name, text, category, urgency, summary_en, summary_ar, needs_human, hours in TICKETS:
        tenant, unit = homes[name]
        ticket = Ticket(
            tenant=tenant,
            unit=unit,
            text=text,
            status=TicketStatus.TRIAGED,
            category=category,
            urgency=urgency,
            language=tenant.preferred_language,
            summary_en=summary_en,
            summary_ar=summary_ar,
            needs_human=needs_human,
            source=TicketSource.WEBSITE,
            contact_name=tenant.name,
            contact_phone="+971 50 000 0000",
            created_at=utc_now() - timedelta(hours=hours),
        )
        session.add(ticket)
        session.flush()
        record(session, Action.REQUEST_RECEIVED, ticket=ticket, source=ticket.source)
        record(session, Action.REQUEST_SORTED, ticket=ticket, urgency=urgency)
    session.commit()
