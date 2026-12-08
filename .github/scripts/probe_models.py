"""Ask GitHub Models one tiny question and print what actually happened.

The factory degrades to template mode silently when the model is unreachable,
which meant a week of placeholder captions could look like finished work. This
probe runs first and its output is pasted into the issue, so the failure is
visible instead of inferred.
"""

import json
import os
import urllib.error
import urllib.request

ENDPOINTS = [
    ("https://models.github.ai/inference/chat/completions", "openai/gpt-4o-mini"),
    ("https://models.inference.ai.azure.com/chat/completions", "gpt-4o-mini"),
]


def list_gemini_models(key: str) -> None:
    """Ask Google which model ids this key is actually allowed to use."""
    if not key:
        return
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}&pageSize=50"
    req = urllib.request.Request(url, headers={"x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            data = json.loads(res.read())
        usable = [
            m.get("name", "").replace("models/", "")
            for m in data.get("models", [])
            if "generateContent" in (m.get("supportedGenerationMethods") or [])
        ]
        print(f"Gemini: {len(usable)} model(s) available to this key · {' '.join(usable[:12])}")
    except urllib.error.HTTPError as exc:
        print(f"Gemini: model list HTTP {exc.code} · {exc.read()[:160]!r}")
    except Exception as exc:  # noqa: BLE001
        print(f"Gemini: model list failed · {type(exc).__name__}: {exc}")


def check_gemini() -> None:
    """Find a (api version, model id) pair this key can actually call."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        print("Gemini: no key set yet — packs will stay template placeholders.")
        return
    list_gemini_models(key)

    models = [
        m.strip()
        for m in os.environ.get(
            "GEMINI_MODELS",
            "gemini-2.5-flash,gemini-2.5-pro,gemini-flash-latest,gemini-2.5-flash-lite,gemini-3-flash-preview",
        ).split(",")
        if m.strip()
    ]
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": "Reply with the single word: ready"}]}],
            "generationConfig": {"maxOutputTokens": 8},
        }
    ).encode()

    for version in ("v1", "v1beta"):
        for model in models:
            url = f"https://generativelanguage.googleapis.com/{version}/models/{model}:generateContent"
            req = urllib.request.Request(
                url,
                data=body,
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
                    print(f"Gemini: OK · {version}/{model} · replied {text!r} — use this one")
                    return
            except urllib.error.HTTPError as exc:
                detail = exc.read()[:140].decode("utf-8", "replace").replace("\n", " ")
                print(f"Gemini: {version}/{model} = HTTP {exc.code} · {detail}")
            except Exception as exc:  # noqa: BLE001
                print(f"Gemini: {version}/{model} = {type(exc).__name__}: {exc}")
    print("Gemini: key is valid but no id answered — leave GEMINI_MODELS unset and tell me the lines above.")


def main() -> None:
    token = os.environ.get("MODELS_TOKEN", "").strip()
    if not token:
        print("AI brain: NOT CONFIGURED — no token reached the job. Packs will be template placeholders.")
        check_gemini()
        return

    check_gemini()
    for url, model in ENDPOINTS:
        payload = json.dumps(
            {
                "model": model,
                "messages": [{"role": "user", "content": "Reply with the single word: ready"}],
                "max_tokens": 4,
            }
        ).encode()
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as res:
                raw = res.read()
                try:
                    body = json.loads(raw)
                except json.JSONDecodeError:
                    print(
                        f"AI brain: EMPTY/BAD BODY {url.split('/')[2]} · HTTP {res.status} · "
                        f"{len(raw)} bytes · {raw[:200]!r}"
                    )
                    continue
                text = body["choices"][0]["message"]["content"].strip()
                print(f"AI brain: OK via {url.split('/')[2]} · model {model} · replied {text!r}")
                return
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode("utf-8", "replace")
            print(f"AI brain: FAILED {url.split('/')[2]} · HTTP {exc.code} · {detail}")
        except Exception as exc:  # noqa: BLE001
            print(f"AI brain: FAILED {url.split('/')[2]} · {type(exc).__name__}: {exc}")

    print("AI brain: every endpoint failed — this run will produce template placeholders.")
    print(
        "AI brain: note — a free Gemini key (aistudio.google.com) set as the repo secret "
        "GEMINI_API_KEY gives the factory a working model. The key is never seen by the app."
    )


if __name__ == "__main__":
    main()
