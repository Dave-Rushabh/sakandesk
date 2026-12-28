"""Is the cheap model good enough to answer simple requests? Both models get the same ones.

Run from backend/:  python -m evals.run_replies
It needs a key and costs about 10 cents. Code checks the rules that a computer can check, and the
replies are printed too, because only a person can judge the tone.
"""

import re

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Base
from app.models import AIRun, Category, Ticket, Urgency
from app.seed import seed
from app.services.claude_client import AIResponseError
from app.services.drafting import run_agent
from app.services.tools import DUBAI, Toolbox

# The message, its type, and whether a technician should visit.
CASES = [
    ("What time does the swimming pool open on Fridays?", Category.OTHER, False),
    ("Am I allowed to keep a small cat in the apartment?", Category.OTHER, False),
    ("The hallway light bulb is gone, no rush", Category.ELECTRICAL, True),
    ("The fridge door handle is a bit loose. Not urgent.", Category.APPLIANCE, True),
    ("مصباح الشرفة لا يعمل، لا داعي للاستعجال", Category.ELECTRICAL, True),
]
ARABIC = re.compile(r"[\u0600-\u06ff]")
CLOCK = re.compile(r"\b\d{1,2}(:\d\d| ?[ap]\.?m\b)", re.IGNORECASE)


def problems(toolbox: Toolbox, needs_visit: bool) -> list[str]:
    english, arabic = toolbox.reply
    slot = toolbox.proposed_slot
    checks = {
        "a visit was wrongly suggested or forgotten": bool(slot) == needs_visit,
        "the visit time is missing": not slot
        or f"{slot.starts_at.astimezone(DUBAI):%H:%M}" in english,
        "it invents a time": bool(slot) or not CLOCK.search(english),
        "it talks about approval": not re.search("approv|suggest", english, re.IGNORECASE),
        "the English text contains Arabic": not ARABIC.search(english),
        "the Arabic text isn't Arabic": bool(ARABIC.search(arabic)),
        "the sign-off is missing": english.endswith("SakanDesk team")
        and arabic.endswith("فريق سكن ديسك"),
        "it is too long": len(english.split()) <= 110,
    }
    return [problem for problem, ok in checks.items() if not ok]


def main() -> None:
    settings = get_settings()
    if settings.demo_mode:
        raise SystemExit("This compares two Claude models, so it needs ANTHROPIC_API_KEY.")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    totals = []
    with Session(engine) as session:
        seed(session)
        home = session.scalars(select(Ticket)).first()
        for model in (settings.simple_draft_model, settings.draft_model):
            passed = 0
            # Send every case to this model, whatever routing would choose.
            settings.simple_draft_model = model
            for text, category, needs_visit in CASES:
                ticket = Ticket(
                    tenant_id=home.tenant_id, unit_id=home.unit_id, text=text,
                    category=category, urgency=Urgency.LOW, needs_human=False,
                )  # fmt: skip
                session.add(ticket)
                session.commit()
                toolbox = Toolbox(session, ticket)
                try:
                    run_agent(session, ticket, toolbox)
                    found = problems(toolbox, needs_visit)
                except AIResponseError as error:
                    found = [str(error)]
                passed += not found
                print(f"\n[{model}] {text}\n  {'; '.join(found) or 'passed'}")
                if toolbox.reply:
                    print("  > " + toolbox.reply[0].replace("\n", "\n  > "))
            runs = session.scalars(select(AIRun).where(AIRun.model == model)).all()
            cost = sum(run.cost_usd for run in runs) / len(CASES)
            seconds = sum(run.latency_ms for run in runs) / len(CASES) / 1000
            totals.append(f"{model:<20} {passed}/{len(CASES)}  ${cost:.5f}  {seconds:.1f} s")
    print("\nModel                passed  cost per reply  time per reply")
    print("\n".join(totals))


if __name__ == "__main__":
    main()
