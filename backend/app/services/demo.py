"""Demo mode: simple keyword rules that stand in for Claude when there is no API key.

This is not AI. It lets you run and test the whole app for free, and it is a baseline:
the evals in backend/evals show how much better Claude does than keywords.
"""

import re

from app.models import Category, Language, Ticket, Urgency
from app.schemas import TriageResult
from app.services.tools import DUBAI, Toolbox

KEYWORDS = {
    Category.COOLING: ["ac", "a/c", "cooling", "air conditioning", "مكيف", "تكييف", "التبريد"],
    Category.ELECTRICAL: [
        "electric",
        "power",
        "socket",
        "spark",
        "sparks",
        "كهرباء",
        "شرر",
        "مقبس",
    ],
    Category.PLUMBING: ["leak", "leaking", "water", "tap", "sink", "toilet", "تسرب", "ماء", "مياه"],
    Category.ACCESS: ["lift", "elevator", "door", "lock", "key", "مصعد", "باب", "قفل", "مفتاح"],
    Category.APPLIANCE: ["washing machine", "fridge", "oven", "cooker", "غسالة", "ثلاجة", "فرن"],
    Category.PEST: ["cockroach", "cockroaches", "ants", "mice", "pest", "صراصير", "نمل", "حشرات"],
}
EMERGENCY = ["gas", "fire", "smoke", "spark", "sparks", "flood", "flooding", "stuck in the lift",
             "غاز", "حريق", "دخان", "شرر", "فيضان"]  # fmt: skip
HIGH = ["not working", "stopped", "no power", "no water", "baby", "لا يعمل", "توقف", "انقطع"]
DISPUTE = ["lawyer", "refund", "compensation", "court", "محامي", "تعويض", "محكمة"]

LABELS = {
    Category.COOLING: ("cooling", "التكييف"),
    Category.ELECTRICAL: ("electrical", "الكهرباء"),
    Category.PLUMBING: ("plumbing", "السباكة"),
    Category.ACCESS: ("door or lift", "الأبواب أو المصعد"),
    Category.APPLIANCE: ("appliance", "الأجهزة المنزلية"),
    Category.PEST: ("pest control", "مكافحة الحشرات"),
    Category.OTHER: ("general", "الصيانة العامة"),
}


def contains_any(text: str, words: list[str]) -> bool:
    lowered = text.lower()
    for word in words:
        # Whole words for English ("ac" must not match "back"). Arabic joins prefixes such
        # as "al-" to the word, so a plain search works better there.
        if word.isascii():
            if re.search(rf"\b{re.escape(word)}\b", lowered):
                return True
        elif word in lowered:
            return True
    return False


def triage(text: str) -> TriageResult:
    category = next(
        (name for name, words in KEYWORDS.items() if contains_any(text, words)), Category.OTHER
    )
    arabic_letters = len(re.findall(r"[\u0600-\u06FF]", text))
    latin_letters = len(re.findall(r"[A-Za-z]", text))
    emergency = contains_any(text, EMERGENCY)
    if emergency:
        urgency = Urgency.EMERGENCY
    elif contains_any(text, HIGH):
        urgency = Urgency.HIGH
    else:
        urgency = Urgency.NORMAL
    label_en, label_ar = LABELS[category]
    return TriageResult(
        category=category,
        urgency=urgency,
        language=Language.AR if arabic_letters > latin_letters else Language.EN,
        summary_en=f"Tenant reports a {label_en} problem.",
        summary_ar=f"المستأجر يبلغ عن مشكلة في {label_ar}.",
        needs_human=emergency or contains_any(text, DISPUTE) or category == Category.OTHER,
    )


def write_reply(ticket: Ticket, toolbox: Toolbox) -> None:
    """Use the same tools as Claude, then fill in a fixed template."""
    tenant = toolbox.run("get_tenant_and_lease", {})
    name = tenant["name"].split()[0]
    if tenant["booked_visit"]:
        when = toolbox.ticket.booked_visit.starts_at
        toolbox.run(
            "submit_reply",
            {
                "body_en": f"Hello {name}, thank you for your message. Your visit is still booked "
                f"for {tenant['booked_visit']}.\n\nSakanDesk team",
                "body_ar": f"مرحباً {name}، شكراً لرسالتك. موعد الزيارة ما زال محجوزاً يوم "
                f"{arabic_time(when)}.\n\nفريق سكن ديسك",
            },
        )
        return
    slots = toolbox.run("find_free_slots", {"category": ticket.category})
    label_en, label_ar = LABELS[ticket.category]
    if slots:
        toolbox.run("propose_visit", {"slot_id": slots[0]["slot_id"]})
        when = toolbox.proposed_slot.starts_at
        plan_en = f"Our technician will visit on {slots[0]['starts_at_dubai']}."
        plan_ar = f"سيزوركم الفني يوم {arabic_time(when)}."
    else:
        plan_en = "Our team will contact you with a visit time."
        plan_ar = "سيتواصل معك فريقنا لتحديد موعد الزيارة."
    safety_en = safety_ar = ""
    if ticket.urgency == Urgency.EMERGENCY:
        safety_en = "If you feel unsafe, leave the area and call 997 for fire or 999 for police. "
        safety_ar = "إذا شعرت بالخطر، غادر المكان واتصل بالرقم 997 للحريق أو 999 للشرطة. "
    toolbox.run(
        "submit_reply",
        {
            "body_en": f"Hello {name}, {safety_en}thank you for telling us about the {label_en} "
            f"problem in unit {tenant['unit']}. {plan_en}\n\nSakanDesk team",
            "body_ar": f"مرحباً {name}، {safety_ar}شكراً لإبلاغنا عن مشكلة {label_ar} "
            f"في الوحدة {tenant['unit']}. {plan_ar}\n\nفريق سكن ديسك",
        },
    )


def arabic_time(when) -> str:
    days = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
    local = when.astimezone(DUBAI)
    return f"{days[local.weekday()]} {local:%d/%m} الساعة {local:%H:%M}"
