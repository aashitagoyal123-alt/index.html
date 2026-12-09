# The server

This is the piece a static page cannot be: something that is awake when Meta calls.

It does four things and refuses a fifth.

1. **Serves the app** at `/`, so the page and the API are one origin.
2. **Receives Meta webhooks** at `POST /webhook/meta` — Instagram comments and DMs, Threads
   replies, WhatsApp messages — and checks `X-Hub-Signature-256` before trusting a byte.
3. **Keeps them in SQLite** (`server/inbox.db`), one row per message, deduplicated because Meta
   retries webhooks.
4. **Sends a reply** at `POST /api/reply` — only when a person pressed something. There is no
   code path that answers a human by itself, and that is deliberate.

## Run it

```bash
LIFEOS_API_TOKEN=pick-something-long \
META_VERIFY_TOKEN=pick-another \
META_APP_SECRET=from-meta-dashboard \
META_PAGE_TOKEN=from-meta-dashboard \
python3 server/app.py --port 8099
```

No dependencies. Python 3.9+, standard library only.

| Route | What it does |
|---|---|
| `GET /` | the app |
| `GET /health` | is it alive, how many messages, is the webhook armed, can it reply |
| `GET /webhook/meta?hub.mode=subscribe&hub.verify_token=…&hub.challenge=…` | Meta's handshake |
| `POST /webhook/meta` | the actual messages |
| `GET /api/inbox?token=…` | the inbox for the app |
| `POST /api/reply?token=…` | send one reply |
| `POST /api/handled?token=…` | mark one handled |

## What Meta needs from you first

A **Meta developer app** with Instagram, Threads and WhatsApp products added, your own accounts
connected, this server's address as the webhook callback, and `META_VERIFY_TOKEN` typed into
their form. For your **own** accounts that is Standard Access — **no app review**, which is the
part most guides get wrong.

## Hosting, honestly

The server has to be awake when a stranger writes at 2 am, which is the one thing a free tier
usually will not do.

| Host | Free? | Awake? | Verdict |
|---|---|---|---|
| Render free web service | yes | **sleeps after 15 min idle** | webhooks arriving while it sleeps are lost |
| Fly.io / Railway | trial credit | yes | fine, then billed |
| Cloudflare Workers | yes, 100k requests/day | **yes, never sleeps** | the right home — but JavaScript, so this file gets ported |
| A ₹0 VM (Oracle free tier) | yes | yes | works, and you maintain a machine |
| Your own laptop + a tunnel | yes | only while the laptop is on | fine for testing, not for clients |

**What I would do:** Cloudflare Workers, because webhook traffic is tiny and it never sleeps. It
means rewriting this file in JavaScript — a day of work, not a weekend.
