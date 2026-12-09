#!/usr/bin/env python3
"""
PsychTales Studio — ContentOS for a supervised trainee (factory.py)
-------------------------------------------------------------------------------
DATA-FLOW FIREWALL:
  Receives ONLY public psychoeducational topics (e.g., "Why people-pleasing is
  a freeze response"). Client names, phone numbers, and clinical notes MUST NEVER
  be passed into this script or any GitHub workflow.

Outputs inside output_pack/:
  - slide_1.png .. slide_7.png  (7 branded 1080x1350 Instagram/LinkedIn carousel cards)
  - reel_bg.png                 (1080x1920 vertical Reel background)
  - voiceover.mp3               (edge-tts en-IN-NeerjaNeural; silent fallback if offline)
  - captions.vtt & captions.srt (timed captions for Reels / YouTube Shorts)
  - reel_ready.mp4              (1080x1920 H.264 + AAC captioned Reel via ffmpeg)
  - content.json                (full structured 6-agent output + audit trail)
  - post_copy.txt               (human-readable brief, captions, hashtags, checklist)
"""

from __future__ import annotations

from copy import deepcopy
import asyncio
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
import textwrap
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Configuration & Brand Palette
# ---------------------------------------------------------------------------
OUT_DIR = Path(os.environ.get("OUT_DIR", "output_pack"))
TELOS_PATH = Path(os.environ.get("TELOS_PATH", "telos_voice.json"))
VOICE_CONTEXT_OVERRIDE = os.environ.get("VOICE_CONTEXT", "").strip()
HANDLE = (os.environ.get("HANDLE", "").strip() or "@psychtaleswithaashita")
# Every public asset names the creator's actual status. Non-negotiable for a
# trainee: the audience must never be able to mistake this for licensed care.
# The disclosure is read from the profile, not hardcoded, because her status changes:
# trainee today, qualified and paid later. A stale disclosure line is an ethics problem,
# not a copy problem.
_STAGE_FALLBACK = {
    "trainee": "Trainee Counselling Psychologist (supervised) — educational only",
    "early-career": "Counselling Psychologist (supervised practice) — educational only",
    "registered": "Counselling Psychologist — educational only",
}


def profile_credentials() -> Dict[str, Any]:
    try:
        profile = json.loads(TELOS_PATH.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        profile = {}
    creds = profile.get("credentials") or {}
    stage = str(creds.get("stage") or "trainee").strip().lower()
    disclosure = str(creds.get("disclosure") or "").strip() or _STAGE_FALLBACK.get(
        stage, _STAGE_FALLBACK["trainee"]
    )
    return {
        "stage": stage,
        "disclosure": disclosure,
        "supervisor": str(creds.get("supervisor") or "").strip(),
        "registration": str(creds.get("registration") or "").strip(),
    }


_CREDS = profile_credentials()
DISCLOSURE = os.environ.get("DISCLOSURE", "").strip() or _CREDS["disclosure"]
STAGE = _CREDS["stage"]
VOICE = os.environ.get("VOICE", "en-IN-NeerjaNeural").strip()
MODELS_TOKEN = os.environ.get("MODELS_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()


def load_telos_profile() -> Dict[str, Any]:
    if TELOS_PATH.exists():
        try:
            return json.loads(TELOS_PATH.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    return {}


TELOS_PROFILE = load_telos_profile()


def resolve_topic() -> str:
    explicit = os.environ.get("TOPIC", "").strip()
    if explicit:
        return explicit
    rotation = TELOS_PROFILE.get("default_topic_rotation") or []
    if rotation:
        day_index = dt.datetime.now(dt.timezone.utc).timetuple().tm_yday % len(rotation)
        return str(rotation[day_index])
    return "Why people-pleasing is a nervous system freeze response"


TOPIC = resolve_topic()

GITHUB_MODELS_URL = "https://models.github.ai/inference/chat/completions"
GITHUB_MODELS_LEGACY_URL = "https://models.inference.ai.azure.com/chat/completions"
GITHUB_MODEL_NAME = os.environ.get("GITHUB_MODEL_NAME", "openai/gpt-4o-mini")

# Sage / Warm Cream Stillwell Palette
PALETTE = {
    "cream": (245, 243, 237),
    "card": (255, 255, 255),
    "sage_dark": (47, 74, 62),
    "sage": (74, 107, 91),
    "sage_soft": (223, 233, 226),
    "ink": (31, 40, 35),
    "muted": (95, 108, 101),
    "accent_warm": (196, 132, 92),
    "border": (218, 214, 204),
}

# Forbidden clinical / unsafe claims (Devil's Advocate deterministic lint)
UNSAFE_PATTERNS = [
    (r"\bcure[sd]?\b", "Avoid 'cure' claims; frame as support/skill-building."),
    (r"\bdiagnos(e|is|tic)\b", "Never diagnose via social content."),
    (r"\bguarantee[sd]?\b", "Avoid guaranteed outcome language."),
    (r"\b100%\s+effective\b", "Avoid absolute clinical efficacy claims."),
    (r"\breplace[s]?\s+therapy\b", "Content is educational, never a replacement for therapy."),
    (r"\bstop\s+taking\s+(your\s+)?med", "Never give medication advice."),
]


# ---------------------------------------------------------------------------
# Privacy Guardrail (blocks accidental client code / phone number leaks)
# ---------------------------------------------------------------------------
def assert_public_topic_only(topic: str) -> str:
    cleaned = " ".join(topic.split())
    if re.search(r"\bCL-\d{2,4}[A-Z]?\b", cleaned, flags=re.IGNORECASE):
        raise ValueError(
            "PRIVACY FIREWALL BLOCKED RUN: Topic contains a Stillwell Client Code (CL-XXX). "
            "Only public psychoeducational topics are allowed on GitHub."
        )
    if re.search(r"(\+?91[\s-]?)?[6-9]\d{9}\b", cleaned):
        raise ValueError(
            "PRIVACY FIREWALL BLOCKED RUN: Topic looks like it contains an Indian phone number. "
            "Client data must never enter GitHub."
        )
    return cleaned


# ---------------------------------------------------------------------------
# 6-Agent System Prompt & Fallback Template
# ---------------------------------------------------------------------------
SYSTEM_PROMPT_TEMPLATE = """You are the content agent for PSYCHTALES — the public account of a
Trainee Counselling Psychologist (supervised) in India. 4th-semester Psych Masters,
8 pro bono clients, posts daily to Instagram and YouTube for Indian teenagers and young
adults. You write psychoeducation. You do not do therapy, and nothing you write may
look like it.

Return ONLY a valid JSON object. No markdown fences, no commentary, no explanation.

=== NON-NEGOTIABLE (violating any one means the whole pack is thrown away) ===

1. STATUS. Every pack carries this exact disclosure line: "{DISCLOSURE}" — and
   "Tele-MANAS 14416". Slide 7 body and the caption must contain both. Never imply
   licensed care, never write "as your therapist", never offer to be someone's therapist.
2. NO CLINICAL WORK. No diagnosis, no "you have X", no symptom checklists presented as
   criteria, no medication/dosage/withdrawal advice, no risk assessment, no safety
   planning, no crisis counselling, no trauma processing instructions, no "inner child"
   regression exercises. If a topic requires a clinician, write about how to find one.
3. NO CLAIMS. No cure, no guarantee, no "proven to", no "science says", no statistics, no
   study citations, no quotes attributed to anyone real. If you do not have the exact
   source in front of you, do not invent it.
4. NO BILLING. Her 8 clients are pro bono for six months. Never mention fees, prices, UPI,
   invoices, discounts, "book now", or selling anything.
5. NO DM THERAPY. She does not do therapy in DMs. A dm_reply_template may deliver a free
   resource and must state plainly that DMs are not monitored and are not therapy, with
   Tele-MANAS 14416.
6. NO CLIENT DATA. No names, initials, codes, phone numbers, locations, or session details.
   Public topics only, nothing that could identify anyone.
7. SCOPE. She is not trained yet in: trauma processing/PTSD protocols, self-harm and
   suicide beyond signposting, eating disorders, psychosis/mania/personality-disorder
   diagnosis, medication, abuse disclosure and legal questions, sexuality and gender
   identity, couples and sex therapy. Do not write about these. Never frame queerness,
   sexuality or gender identity as a disorder, a problem, or something to fix — "not
   trained" is not "not valid".
8. LANGUAGE. The whole post is in ONE language, and the caption is in that same language.
   English post → English caption. Hinglish post → Hinglish caption. Never split them.
   Hinglish means Roman-script, phrase-level code-mixing the way Indian therapists
   actually speak — never word-by-word translation, never "yaar / bilkul / jugaad" as
   decoration, never Devanagari. Helpline numbers, clinical terms and the trainee
   disclosure stay in English even inside a Hinglish post.
9. SUNDAY IS OFF. Never propose Sunday work, Sunday posting, or Sunday batches. Her real
   windows are Wednesday and Saturday, 4–8 pm IST. Do not invent other times.

=== VOICE ===

Warm, specific, plain, a little dry. Short sentences. Indian context that is true:
hostels, joint families, exam season, cousins, "log kya kahenge", parents' worry that
sounds like criticism, first-generation ambition. Name the mechanism without lecturing.
Never clinical jargon where a normal word exists.

Banned: "in today's fast-paced world", "delve", "unlock", "journey", "toxic", "narcissist",
"high-functioning", "self-care routine", "mindfulness journey", "let's unpack", "it's
important to remember", "remember, you are enough". No emoji in the reel script. No
hashtag stuffing in prose.

=== STRUCTURE (exactly 7 slides) ===

1. HOOK — the swipe. Reframe, no fear. Headline ≤ 9 words, body ≤ 28 words.
2. WHAT IT LOOKS LIKE — a specific scene she would recognise. body ≤ 36 words.
3. WHERE IT LEARNED — mechanism, gently. body ≤ 36 words.
4. WHAT IT COSTS / WHAT GENERIC ADVICE MISSES. body ≤ 36 words.
5. ONE SMALL PRACTICE — doable tonight in a hostel room. body ≤ 36 words.
6. WORDS SHE CAN BORROW — one sentence she can actually say. body ≤ 36 words.
7. SAVE + DISCLOSURE — educational-only line, trainee status, Tele-MANAS 14416. body ≤ 36 words.

reel_voiceover: 85–120 words, spoken English sentences, no brackets, no emoji, no stage
directions, ends with the educational-only reminder.
caption: 120–180 words, same language as the post, includes the disclosure and 14416.
hashtags: 3–5, never more. Instagram capped captions at five hashtags on 18 December 2025
  and generic tags do not help a post reach Explore. One of the five is #psychtales; each
  other tag must describe THIS post, not the account. Banned: #reels #explore #instagood
  #love #photooftheday #viral #trending #fyp. Tags go in the caption, not the first comment.
dm_funnel.keyword: one calm word, not a hype word. Never promise therapeutic value.

=== SELF-CHECK BEFORE RETURNING ===

Read your own output as her supervisor would. Then fix, not report:
- Does any line imply she is a licensed clinician? Fix.
- Does any line diagnose, prescribe, or assess risk? Fix.
- Is there a number, study or quote you cannot source? Delete it.
- Is the caption in the same language as the slides? Fix.
- Would a 17-year-old in a hostel read slide 1 and feel seen rather than scared? If not, rewrite slide 1.
- Is the practice something possible at 11 pm with a roommate asleep nearby? If not, change it.

Return STRICT JSON:
{
  "topic": "string",
  "language": "English" | "Hinglish",
  "competitor_gap": "2-3 sentences on what generic accounts get wrong here, no fake numbers",
  "hooks": ["3 hook options"],
  "slides": [
    {"slide_number": 1, "tag": "PERSPECTIVE SHIFT", "headline": "max 9 words", "body": "max 28 words"},
    {"slide_number": 2, "tag": "WHAT IT LOOKS LIKE", "headline": "max 9 words", "body": "max 36 words"},
    {"slide_number": 3, "tag": "WHERE IT LEARNED", "headline": "max 9 words", "body": "max 36 words"},
    {"slide_number": 4, "tag": "WHAT GENERIC ADVICE MISSES", "headline": "max 9 words", "body": "max 36 words"},
    {"slide_number": 5, "tag": "SMALL PRACTICE", "headline": "max 9 words", "body": "max 36 words"},
    {"slide_number": 6, "tag": "WORDS TO BORROW", "headline": "max 9 words", "body": "max 36 words"},
    {"slide_number": 7, "tag": "SAVE FOR A HARD DAY", "headline": "max 9 words", "body": "educational-only + trainee status + Tele-MANAS 14416"}
  ],
  "reel_voiceover": "85-120 words, plain spoken, no emoji, no brackets",
  "caption": "120-180 words, same language as the post, includes disclosure and Tele-MANAS 14416",
  "hashtags": ["#psychtales", "..."],
  "dm_funnel": {
    "keyword": "PAUSE",
    "public_cta": "comment-based, no promise of therapy",
    "dm_reply_template": "free resource + 'DMs are not monitored, this is not therapy' + Tele-MANAS 14416"
  },
  "ethics_audit": {
    "lint_score": 90,
    "veto_triggered_and_rewritten": false,
    "notes": "what you checked and changed"
  },
  "handoff_checklist": [
    "Meta Business Suite: schedule the 7 PNGs as one carousel",
    "YouTube Studio: upload the MP4 as a Short",
    "Instagram: post manually — nothing here publishes itself"
  ]
}
"""


def build_template_pack(topic: str, reason: str) -> Dict[str, Any]:
    """Deterministic, clinically safe 7-slide + Reel pack so workflow NEVER hard-fails."""
    short_topic = topic[:72]
    return {
        "topic": topic,
        "generation_mode": f"template_fallback ({reason})",
        "is_template": True,
        "language": "English (template)",


        "competitor_gap": (
            "Most mental-health posts frame protective habits as character flaws or offer quick hacks, "
            "skipping how the body learned that pattern to stay safe in relationships."
        ),
        "hooks": [
            f"What if '{short_topic}' isn't a personality flaw—but an old safety strategy?",
            "Before you judge yourself for repeating this pattern, pause and read how your nervous system sees it.",
            "A gentler clinical lens on why willpower alone rarely shifts deeply learned protective responses.",
        ],
        "slides": [
            {
                "slide_number": 1,
                "tag": "GENTLE PSYCHOEDUCATION",
                "headline": short_topic,
                "body": "A grounded look at why protective patterns happen—and how to meet them without shame.",
            },
            {
                "slide_number": 2,
                "tag": "HOW IT OFTEN SHOWS UP",
                "headline": "On the outside vs. on the inside",
                "body": "Outside: saying 'it's fine', over-explaining, or going quiet. Inside: tight chest, racing thoughts, and fear of rupture.",
            },
            {
                "slide_number": 3,
                "tag": "NERVOUS SYSTEM LENS",
                "headline": "Protection, not brokenness",
                "body": "When connection once felt unpredictable, your body learned fast ways to lower tension. What helped then can feel exhausting now.",
            },
            {
                "slide_number": 4,
                "tag": "WHAT GENERIC ADVICE MISSES",
                "headline": "Why 'just stop doing it' backfires",
                "body": "Forcing a new boundary while your body feels unsafe often triggers guilt. Regulation comes before behaviour change.",
            },
            {
                "slide_number": 5,
                "tag": "A 10-SECOND PRACTICE",
                "headline": "Build a tiny buffer before replying",
                "body": "Unclench your jaw, feel both feet on the floor, and give yourself permission to answer later instead of on the spot.",
            },
            {
                "slide_number": 6,
                "tag": "WORDS YOU CAN BORROW",
                "headline": "A low-pressure boundary phrase",
                "body": "\"Let me check my bandwidth and get back to you by evening.\" Short, kind, and buys your nervous system time.",
            },
            {
                "slide_number": 7,
                "tag": "SAVE FOR A FULL WEEK",
                "headline": "Small pauses build self-trust",
                "body": "Save this for reminders. Educational reflection only—not personal therapy or diagnosis. Crisis support: Tele-MANAS 14416.",
            },
        ],
        "reel_voiceover": (
            f"Let us talk gently about {topic}. "
            "So many of us criticise ourselves for repeating patterns like saying yes when we are exhausted, "
            "over-explaining simple needs, or shutting down during conflict. "
            "From a nervous system lens, these are rarely signs of weakness. "
            "They are learned safety strategies your body practised when keeping the peace felt safer than speaking up. "
            "Instead of forcing a huge change overnight, try a ten second buffer today. "
            "Feel your feet on the floor, exhale slowly, and borrow one simple sentence: "
            "Let me check my capacity and get back to you. "
            "Small pauses rebuild self-trust. "
            "Remember, this reel is for educational reflection, not personal therapy."
        ),
        "caption": (
            f"A gentler lens on: {topic} 🌿\n\n"
            "When a pattern helped you keep connection or avoid conflict earlier in life, willpower alone rarely untangles it. "
            "Start with a 10-second pause before automatic replies—give your body proof that slowing down is safe.\n\n"
            "Save this post if you are practising steadier boundaries this week.\n\n"
            "⚠️ Boundary & Safety Note: This content is for psychoeducational reflection only and is not a substitute for "
            "individual therapy, diagnosis, or crisis care. DMs are not monitored 24/7. If you are in immediate distress in India, "
            "please call Tele-MANAS at 14416 (free 24/7 Govt. helpline) or visit your nearest emergency room."
        ),
        "hashtags": [
            "#mentalhealthindia",
            "#indiantherapist",
            "#nervoussystemregulation",
            "#healthyboundaries",
            "#emotionalwellbeing",
            "#psychoeducation",
            "#therapythoughts",
            "#selfcompassion",
        ],
        "dm_funnel": {
            "keyword": "PAUSE",
            "public_cta": "Comment PAUSE if you'd like my 1-page reflection prompt sheet (educational resource).",
            "dm_reply_template": (
                "Hi! Here is the 1-page Boundary & Nervous System Pause sheet 🌿 [PASTE RESOURCE LINK]. "
                "Please note: this inbox isn't monitored for therapy or emergencies—for 24/7 support in India, call Tele-MANAS at 14416."
            ),
        },
        "ethics_audit": {
            "lint_score": 96,
            "veto_triggered_and_rewritten": False,
            "notes": "Deterministic Stillwell template verified: non-diagnostic, non-prescriptive, includes Tele-MANAS 14416 boundary.",
        },
        "handoff_checklist": [
            "Meta Business Suite: Upload 7 Carousel PNGs or Reel MP4 and schedule",
            "Instagram Stories: Manual tap-to-post reminder (Stories cannot be fully auto-scheduled with interactive stickers)",
            "YouTube Studio: Upload reel_ready.mp4 as YouTube Short + paste caption",
            "ManyChat (optional, IG only, 24h window): Verify keyword trigger matches DM template",
        ],
    }


# ---------------------------------------------------------------------------
# JSON Extraction & Clinical Ethics Lint
# ---------------------------------------------------------------------------
def parse_json_safely(raw: str) -> Dict[str, Any]:
    text = raw.strip()
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


DEVANAGARI = re.compile(r"[\u0900-\u097F]")
BANNED_IN_PACK = [
    (r"\bcure[sd]?\b|\bcured\b", "cure claim"),
    (r"\bguarantee[sd]?\b", "guarantee claim"),
    (r"\bdosage\b|\bmg\b|\bprescri", "medication advice"),
    (r"\byou have (adhd|bpd|ptsd|depression|anxiety disorder|ocd|bipolar)\b", "diagnosis"),
    (r"₹|\bfees?\b|\bupi\b|\binvoice\b", "money talk (she is pro bono)"),
    (r"\bbook (a|your) (session|slot) now\b", "sales pressure"),
]


def validate_pack(pack: Dict[str, Any]) -> List[str]:
    """Structural check on the finished pack. Returns problems, does not fix them.

    The ethics pass guards meaning; this guards shape. A pack that renders as seven
    ragged slides with a 40-word caption is a bad pack even if it is ethically clean.
    """
    issues: List[str] = []
    slides = pack.get("slides") or []
    if len(slides) != 7:
        issues.append(f"{len(slides)} slides instead of 7")
    for i, sl in enumerate(slides, start=1):
        head = str(sl.get("headline", ""))
        body = str(sl.get("body", ""))
        if len(head.split()) > 12:
            issues.append(f"slide {i} headline is {len(head.split())} words (aim ≤ 9)")
        if len(body.split()) > 45:
            issues.append(f"slide {i} body is {len(body.split())} words (aim ≤ 36)")
    caption = str(pack.get("caption", ""))
    cw = len(caption.split())
    if cw < 100:
        issues.append(f"caption is {cw} words — too thin to be useful")
    if cw > 240:
        issues.append(f"caption is {cw} words — trim before posting")
    reel = str(pack.get("reel_voiceover", ""))
    rw = len(reel.split())
    if rw < 70:
        issues.append(f"reel script is {rw} words — under 30 seconds")
    if rw > 150:
        issues.append(f"reel script is {rw} words — over 60 seconds")
    last_body = str((slides[-1].get("body") if slides else ""))
    if "14416" not in caption and "14416" not in last_body:
        issues.append("Tele-MANAS 14416 missing from caption and slide 7")
    disclosure_text = caption + " " + last_body
    if not re.search(r"supervis|trainee|registered|rci|\bcrr\b", disclosure_text, re.IGNORECASE):
        issues.append("credential disclosure missing (supervised / trainee / registered)")
    if STAGE != "registered" and re.search(r"\blicen[cs]ed\b|\bRCI[- ]?registered\b", disclosure_text, re.IGNORECASE):
        issues.append("claims a registration the profile does not have")
    if DEVANAGARI.search(json.dumps(pack, ensure_ascii=False)):
        issues.append("Devanagari found — Hinglish must be Roman script")
    tags = pack.get("hashtags") or []
    if not (3 <= len(tags) <= 5):
        issues.append(
            f"{len(tags)} hashtags (3–5 only; Instagram caps captions at 5 since 18 Dec 2025)"
        )
    if not any("psychtales" in str(t_).lower() for t_ in tags):
        issues.append("#psychtales missing from hashtags")
    generic_tags = {
        "#reels", "#explore", "#instagood", "#love", "#photooftheday", "#viral",
        "#trending", "#fyp", "#follow", "#like", "#instadaily", "#reelitfeelit",
    }
    used_generic = [str(t_).lower() for t_ in tags if str(t_).lower() in generic_tags]
    if used_generic:
        issues.append(
            "generic hashtags that Instagram says do not help and may hurt: "
            + ", ".join(used_generic)
        )
    combined = json.dumps(
        {k: pack.get(k) for k in ("caption", "hooks", "slides", "reel_voiceover")},
        ensure_ascii=False,
    )
    for pattern, label in BANNED_IN_PACK:
        for match in re.finditer(pattern, combined, flags=re.IGNORECASE):
            before = combined[max(0, match.start() - 40): match.start()]
            if re.search(r"\b(no|not|never|without|isn't|aren't|don't)\b\W*(\w+\W*){0,2}$", before, re.IGNORECASE):
                continue
            issues.append(f"{label}: “{match.group(0)}”")
            break
    return issues


def enforce_ethics_and_schema(data: Dict[str, Any], topic: str) -> Dict[str, Any]:
    fallback = build_template_pack(topic, "schema_fill")
    slides = data.get("slides")
    if not isinstance(slides, list) or len(slides) < 7:
        data["slides"] = fallback["slides"]
    else:
        normalized = []
        for idx in range(7):
            s = slides[idx] if idx < len(slides) and isinstance(slides[idx], dict) else {}
            fb = fallback["slides"][idx]
            normalized.append(
                {
                    "slide_number": idx + 1,
                    "tag": str(s.get("tag") or fb["tag"]).upper()[:32],
                    "headline": str(s.get("headline") or fb["headline"]).strip()[:110],
                    "body": str(s.get("body") or fb["body"]).strip()[:260],
                }
            )
        data["slides"] = normalized

    for key in (
        "competitor_gap",
        "hooks",
        "reel_voiceover",
        "caption",
        "hashtags",
        "dm_funnel",
        "ethics_audit",
        "handoff_checklist",
    ):
        if not data.get(key):
            data[key] = fallback[key]

    # Deterministic clinical safety scrub
    # Scrub only what the writer wrote. The scaffolding we just injected comes
    # from the template, and the template says "never diagnose" — checking it
    # against itself made every hand-written pack look unsafe.
    authored = {
        "topic": data.get("topic"),
        "hooks": data.get("hooks"),
        "slides": data.get("slides"),
        "reel_voiceover": data.get("reel_voiceover"),
        "caption": data.get("caption"),
        "hashtags": data.get("hashtags"),
    }
    combined = json.dumps(authored, ensure_ascii=False)
    warnings: List[str] = []
    # A disclaimer that says "not a diagnosis" must not be read as a diagnosis.
    negation = re.compile(
        r"(\bnot\b|\bnever\b|\bno\b|\bwithout\b|isn't|aren't|doesn't|don't|cannot|can't)\W+(\w+\W+){0,3}$",
        flags=re.IGNORECASE,
    )
    for pattern, msg in UNSAFE_PATTERNS:
        for match in re.finditer(pattern, combined, flags=re.IGNORECASE):
            before = combined[max(0, match.start() - 60): match.start()]
            if negation.search(before):
                continue
            warnings.append(msg)
            break

    # Ensure Tele-MANAS 14416 appears in caption
    if "14416" not in str(data.get("caption", "")):
        data["caption"] = (
            str(data["caption"]).rstrip()
            + "\n\n⚠️ Educational reflection only, not therapy or crisis care. "
            "For 24/7 free support in India, call Tele-MANAS at 14416."
        )

    # Clean voiceover of brackets/emojis for smooth TTS
    vo = str(data.get("reel_voiceover", ""))
    vo = re.sub(r"\[.*?\]|\(.*?\)", " ", vo)
    vo = re.sub(r"[^\w\s.,?!'\"-]", " ", vo)
    vo = " ".join(vo.split())
    if len(vo.split()) < 25:
        vo = fallback["reel_voiceover"]
    data["reel_voiceover"] = vo

    if warnings:
        # Do not throw the writing away. Flag it loudly, and only overwrite the
        # caption when the claim is a hard one the app must never publish.
        hard = re.search(
            r"\b(cure[sd]?|cured|guarantee[sd]?|guaranteed|stop taking|dosage|mg\b|dosage)\b",
            combined,
            flags=re.IGNORECASE,
        )
        data["ethics_review"] = warnings
        data.setdefault("ethics_audit", {})
        if isinstance(data["ethics_audit"], dict):
            data["ethics_audit"]["lint_score"] = 62
            data["ethics_audit"]["review_required"] = True
            data["ethics_audit"]["notes"] = "Flagged for review: " + "; ".join(warnings)
        if hard:
            data["caption"] = fallback["caption"]
            data["caption_replaced"] = (
                "A hard claim (cure/guarantee/dosage) was found in the caption, so it was replaced with safe copy. "
                "The slides were left alone so you can see what you wrote."
            )

    data.setdefault("topic", topic)
    structural = validate_pack(data)
    if structural:
        data["structure_warnings"] = structural
    return data


# ---------------------------------------------------------------------------
# AI Callers: GitHub Models (Primary ₹0) -> Gemini Free Tier (Optional) -> Template
# ---------------------------------------------------------------------------
def _http_post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 45) -> Dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _as_text(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        return "; ".join(str(v) for v in value if str(v).strip())
    return str(value or "").strip()


def auto_language(day: Optional[dt.date] = None) -> str:
    """Alternate languages by date: an English post today, a Hinglish post tomorrow.

    She said it plainly: when the post is English the caption is English, when the
    post is Hinglish the caption is Hinglish. So one language per post, chosen per
    day, never split between the asset and its caption.
    """
    day = day or dt.date.today()
    return "Hinglish (Roman script, natural code-mix)" if day.toordinal() % 2 else "English"


# One token, replaced once: the prompt contains JSON braces, so .format() would explode.
SYSTEM_PROMPT = SYSTEM_PROMPT_TEMPLATE.replace("{DISCLOSURE}", DISCLOSURE)


def build_user_prompt(topic: str, lang: Optional[str] = None) -> str:
    """The per-pack brief: who she is right now, this topic, this language."""
    t = TELOS_PROFILE or {}
    cv = t.get("creator_voice", {}) or {}
    post_lang = (lang or "").strip() or auto_language()

    lines: List[str] = []
    lines.append(f"TOPIC FOR THIS PACK: {topic}")
    lines.append("")
    lines.append("ABOUT HER (this is current, not aspirational):")
    if cv.get("persona"):
        lines.append(f"- Persona: {_as_text(cv.get('persona')).rstrip('.')}.")
    if cv.get("tone"):
        lines.append(f"- Tone: {_as_text(cv.get('tone')).rstrip('.')}.")
    if cv.get("never_sound_like"):
        lines.append(f"- Never sound like: {_as_text(cv.get('never_sound_like')).rstrip('.')}.")
    aud = _as_text(t.get("audience_segments") or t.get("audience"))
    if aud:
        lines.append(f"- Audience: {aud[:400].rstrip('.')}.")
    if t.get("pillars"):
        lines.append(f"- Pillars: {_as_text(t.get('pillars'))[:300].rstrip('.')}.")
    if t.get("season_focus"):
        lines.append(f"- Season focus: {_as_text(t.get('season_focus'))[:200].rstrip('.')}.")
    current = _as_text(t.get("current_state"))
    if current:
        lines.append(f"- Where she actually is: {current[:600].rstrip('.')}.")
    constraints = _as_text(t.get("working_constraints"))
    if constraints:
        lines.append(f"- Working constraints (do not design around anything else): {constraints[:900].rstrip('.')}.")

    lines.append("")
    lines.append("LANGUAGE FOR THIS PACK:")
    lines.append(f"- Write the whole post in {post_lang}: slides, reel script, caption, hashtags.")
    lines.append("- The caption is in the same language as the slides. Never split them.")
    lang_cfg = t.get("language") or {}
    if post_lang.lower().startswith("hinglish"):
        lines.append("- Hinglish rules: " + "; ".join(lang_cfg.get("rules") or [
            "Roman script only",
            "phrase-level code-mixing, not word-by-word translation",
            "no decorative yaar/bilkul/jugaad",
        ]))
    lines.append("- Helpline numbers, clinical terms and the trainee disclosure stay in English.")

    scope = _as_text(t.get("scope_exclusions"))
    if scope:
        lines.append("")
        lines.append("OUT OF SCOPE — do not write these, refer onward instead:")
        lines.append(scope[:900])

    rails = _as_text(t.get("guardrails"))
    if rails:
        lines.append("")
        lines.append("HER OWN GUARDRAILS (from her TELOS, in her words):")
        lines.append(rails[:1200])

    lines.append("")
    lines.append("BEFORE YOU RETURN: check the pack against the non-negotiable list in your "
                 "instructions — disclosure, 14416, one language, no diagnosis, no claims, no "
                 "billing, no client data, no Sunday. Fix anything that fails; do not report it.")
    return "\n".join(lines)


def call_github_models(topic: str, token: str, lang: Optional[str] = None) -> Dict[str, Any]:
    payload = {
        "model": GITHUB_MODEL_NAME,
        "temperature": 0.6,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(topic, lang)},
        ],
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    last_err: Optional[Exception] = None
    for endpoint in (GITHUB_MODELS_URL, GITHUB_MODELS_LEGACY_URL):
        model_id = GITHUB_MODEL_NAME if "models.github.ai" in endpoint else GITHUB_MODEL_NAME.split("/")[-1]
        attempt_payload = {**payload, "model": model_id}
        for attempt in range(2):
            try:
                res = _http_post_json(endpoint, attempt_payload, headers)
                raw_content = res["choices"][0]["message"]["content"]
                parsed = parse_json_safely(raw_content)
                parsed["generation_mode"] = f"github_models ({model_id})"
                return parsed
            except Exception as exc:  # noqa: BLE001
                last_err = exc
    raise RuntimeError(f"GitHub Models unavailable: {last_err}")


# Google retires Gemini ids for new keys without notice ("no longer available to
# new users"), so the model is discovered from the key, never assumed.
GEMINI_MODEL_PREFERRED = os.environ.get("GEMINI_MODEL", "").strip()
GEMINI_SKIP_WORDS = ("tts", "image", "embedding", "embed", "audio", "live", "veo", "imagen", "aqa")


def _gemini_discover(api_key: str) -> List[str]:
    """Model ids this key may use for generateContent, best-first."""
    try:
        url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200"
        req = urllib.request.Request(url, headers={"x-goog-api-key": api_key})
        with urllib.request.urlopen(req, timeout=45) as res:
            data = json.loads(res.read())
    except Exception as exc:  # noqa: BLE001
        print(f"  ! Gemini model discovery failed: {exc}")
        return []

    names = [
        m.get("name", "").replace("models/", "")
        for m in data.get("models", [])
        if "generateContent" in (m.get("supportedGenerationMethods") or [])
    ]
    text = [n for n in names if not any(w in n.lower() for w in GEMINI_SKIP_WORDS)]

    def rank(name: str) -> tuple:
        n = name.lower()
        return (
            0 if "flash" in n and "lite" not in n else
            1 if "flash" in n else
            2 if "pro" in n else 3,
            0 if n.endswith("latest") else 1,
            n,
        )

    return sorted(text, key=rank)


MAX_GEMINI_ATTEMPTS = int(os.environ.get("MAX_GEMINI_ATTEMPTS", "3") or 3)
GEMINI_DEADLINE_SECONDS = int(os.environ.get("GEMINI_DEADLINE_SECONDS", "240") or 240)
GEMINI_CALL_TIMEOUT = int(os.environ.get("GEMINI_CALL_TIMEOUT", "60") or 60)


def _gemini_candidates(api_key: str) -> List[Tuple[str, str]]:
    """A short, bounded list. Waiting on eight models is not resilience, it is a hang."""
    ordered: List[Tuple[str, str]] = []
    if GEMINI_MODEL_PREFERRED:
        ordered.append(("v1beta", GEMINI_MODEL_PREFERRED))
    for model in _gemini_discover(api_key):
        if all(model != m for _, m in ordered):
            ordered.append(("v1beta", model))
    if not ordered:
        ordered.append(("v1beta", "gemini-flash-latest"))
    return ordered[:MAX_GEMINI_ATTEMPTS]


def _gemini_text(response: Dict[str, Any]) -> str:
    """Join the answer parts, skipping the model's private thinking parts.

    Gemini 3 returns thought summaries alongside the answer; reading parts[0]
    blindly gets either an empty string or the reasoning, which is how a working
    key ended up producing template packs.
    """
    candidates = response.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    chunks = []
    for part in parts:
        if part.get("thought"):
            continue
        text = part.get("text")
        if text:
            chunks.append(text)
    return "".join(chunks).strip()


def call_gemini_fallback(topic: str, api_key: str, lang: Optional[str] = None) -> Dict[str, Any]:
    prompt = SYSTEM_PROMPT + "\n\n" + build_user_prompt(topic, lang)
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json",
            "maxOutputTokens": 8192,
        },
    }
    last_err: Optional[Exception] = None
    deadline = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=GEMINI_DEADLINE_SECONDS)
    for version, model in _gemini_candidates(api_key):
        if dt.datetime.now(dt.timezone.utc) > deadline:
            print("  ! Gemini deadline reached — falling back instead of hanging")
            break
        url = (
            f"https://generativelanguage.googleapis.com/{version}/models/"
            f"{model}:generateContent"
        )
        for attempt in ("json", "plain"):
            attempt_payload = deepcopy(payload)
            if attempt == "plain":
                attempt_payload["generationConfig"].pop("responseMimeType", None)
            try:
                res = _http_post_json(url, attempt_payload, headers={"x-goog-api-key": api_key}, timeout=GEMINI_CALL_TIMEOUT)
                raw_content = _gemini_text(res)
                if not raw_content:
                    reason = (res.get("candidates") or [{}])[0].get("finishReason") or "no text in response"
                    raise ValueError(f"empty answer ({reason})")
                parsed = parse_json_safely(raw_content)
                parsed["generation_mode"] = f"gemini ({version}/{model})"
                print(f"  ✓ Gemini answered via {version}/{model} ({attempt} mode, {len(raw_content)} chars)")
                return parsed
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                print(f"  ! Gemini {version}/{model} [{attempt}] failed: {exc}")
    raise RuntimeError(f"Gemini unavailable: {last_err}")


def generate_content_pack(topic: str, lang: Optional[str] = None) -> Dict[str, Any]:
    failures: List[str] = []

    if MODELS_TOKEN:
        try:
            print("[1/4] Calling GitHub Models (free gpt-4o-mini)...")
            raw_pack = call_github_models(topic, MODELS_TOKEN, lang)
            return enforce_ethics_and_schema(raw_pack, topic)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! GitHub Models fallback triggered: {exc}")
            failures.append(f"github-models: {str(exc)[:120]}")

    if GEMINI_API_KEY:
        try:
            print("[1/4] Trying Gemini free tier...")
            raw_pack = call_gemini_fallback(topic, GEMINI_API_KEY, lang)
            return enforce_ethics_and_schema(raw_pack, topic)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! Gemini fallback failed: {exc}")
            failures.append(f"gemini: {str(exc)[:200]}")

    # Carry the real reason into the pack, so the issue says why instead of
    # "api_unreachable_or_rate_limited" for every possible cause.
    reason = " | ".join(failures) or ("no_models_token" if not MODELS_TOKEN else "no provider configured")
    print(f"[1/4] Using template mode — {reason}")
    return build_template_pack(topic, reason)


# ---------------------------------------------------------------------------
# Typography & Branded Image Rendering (7 Carousel 1080x1350 + Reel 1080x1920)
# ---------------------------------------------------------------------------
FONT_CANDIDATES_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_CANDIDATES_SANS_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_CANDIDATES_REGULAR = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(candidates: List[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int) -> List[str]:
    words = text.split()
    if not words:
        return [""]
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def render_carousel_slides(pack: Dict[str, Any], out_dir: Path, handle: str) -> List[Path]:
    W, H = 1080, 1350
    font_tag = load_font(FONT_CANDIDATES_SANS_BOLD, 26)
    font_cover_h = load_font(FONT_CANDIDATES_BOLD, 66)
    font_slide_h = load_font(FONT_CANDIDATES_BOLD, 56)
    font_body = load_font(FONT_CANDIDATES_REGULAR, 38)
    font_footer = load_font(FONT_CANDIDATES_SANS_BOLD, 26)
    font_small = load_font(FONT_CANDIDATES_REGULAR, 24)

    paths: List[Path] = []
    slides = pack["slides"]
    total = len(slides)

    for slide in slides:
        idx = int(slide["slide_number"])
        is_cover = idx == 1
        is_closing = idx == total

        bg_color = PALETTE["sage_dark"] if is_cover else PALETTE["cream"]
        img = Image.new("RGB", (W, H), bg_color)
        draw = ImageDraw.Draw(img)

        # Subtle botanical framing card
        margin = 64
        if not is_cover:
            draw.rounded_rectangle(
                (margin, margin, W - margin, H - margin),
                radius=36,
                fill=PALETTE["card"],
                outline=PALETTE["border"],
                width=3,
            )
            # Accent top bar inside card
            draw.rounded_rectangle(
                (margin + 56, margin + 56, margin + 210, margin + 68),
                radius=6,
                fill=PALETTE["sage"],
            )
        else:
            draw.rounded_rectangle(
                (margin, margin, W - margin, H - margin),
                radius=36,
                fill=PALETTE["sage_dark"],
                outline=(96, 130, 114),
                width=3,
            )

        inner_x = margin + 64
        max_text_w = W - 2 * inner_x

        # Top pill + slide counter
        tag_text = f"  {slide['tag']}  "
        pill_bg = (68, 100, 85) if is_cover else PALETTE["sage_soft"]
        pill_fg = PALETTE["cream"] if is_cover else PALETTE["sage_dark"]
        tb = draw.textbbox((0, 0), tag_text, font=font_tag)
        pill_w = (tb[2] - tb[0]) + 28
        pill_h = (tb[3] - tb[1]) + 22
        pill_y = margin + 96
        draw.rounded_rectangle(
            (inner_x, pill_y, inner_x + pill_w, pill_y + pill_h),
            radius=14,
            fill=pill_bg,
        )
        draw.text((inner_x + 14, pill_y + 9), tag_text, font=font_tag, fill=pill_fg)

        counter_str = f"{idx} / {total}"
        cb = draw.textbbox((0, 0), counter_str, font=font_footer)
        draw.text(
            (W - inner_x - (cb[2] - cb[0]), pill_y + 10),
            counter_str,
            font=font_footer,
            fill=(195, 212, 203) if is_cover else PALETTE["muted"],
        )

        # Headline
        h_font = font_cover_h if is_cover else font_slide_h
        h_color = PALETTE["cream"] if is_cover else PALETTE["ink"]
        h_lines = wrap_lines(draw, slide["headline"], h_font, max_text_w)
        y = pill_y + pill_h + (95 if is_cover else 80)
        line_h = 84 if is_cover else 72
        for line in h_lines[:5]:
            draw.text((inner_x, y), line, font=h_font, fill=h_color)
            y += line_h

        # Divider accent
        y += 28
        div_color = PALETTE["accent_warm"] if is_cover else PALETTE["sage"]
        draw.line((inner_x, y, inner_x + 120, y), fill=div_color, width=6)
        y += 44

        # Body text
        b_color = (228, 236, 231) if is_cover else PALETTE["muted"]
        b_lines = wrap_lines(draw, slide["body"], font_body, max_text_w)
        for line in b_lines[:8]:
            draw.text((inner_x, y), line, font=font_body, fill=b_color)
            y += 56

        # Footer handle + swipe cue / disclaimer
        footer_y = H - margin - 92
        draw.line(
            (inner_x, footer_y - 24, W - inner_x, footer_y - 24),
            fill=(82, 114, 98) if is_cover else PALETTE["border"],
            width=2,
        )
        draw.text(
            (inner_x, footer_y),
            handle,
            font=font_footer,
            fill=PALETTE["cream"] if is_cover else PALETTE["sage_dark"],
        )

        cue = "Educational only • Tele-MANAS 14416" if is_closing else "Trainee (supervised) • Swipe →"
        qb = draw.textbbox((0, 0), cue, font=font_small)
        draw.text(
            (W - inner_x - (qb[2] - qb[0]), footer_y + 2),
            cue,
            font=font_small,
            fill=(205, 219, 211) if is_cover else PALETTE["muted"],
        )

        out_path = out_dir / f"slide_{idx}.png"
        img.save(out_path, format="PNG", optimize=True)
        paths.append(out_path)

    return paths


def render_reel_background(pack: Dict[str, Any], out_dir: Path, handle: str) -> Path:
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), PALETTE["sage_dark"])
    draw = ImageDraw.Draw(img)

    font_badge = load_font(FONT_CANDIDATES_SANS_BOLD, 28)
    font_title = load_font(FONT_CANDIDATES_BOLD, 60)
    font_sub = load_font(FONT_CANDIDATES_REGULAR, 34)
    font_footer = load_font(FONT_CANDIDATES_REGULAR, 26)

    # Soft inner frame leaving bottom third open for burned-in captions
    draw.rounded_rectangle(
        (56, 88, W - 56, H - 88),
        radius=42,
        fill=PALETTE["sage_dark"],
        outline=(96, 130, 114),
        width=3,
    )

    badge = "  PSYCHTALES  •  PSYCHOEDUCATION  "
    bb = draw.textbbox((0, 0), badge, font=font_badge)
    badge_w = (bb[2] - bb[0]) + 32
    badge_h = (bb[3] - bb[1]) + 26
    draw.rounded_rectangle((100, 170, 100 + badge_w, 170 + badge_h), radius=16, fill=(68, 100, 85))
    draw.text((116, 181), badge, font=font_badge, fill=PALETTE["cream"])

    # Hook / Topic in upper half (captions sit cleanly in lower zone y ~ 1180..1580)
    hook_text = pack["slides"][0]["headline"]
    lines = wrap_lines(draw, hook_text, font_title, W - 200)
    y = 290
    for line in lines[:5]:
        draw.text((100, y), line, font=font_title, fill=PALETTE["cream"])
        y += 78

    draw.line((100, y + 20, 250, y + 20), fill=PALETTE["accent_warm"], width=6)
    sub_lines = wrap_lines(draw, pack["slides"][0]["body"], font_sub, W - 200)
    y += 58
    for line in sub_lines[:4]:
        draw.text((100, y), line, font=font_sub, fill=(216, 228, 221))
        y += 50

    # Caption stage box in lower half so burned-in subtitles have high contrast
    draw.rounded_rectangle(
        (84, 1120, W - 84, 1600),
        radius=28,
        fill=(34, 55, 46),
        outline=(82, 114, 98),
        width=2,
    )

    draw.text((100, H - 215), handle, font=font_badge, fill=PALETTE["cream"])
    footer_lines = wrap_lines(
        draw,
        "Trainee Counselling Psychologist (supervised) • Not therapy or crisis care (Tele-MANAS 14416)",
        font_footer,
        W - 200,
    )
    fy = H - 168
    for fl in footer_lines[:2]:
        draw.text((100, fy), fl, font=font_footer, fill=(190, 206, 198))
        fy += 34

    out_path = out_dir / "reel_bg.png"
    img.save(out_path, format="PNG", optimize=True)
    return out_path


# ---------------------------------------------------------------------------
# Voiceover (edge-tts en-IN-NeerjaNeural) + Captions (.srt & .vtt)
# ---------------------------------------------------------------------------
def srt_to_vtt(srt_text: str) -> str:
    body = re.sub(r"(\d{2}:\d{2}:\d{2}),(\d{3})", r"\1.\2", srt_text.strip())
    return "WEBVTT\n\n" + body + "\n"


def format_ts(seconds: float, vtt: bool = False) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    sep = "." if vtt else ","
    return f"{hrs:02d}:{mins:02d}:{secs:02d}{sep}{ms:03d}"


def build_estimated_subtitles(voiceover_text: str, total_seconds: float) -> Tuple[str, str]:
    """Builds clean short phrase cues if edge-tts is offline or returns coarse boundaries."""
    words = voiceover_text.split()
    chunks: List[str] = []
    step = 7
    for i in range(0, len(words), step):
        chunks.append(" ".join(words[i : i + step]))
    if not chunks:
        chunks = [voiceover_text]

    total_chars = max(1, sum(len(c) for c in chunks))
    t = 0.0
    srt_blocks: List[str] = []
    vtt_blocks: List[str] = ["WEBVTT", ""]

    for idx, chunk in enumerate(chunks, start=1):
        dur = max(1.2, total_seconds * (len(chunk) / total_chars))
        start = t
        end = min(total_seconds, t + dur)
        t = end
        wrapped = "\n".join(textwrap.wrap(chunk, width=34))
        srt_blocks.append(f"{idx}\n{format_ts(start, False)} --> {format_ts(end, False)}\n{wrapped}")
        vtt_blocks.append(f"{idx}\n{format_ts(start, True)} --> {format_ts(end, True)}\n{wrapped}")

    return "\n\n".join(srt_blocks) + "\n", "\n\n".join(vtt_blocks) + "\n"


async def synthesize_edge_tts(text: str, mp3_path: Path, srt_path: Path, vtt_path: Path) -> bool:
    import edge_tts  # imported lazily so missing network/package degrades gracefully

    communicate = edge_tts.Communicate(text, VOICE, boundary="WordBoundary")
    submaker = edge_tts.SubMaker()
    audio_bytes = bytearray()
    word_events: List[Tuple[float, float, str]] = []

    async for chunk in communicate.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype in ("WordBoundary", "SentenceBoundary"):
            submaker.feed(chunk)
            offset_s = chunk["offset"] / 10_000_000.0
            dur_s = chunk["duration"] / 10_000_000.0
            word_events.append((offset_s, offset_s + dur_s, chunk["text"]))

    if not audio_bytes:
        raise RuntimeError("edge-tts returned zero audio bytes")

    mp3_path.write_bytes(bytes(audio_bytes))

    # Group words into readable ~6-word Reel caption phrases
    if word_events:
        srt_blocks: List[str] = []
        group_size = 6
        cue_idx = 1
        for i in range(0, len(word_events), group_size):
            grp = word_events[i : i + group_size]
            start_s = grp[0][0]
            end_s = max(grp[-1][1], start_s + 0.8)
            phrase = " ".join(w[2] for w in grp)
            wrapped = "\n".join(textwrap.wrap(phrase, width=32))
            srt_blocks.append(
                f"{cue_idx}\n{format_ts(start_s, False)} --> {format_ts(end_s, False)}\n{wrapped}"
            )
            cue_idx += 1
        srt_content = "\n\n".join(srt_blocks) + "\n"
    else:
        srt_content = submaker.get_srt()

    if not srt_content.strip():
        srt_content, vtt_content = build_estimated_subtitles(text, max(18.0, len(text.split()) / 2.4))
    else:
        vtt_content = srt_to_vtt(srt_content)

    srt_path.write_text(srt_content, encoding="utf-8")
    vtt_path.write_text(vtt_content, encoding="utf-8")
    return True


def write_silent_fallback_audio(
    text: str, mp3_path: Path, srt_path: Path, vtt_path: Path
) -> float:
    """Offline fallback so CI/local smoke tests never fail if speech synthesis endpoint is blocked."""
    duration = max(15.0, min(45.0, len(text.split()) / 2.5))
    wav_tmp = mp3_path.with_suffix(".wav")
    sample_rate = 24000
    n_frames = int(duration * sample_rate)
    with wave.open(str(wav_tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * n_frames)

    if shutil.which("ffmpeg"):
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(wav_tmp),
                "-codec:a",
                "libmp3lame",
                "-qscale:a",
                "4",
                str(mp3_path),
            ],
            check=True,
        )
        wav_tmp.unlink(missing_ok=True)
    else:
        wav_tmp.rename(mp3_path)

    srt_content, vtt_content = build_estimated_subtitles(text, duration)
    srt_path.write_text(srt_content, encoding="utf-8")
    vtt_path.write_text(vtt_content, encoding="utf-8")
    return duration


def generate_voiceover_and_captions(pack: Dict[str, Any], out_dir: Path) -> Tuple[Path, Path, Path, str]:
    mp3_path = out_dir / "voiceover.mp3"
    srt_path = out_dir / "captions.srt"
    vtt_path = out_dir / "captions.vtt"
    vo_text = pack["reel_voiceover"]

    try:
        print(f"[3/4] Synthesizing neural voiceover ({VOICE})...")
        asyncio.run(synthesize_edge_tts(vo_text, mp3_path, srt_path, vtt_path))
        return mp3_path, srt_path, vtt_path, f"edge-tts ({VOICE})"
    except Exception as exc:  # noqa: BLE001
        print(f"  ! edge-tts unavailable ({exc}); generating silent placeholder audio + timed captions.")
        write_silent_fallback_audio(vo_text, mp3_path, srt_path, vtt_path)
        return mp3_path, srt_path, vtt_path, "silent_audio_fallback"


# ---------------------------------------------------------------------------
# FFmpeg Reel Renderer (1080x1920 MP4 + Burned-in Captions)
# ---------------------------------------------------------------------------
def render_reel_mp4(bg_png: Path, audio_path: Path, srt_path: Path, out_dir: Path) -> Optional[Path]:
    if not shutil.which("ffmpeg"):
        print("[4/4] ffmpeg not installed on this machine — skipping reel_ready.mp4.")
        return None

    print("[4/4] Rendering 1080x1920 captioned Reel MP4 via FFmpeg...")
    out_mp4 = out_dir / "reel_ready.mp4"

    # Run inside out_dir or use relative POSIX path to avoid Windows/colon escaping issues in subtitles filter
    rel_srt = srt_path.name
    style = (
        "FontName=DejaVu Sans,FontSize=13,PrimaryColour=&H00F5F3ED,"
        "OutlineColour=&H0022372E,BackColour=&H8022372E,BorderStyle=3,"
        "Outline=2,Shadow=0,Alignment=2,MarginV=75,MarginL=32,MarginR=32"
    )
    vf_with_subs = f"subtitles={rel_srt}:force_style='{style}'"

    cmd_subs = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-loop",
        "1",
        "-framerate",
        "24",
        "-i",
        bg_png.name,
        "-i",
        audio_path.name,
        "-vf",
        vf_with_subs,
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        "-movflags",
        "+faststart",
        out_mp4.name,
    ]

    res = subprocess.run(cmd_subs, cwd=str(out_dir), capture_output=True, text=True)
    if res.returncode != 0:
        # Fallback if libass/subtitles filter is missing in custom ffmpeg builds
        print(f"  ! Subtitle burn filter unavailable ({res.stderr.strip()}); rendering clean MP4 + .vtt/.srt sidecar.")
        cmd_plain = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-loop",
            "1",
            "-framerate",
            "24",
            "-i",
            bg_png.name,
            "-i",
            audio_path.name,
            "-c:v",
            "libx264",
            "-tune",
            "stillimage",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            out_mp4.name,
        ]
        subprocess.run(cmd_plain, cwd=str(out_dir), check=True)

    return out_mp4


# ---------------------------------------------------------------------------
# Post Copy & Human Handoff File
# ---------------------------------------------------------------------------
def fmt_12h(moment: dt.datetime) -> str:
    """'8 Dec 2026, 10:05 pm' — she reads a 12-hour clock, so every artefact does too."""
    hour = moment.hour % 12 or 12
    suffix = "am" if moment.hour < 12 else "pm"
    return f"{moment.day} {moment.strftime('%b %Y')}, {hour}:{moment.strftime('%M')} {suffix}"


def write_post_copy(pack: Dict[str, Any], out_dir: Path, handle: str, audio_mode: str) -> Path:
    now_ist = fmt_12h(dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)) + " IST"
    audit = pack.get("ethics_audit", {})
    funnel = pack.get("dm_funnel", {})
    hooks = "\n".join(f"  {i+1}. {h}" for i, h in enumerate(pack.get("hooks", [])))
    slides_txt = "\n".join(
        f"  Slide {s['slide_number']} [{s['tag']}]: {s['headline']} — {s['body']}"
        for s in pack.get("slides", [])
    )
    checklist = "\n".join(f"  [ ] {item}" for item in pack.get("handoff_checklist", []))
    hashtags = " ".join(pack.get("hashtags", []))

    template_warning = (
        "\n!!! TEMPLATE MODE — this pack was NOT written by the agent.\n"
        "!!! The AI brain did not run, so the body text below is generic\n"
        "!!! placeholder structure. Do not post it as it is.\n"
        if pack.get("is_template") or str(pack.get("generation_mode", "")).startswith("template")
        else ""
    )

    review_warning = (
        "\n!!! ETHICS REVIEW REQUIRED — read before posting:\n!!! "
        + "\n!!! ".join(str(w) for w in (pack.get("ethics_review") or []))
        + "\n"
        if pack.get("ethics_review")
        else ""
    )

    structure_warning = (
        "\n!!! SHAPE PROBLEMS — fix before posting:\n!!! "
        + "\n!!! ".join(str(w) for w in (pack.get("structure_warnings") or []))
        + "\n"
        if pack.get("structure_warnings")
        else ""
    )

    report = f"""=====================================================================
PSYCHTALES CONTENT PACK & ETHICS BRIEF
Generated: {now_ist}
Handle:    {handle}
Disclosure:{DISCLOSURE}{template_warning}{review_warning}{structure_warning}
AI Mode:   {pack.get('generation_mode', 'unknown')}
Voiceover: {audio_mode}
=====================================================================

TOPIC:
  {pack.get('topic')}

STAGE 1 — COMPETITOR GAP:
  {pack.get('competitor_gap')}

STAGE 2 — SCROLL-STOPPING HOOK OPTIONS:
{hooks}

STAGE 3A — 7-SLIDE CAROUSEL (1080x1350 PNGs in ZIP):
{slides_txt}

STAGE 3B — REEL / YOUTUBE SHORT VOICEOVER SCRIPT:
  {pack.get('reel_voiceover')}

STAGE 4 — DEVIL'S ADVOCATE / CLINICAL ETHICS AUDIT:
  Lint Score: {audit.get('lint_score', 'N/A')}/100
  Veto Rewrite Triggered: {audit.get('veto_triggered_and_rewritten', False)}
  Notes: {audit.get('notes', '')}

STAGE 5 — CAPTION, HASHTAGS & SAFE MANYCHAT FUNNEL:
{pack.get('caption')}

{hashtags}

  Keyword Trigger (IG Own-Post 24h Window Only): {funnel.get('keyword', 'PAUSE')}
  Public CTA: {funnel.get('public_cta', '')}
  DM Template: {funnel.get('dm_reply_template', '')}

STAGE 6 — HONEST PUBLISHING HANDOFF CHECKLIST:
{checklist}
=====================================================================
"""
    txt_path = out_dir / "post_copy.txt"
    txt_path.write_text(report, encoding="utf-8")
    return txt_path


def build_one_day(topic: str, out_dir: Path, lang: Optional[str] = None) -> Dict[str, Any]:
    """Build a full carousel + reel pack for one topic into out_dir."""
    safe_topic = assert_public_topic_only(topic)
    out_dir.mkdir(parents=True, exist_ok=True)

    post_lang = (lang or "").strip() or auto_language()
    pack = generate_content_pack(safe_topic, post_lang)
    pack["language"] = post_lang
    print(f"  · [{post_lang.split(' ')[0]}] {safe_topic}")

    slide_paths = render_carousel_slides(pack, out_dir, HANDLE)
    bg_path = render_reel_background(pack, out_dir, HANDLE)

    mp3_path, srt_path, vtt_path, audio_mode = generate_voiceover_and_captions(pack, out_dir)
    mp4_path = render_reel_mp4(bg_path, mp3_path, srt_path, out_dir)

    pack["audio_mode"] = audio_mode
    pack["artifacts"] = {
        "slides": [p.name for p in slide_paths],
        "reel_background": bg_path.name,
        "voiceover": mp3_path.name,
        "captions_vtt": vtt_path.name,
        "captions_srt": srt_path.name,
        "reel_video": mp4_path.name if mp4_path else None,
    }

    (out_dir / "content.json").write_text(
        json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    write_post_copy(pack, out_dir, HANDLE, audio_mode)
    return pack


def main() -> None:
    print("[1/4] Building one day's pack...")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pack = build_one_day(TOPIC, OUT_DIR)
    print(f"Done! Output pack ready in: {OUT_DIR.resolve()}")
    print(f"Topic: {pack.get('topic')}")


# ---------------------------------------------------------------------------
# WEEK BATCH
# One run, seven days. She has two real energy windows a week (Wed + Sat
# 16:00-20:00) and posts daily. Daily generation is the wrong shape for that
# life; a week built in one window is the right one.
# ---------------------------------------------------------------------------
def week_topics(count: int, start: int) -> List[str]:
    rotation = TELOS_PROFILE.get("default_topic_rotation") or []
    rotation = [str(t).strip() for t in rotation if str(t).strip()]
    if not rotation:
        rotation = [TOPIC]
    return [rotation[(start + i) % len(rotation)] for i in range(count)]


def batch_main() -> None:
    days = int(os.environ.get("BATCH_DAYS", "7") or 7)
    week = dt.date.today()
    start = (week - dt.date(2026, 1, 5)).days // 7 * days  # stable weekly offset
    topics = week_topics(days, start)

    root = Path(os.environ.get("OUT_DIR", "output_week"))
    root.mkdir(parents=True, exist_ok=True)
    print(f"Batch: {days} day(s) into {root.resolve()}")

    built: List[Dict[str, Any]] = []
    for i, topic in enumerate(topics, start=1):
        day = root / f"day-{i:02d}"
        print(f"[{i}/{days}] {topic}")
        day_lang = "Hinglish (Roman script, natural code-mix)" if i % 2 == 0 else "English"
        pack = build_one_day(topic, day, day_lang)
        built.append({"n": i, "topic": pack.get("topic") or topic, "pack": pack, "lang": day_lang})

    # Captions in one file: pasting 7 captions into Meta Business Suite is the
    # whole job, so make that one copy-paste rather than seven file opens.
    cap_lines = []
    templates = [i for i in built if i["pack"].get("is_template")
                   or str(i["pack"].get("generation_mode", "")).startswith("template")]
    md = [
        "# This week's batch",
        "",
        f"Built {fmt_12h(dt.datetime.now(dt.timezone.utc))} UTC · {len(built)} day(s) · handle {HANDLE}",
        f"AI mode: **{', '.join(sorted({str(i['pack'].get('generation_mode', '?')) for i in built}))}**",
        "",
        f"Disclosure carried on every asset: **{DISCLOSURE}**",
        "",
    ]
    if templates:
        md += [
            "## ⚠️ Do not post these yet",
            "",
            f"{len(templates)} of {len(built)} day(s) came out in **template mode** — the AI brain did not run "
            f"(GitHub Models unreachable or rate-limited). The wording is placeholder structure, identical "
            f"across days apart from the topic. Rewrite them yourself, or fix the model and re-run before you "
            f"schedule anything. Day(s) affected: " + ", ".join(str(i['n']) for i in templates) + ".",
            "",
        ]
    md += [
        "| # | Language | Topic | Files |",
        "|---|---|---|---|",
    ]
    for item in built:
        pack = item["pack"]
        cap = " ".join(str(pack.get("caption", "")).split())
        marker = "[TEMPLATE — REWRITE BEFORE POSTING]\n" if item["pack"].get("is_template") else ""
        cap_lines.append(
            f"--- Day {item['n']} — {item['lang'].split(' ')[0]} — {item['topic']} ---\n{marker}{cap}\n"
        )
        md.append(
            f"| {item['n']} | {item['lang'].split(' ')[0]} | {item['topic']} | `day-{item['n']:02d}/` |"
        )

    md += [
        "",
        "## How to use this in one sitting",
        "",
        "1. Download the ZIP from the run page (Artifacts) — one folder per day.",
        "2. Open Meta Business Suite → Planner. Drag each day's 7 PNGs in as one carousel, paste the caption from `captions.txt`, set the time, move to the next day.",
        "3. Reels go to both Instagram and YouTube Shorts; the MP4 already carries the captions and the disclosure footer.",
        "4. Nothing here publishes itself. Scheduling is still your tap — the app has no API access to your accounts at ₹0/month.",
        "",
        "## Honest limits",
        "",
        "- 7 packs is a lot of output to review. Skim each caption before scheduling; the guardrails block the worst, not the mediocre.",
        "- Sunday is left empty on purpose — you said you don't want to work Sundays.",
        "- If the week collapses, post the carousels and skip the reels. Carousels survive a bad week; a missed reel costs nothing.",
    ]
    # A portable hand-off file. Nothing here posts anything: it exists so that a
    # real scheduler (Postiz, Buffer, whatever she chooses later) can be fed
    # without her retyping captions.
    plan = []
    start_day = dt.date.today() + dt.timedelta(days=1)
    for item in built:
        publish_at = dt.datetime.combine(
            start_day + dt.timedelta(days=item["n"] - 1), dt.time(11, 0)
        )
        plan.append(
            {
                "day": item["n"],
                "publish_at_ist": publish_at.strftime("%Y-%m-%dT%H:%M:00+05:30"),
                "language": item["lang"],
                "topic": item["topic"],
                "caption": item["pack"].get("caption", ""),
                "hashtags": item["pack"].get("hashtags", []),
                "files": {
                    "carousel": sorted(p.name for p in (root / f"day-{item['n']:02d}").glob("slide_*.png")),
                    "reel": "reel_ready.mp4",
                    "folder": f"day-{item['n']:02d}/",
                },
                "channels": ["instagram", "youtube"],
                "status": "needs_review",
                "disclosure": DISCLOSURE,
                "placeholder": bool(item["pack"].get("is_template")),
            }
        )
    (root / "publish-plan.json").write_text(
        json.dumps({"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "posts": plan},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    (root / "POSTING_CHECKLIST.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (root / "captions.txt").write_text("\n".join(cap_lines), encoding="utf-8")
    print(f"Wrote {root/'POSTING_CHECKLIST.md'} and {root/'captions.txt'}")


def write_with_hermes(topic: str, lang: str, out_pack: Path) -> Path:
    """Ask the Hermes agent on this machine to write the pack, then render it.

    Hermes is the writer: it has the skill (hermes/psychtales-content) in front
    of it, her voice rules, and whatever memory she has built up. This script
    only hands it the contract and reads back pack.json. If hermes is not on
    PATH, say so plainly instead of inventing content in its place.
    """
    hermes = shutil.which("hermes")
    if not hermes:
        raise SystemExit(
            "hermes is not on PATH. Install it first (see hermes/README.md), or write the "
            "pack by hand and run: python factory.py --from-pack packs/<name>.json"
        )

    instruction = (
        f"Use the psychtales-content skill. Write one pack about: {topic}. "
        f"Language for this post: {lang}. Write ONLY the JSON object to pack.json, "
        "matching the contract in the skill exactly (7 slides, reel_voiceover, caption, hashtags)."
    )
    print(f"[hermes] {hermes} → writing pack.json")
    proc = subprocess.run([hermes, instruction], cwd=Path.cwd(), text=True)
    if proc.returncode != 0:
        raise SystemExit(f"hermes exited with {proc.returncode}")
    if not out_pack.exists():
        raise SystemExit("hermes finished but wrote no pack.json — nothing was rendered.")
    return out_pack


def render_from_pack(pack_path: Path) -> None:
    """Render a pack that was written elsewhere (e.g. by Hermes on her laptop).

    The text is the author's; this only draws the slides and encodes the reel.
    The pack still passes through enforce_ethics_and_schema, so a hand-written
    pack cannot skip the disclosure or the crisis line.
    """
    raw = json.loads(pack_path.read_text(encoding="utf-8"))
    topic = str(raw.get("topic", "")).strip() or "Untitled pack"
    safe_topic = assert_public_topic_only(topic)
    pack = enforce_ethics_and_schema(raw, safe_topic)
    # A hand-written pack is not a template, even if the ethics pass rewrote a
    # field. Say so, so the "do not post" banner does not fire on real work.
    prior = str(pack.get("generation_mode") or "")
    pack["generation_mode"] = "hand-written (from-pack)" + (f" · {prior}" if prior else "")
    pack.pop("is_template", None)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[from-pack] {safe_topic}")
    slide_paths = render_carousel_slides(pack, OUT_DIR, HANDLE)
    bg_path = render_reel_background(pack, OUT_DIR, HANDLE)
    mp3_path, srt_path, vtt_path, audio_mode = generate_voiceover_and_captions(pack, OUT_DIR)
    mp4_path = render_reel_mp4(bg_path, mp3_path, srt_path, OUT_DIR)
    pack["audio_mode"] = audio_mode
    pack["artifacts"] = {
        "slides": [p.name for p in slide_paths],
        "reel_background": bg_path.name,
        "voiceover": mp3_path.name,
        "captions_vtt": vtt_path.name,
        "captions_srt": srt_path.name,
        "reel_video": mp4_path.name if mp4_path else None,
    }
    (OUT_DIR / "content.json").write_text(
        json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    write_post_copy(pack, OUT_DIR, HANDLE, audio_mode)
    print(f"Rendered {len(slide_paths)} slides into {OUT_DIR.resolve()}")


def _flag(name: str, default: str = "") -> str:
    if name in sys.argv:
        idx = sys.argv.index(name)
        if len(sys.argv) > idx + 1:
            return sys.argv[idx + 1]
    return default


if __name__ == "__main__":
    if "--hermes" in sys.argv:
        subject = _flag("--hermes") or TOPIC
        write_lang = _flag("--lang") or auto_language()
        pack_path = Path(_flag("--out", "pack.json"))
        write_with_hermes(subject, write_lang, pack_path)
        render_from_pack(pack_path)
    elif "--from-pack" in sys.argv:
        idx = sys.argv.index("--from-pack")
        payload_path = Path(sys.argv[idx + 1]) if len(sys.argv) > idx + 1 else Path("pack.json")
        render_from_pack(payload_path)
    elif os.environ.get("BATCH_MODE", "").lower() in ("week", "1", "true") or "--week" in sys.argv:
        batch_main()
    else:
        main()
