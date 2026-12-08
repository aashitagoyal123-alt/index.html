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


def main() -> None:
    token = os.environ.get("MODELS_TOKEN", "").strip()
    if not token:
        print("AI brain: NOT CONFIGURED — no token reached the job. Packs will be template placeholders.")
        return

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


if __name__ == "__main__":
    main()
