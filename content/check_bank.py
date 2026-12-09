#!/usr/bin/env python3
"""Say how damaged the 30-day bank is, day by day.

    python3 content/check_bank.py            # summary
    python3 content/check_bank.py --day 4    # one day, with the exact cut points

Written because the bank was read out of a PDF by an extractor that clipped every slide at
roughly a hundred characters. Nothing crashed, so nothing noticed. This notices.

Exit code is 1 when anything is clipped, so a workflow can refuse to publish a broken carousel.
"""
import json
import re
import sys
from pathlib import Path

BANK = Path(__file__).resolve().parent / "bank.json"
END = tuple('.!?")\u201d\u2019')


def clipped_slides(day):
    out = []
    for raw in day.get("slides", []):
        body = re.sub(r"^Slide \d+:\s*", "", raw).strip()
        if not body or "|" in body:
            continue
        if not body.endswith(END):
            out.append((raw, len(body)))
    return out


def main() -> int:
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    days = bank.get("days", [])
    only = None
    if "--day" in sys.argv:
        only = int(sys.argv[sys.argv.index("--day") + 1])

    total = clipped = 0
    broken_days = 0
    for day in days:
        if only is not None and int(day["day"]) != only:
            continue
        hits = clipped_slides(day)
        total += len(day.get("slides", []))
        clipped += len(hits)
        if hits:
            broken_days += 1
        if only is not None or hits:
            print(f"day {day['day']:>2}  {len(hits)}/{len(day.get('slides', []))} clipped  — {day.get('topic', '')[:52]}")
            if only is not None:
                for raw, length in hits:
                    print(f"        [{length:>3} chars] …{raw[-46:]}")

    if only is None:
        print(f"\n{clipped} of {total} slides are clipped, across {broken_days} of {len(days)} days.")
        captions = [len(d.get("caption") or "") for d in days]
        print(f"captions run {min(captions)}–{max(captions)} characters — Instagram allows 2,200, so these are clipped too.")
        if clipped:
            print("\nThe bank needs a clean re-extraction from the source PDF. Until then, nothing")
            print("that uses these slides can be published without ending mid-sentence.")
    return 1 if clipped else 0


if __name__ == "__main__":
    sys.exit(main())
