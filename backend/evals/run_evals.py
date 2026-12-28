"""Measure how well triage works.

Run from backend/:  python -m evals.run_evals
Without an API key this scores the keyword rules. With a key it scores Claude and costs money.
Unit tests ask "does the code work?". Evals ask "are the answers any good?".
"""

import json
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Base
from app.models import AIRun
from app.services.drafting import is_simple
from app.services.triage import triage_text

# Routing sends simple requests to the cheap model. It only works if sorting is right.
FIELDS = ["category", "urgency", "language", "needs_human"]


def main() -> None:
    cases = json.loads((Path(__file__).parent / "cases.json").read_text("utf-8"))
    engine = create_engine("sqlite://")  # A temporary database, only for counting cost.
    Base.metadata.create_all(engine)
    correct = dict.fromkeys(FIELDS, 0)
    missed_humans = 0
    routed = 0
    risky = 0

    with Session(engine) as session:
        for case in cases:
            result = triage_text(session, case["text"])
            wrong = []
            for field in FIELDS:
                if getattr(result, field) == case[field]:
                    correct[field] += 1
                else:
                    wrong.append(f"{field}: got {getattr(result, field)}, wanted {case[field]}")
            missed_humans += case["needs_human"] and not result.needs_human
            wanted = is_simple(case["urgency"], case["needs_human"])
            chosen = is_simple(result.urgency, result.needs_human)
            routed += chosen == wanted
            if chosen and not wanted:
                risky += 1
                wrong.append("RISKY: sent to the cheap model")
            if wrong:
                print(f"- {case['text'][:60]}\n    {'; '.join(wrong)}")
        cost = sum(run.cost_usd for run in session.query(AIRun))

    settings = get_settings()
    print(
        f"\nModel: {'keyword rules (demo mode)' if settings.demo_mode else settings.triage_model}"
    )
    for field in FIELDS:
        print(f"{field:<12} {correct[field]}/{len(cases)}")
    print(f"{'routing':<12} {routed}/{len(cases)}")
    print(f"Risky: difficult requests sent to the cheap model: {risky}")
    print(f"Missed cases that needed a person: {missed_humans}  (the most important number)")
    print(f"Cost: ${cost:.5f}")


if __name__ == "__main__":  # True when you run this file, False when another file imports it.
    main()
