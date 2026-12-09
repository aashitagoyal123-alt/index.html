#!/usr/bin/env python3
"""Refuse to publish the website if it breaks her rules.

    python3 website/check_site.py

Checks, per page: a title, a description, lang, exactly one h1, the credential line in the
footer, Tele-MANAS 14416, a skip link, and internal links that actually resolve. Then checks
the whole site for the things that must never appear: fees, a price, "licensed", a booking
button, or a contact form that would store what someone typed.

Exit code 1 on any failure, so a workflow can stop the deploy.
"""
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
PAGES = sorted(SITE.glob("*.html"))
# (pattern, label, negation_ok). A claim is fine when the copy is denying it: "I cannot call
# myself licensed" is the sentence we want, not the one to remove.
NEGATIONS = ("not ", "cannot", "can't", "never", "no ", "isn't", "without")
FORBIDDEN = [
    (re.compile(r"\blicensed\b", re.I), "'licensed' - she is a trainee", True),
    (re.compile(r"\bRCI[- ]registered\b", re.I), "'RCI-registered' - not yet true", True),
    (re.compile(r"₹\s?\d"), "a price - the practice has no fees", False),
    (re.compile(r"book (a )?(session|call|slot)", re.I), "a booking CTA - practice is full", True),
    (re.compile(r"<form", re.I), "a form - nothing here may store what someone typed", False),
    (re.compile(r"googleapis|fonts\.google|gtag|analytics\.js|fbq\(", re.I), "third-party script or font", False),
]
REQUIRED = [
    (re.compile(r"<title>.+?</title>", re.S), "a title"),
    (re.compile(r'name="description" content="[^"]{40,}"'), "a description of at least 40 characters"),
    (re.compile(r'<html lang="en"'), 'lang="en"'),
    (re.compile(r'class="skip"'), "a skip link"),
    (re.compile(r"14416"), "Tele-MANAS 14416"),
    (re.compile(r"Trainee Counselling Psychologist \(supervised\)"), "her credential line"),
]

def main() -> int:
    problems = []
    if not PAGES:
        print("no pages found")
        return 1
    for page in PAGES:
        html = page.read_text(encoding="utf-8")
        name = page.name
        for pattern, label in REQUIRED:
            if not pattern.search(html):
                problems.append(f"{name}: missing {label}")
        h1s = re.findall(r"<h1[ >]", html)
        if len(h1s) != 1:
            problems.append(f"{name}: {len(h1s)} h1 elements, expected exactly 1")
        for pattern, label, negation_ok in FORBIDDEN:
            for hit in pattern.finditer(html):
                if negation_ok:
                    before = html[max(0, hit.start() - 45):hit.start()].lower()
                    if any(n in before for n in NEGATIONS):
                        continue
                problems.append(f"{name}: contains {label} ({hit.group(0)[:40]!r})")
                break
        # internal links must resolve to a real file
        for href in re.findall(r'href="([^"]+)"', html):
            if href.startswith(("http", "#", "mailto:")):
                continue
            target = (page.parent / href).resolve()
            if not target.exists():
                problems.append(f"{name}: href {href!r} does not resolve")
        print(f"  {name:<18} {len(html):>6} bytes")

    if problems:
        print("\nFAIL")
        for p in problems:
            print("  -", p)
        return 1
    print(f"\nOK  {len(PAGES)} pages, no forbidden content, every link resolves.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
