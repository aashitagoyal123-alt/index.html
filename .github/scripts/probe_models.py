"""Ask Gemini which model ids this key can actually call, then say so.

Google retires model ids for new keys without notice ("no longer available to
new users"), so this never trusts a hardcoded name: it lists what the key can
see, filters out the non-text models, and tries them until one answers.
"""

import json
import os
import urllib.error
import urllib.request

SKIP_WORDS = ("tts", "image", "embedding", "embed", "audio", "live", "veo", "imagen", "aqa")


def _get(url: str, key: str, timeout: int = 45):
    req = urllib.request.Request(url, headers={"x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read())


def list_text_models(key: str):
    data = _get(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", key
    )
    names = [
        m.get("name", "").replace("models/", "")
        for m in data.get("models", [])
        if "generateContent" in (m.get("supportedGenerationMethods") or [])
    ]
    text = [n for n in names if not any(w in n.lower() for w in SKIP_WORDS)]

    def rank(name: str) -> tuple:
        n = name.lower()
        return (
            0 if "flash" in n and "lite" not in n else
            1 if "flash" in n else
            2 if "pro" in n else 3,
            0 if n.endswith("latest") else 1,
            n,
        )

    return sorted(text, key=rank), names


def probe(key: str) -> None:
    candidates, all_names = list_text_models(key)
    print(f"Gemini: key valid · {len(all_names)} model(s) visible · {len(candidates)} text candidate(s)")
    print(f"Gemini: order → {' '.join(candidates[:8])}")

    body = json.dumps(
        {
            "contents": [{"parts": [{"text": "Reply with the single word: ready"}]}],
            "generationConfig": {"maxOutputTokens": 8},
        }
    ).encode()

    for version in ("v1beta", "v1"):
        for model in candidates:
            url = f"https://generativelanguage.googleapis.com/{version}/models/{model}:generateContent"
            req = urllib.request.Request(
                url, data=body,
                headers={"Content-Type": "application/json", "x-goog-api-key": key},
            )
            try:
                with urllib.request.urlopen(req, timeout=25) as res:
                    payload = json.loads(res.read())
                    text = (
                        payload.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                        .strip()
                    )
                    print(f"Gemini: WORKING → {version}/{model} · replied {text!r}")
                    print(f"Gemini: set GEMINI_MODEL={model} if you want to pin it")
                    return
            except urllib.error.HTTPError as exc:
                msg = exc.read()[:120].decode("utf-8", "replace").replace("\n", " ")
                msg = msg.split('"message":')[-1][:90].strip(' "{}')
                print(f"Gemini: {version}/{model} = {exc.code} · {msg}")
            except Exception as exc:  # noqa: BLE001
                print(f"Gemini: {version}/{model} = {type(exc).__name__}")
    print("Gemini: key is valid, but none of the text models answered. Send me these lines.")


def check_github_models(token: str) -> None:
    if not token:
        print("GitHub Models: no token in the job — skipped.")
        return
    payload = json.dumps(
        {
            "model": "openai/gpt-4o-mini",
            "messages": [{"role": "user", "content": "Reply with the single word: ready"}],
            "max_tokens": 4,
        }
    ).encode()
    req = urllib.request.Request(
        "https://models.github.ai/inference/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            print(f"GitHub Models: HTTP {res.status} · body {res.read()[:120]!r}")
    except Exception as exc:  # noqa: BLE001
        print(f"GitHub Models: {type(exc).__name__}: {exc}")


def main() -> None:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        probe(key)
    else:
        print("Gemini: no key set — packs stay template placeholders.")
    check_github_models(os.environ.get("MODELS_TOKEN", "").strip())


if __name__ == "__main__":
    main()
