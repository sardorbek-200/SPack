# SPack Framework

**SPack** is a lightweight, batteries-included full-stack Python framework built around the **1 GET + 1 WS + Virtual DOM** architecture. Write your backend, async database models, AI integrations, 100+ language auto-translator, Telegram Bot, Telegram Mini App (TMA), and responsive Dark-Glass UI entirely in Python with sub-millisecond updates and minimal memory usage (designed to run comfortably on a 1 GB RAM VPS).

[![PyPI version](https://img.shields.io/pypi/v/spack-framework.svg)](https://pypi.org/project/spack-framework/)
[![Python](https://img.shields.io/pypi/pyversions/spack-framework.svg)](https://pypi.org/project/spack-framework/)
[![License: MIT](https://img.shields.io/badge/License-MIT-cyan.svg)](LICENSE)

---

## Table of Contents

1. [Why SPack?](#why-spack)
2. [Architecture](#architecture)
3. [Quick Start](#quick-start)
4. [Project Structure](#project-structure)
5. [Routing & Lifecycle](#routing--lifecycle)
6. [SPFBT (Zero-Boilerplate RPC)](#spfbt-zero-boilerplate-rpc)
7. [Live Rooms & Bidirectional Channels](#live-rooms--bidirectional-channels)
8. [Response Types](#response-types)
9. [100% Python UI & StyleSheets (`spack.ui`)](#100-python-ui--stylesheets-spackui)
10. [High-Load Print Spooler Database (`spack.db`)](#high-load-print-spooler-database-spackdb)
11. [AI & 100+ Language Translator (`spack.ai`)](#ai--100-language-translator-spackai)
12. [Telegram Bot (`spack.telegram`)](#telegram-bot-spacktelegram)
13. [Telegram Mini App (`spack.tma`)](#telegram-mini-app-spacktma)
14. [Security, 2-Tier Tokens & Encrypted Builds](#security-2-tier-tokens--encrypted-builds)
15. [Configuration & `.env` Variables](#configuration--env-variables)
16. [CLI Reference](#cli-reference)
17. [Complete Full-Stack Example](#complete-full-stack-example)
18. [Deployment (VPS & Docker)](#deployment-vps--docker)
19. [Troubleshooting](#troubleshooting)
20. [License](#license)

---

## Why SPack?

- **No separate frontend build step**: No Node.js, npm, Vite, Webpack, or React required.
- **1 GET + 1 WS**: A single cached thin HTML shell and one persistent WebSocket carry all navigation, forms, RPC calls, and live updates.
- **Sub-millisecond Virtual DOM updates**: Only changed DOM nodes and text nodes are patched in the browser.
- **Single-process full-stack**: Web server, WebSocket router, async database spooler, Gemini AI client, translation cache, and `aiogram` Telegram Bot polling run inside one clean asyncio event loop.
- **Docker & VPS friendly encryption**: `SPACK_SECRET` (`PBKDF2HMAC + Fernet`) lets you package and run encrypted `dist/app.spack` bundles on any server without MAC-address locking.

---

## Architecture

```
Browser / Telegram Mini App
        │
        ├── 1 HTTP GET /  ─────────► Thin HTML Shell (cached, ~6 KB)
        │
        └── 1 WebSocket /ws ───────► WSManager (SPackWebAPP)
                                        ├── HTTP-over-WS Routes (@app.get/post/put/delete)
                                        ├── SPFBT RPC (@app.spfbt -> opaque fn_<hash> token)
                                        ├── Live Rooms & Channels (@app.live)
                                        ├── Two-Tier AI Translator (L1 RAM + L2 DB warm_up)
                                        ├── Print Spooler DB (SQLite WAL / PostgreSQL)
                                        ├── 2-Tier Session Tokens (stable user.token + 5s secret)
                                        └── Background Telegram Bot Polling (aiogram)
```

### Request Flow

1. The browser loads `/` once and receives the thin shell (`spack/core/shell.py`).
2. The shell opens a persistent WebSocket to `/ws` and automatically attaches:
   - `lang` / `headers.lang` from `localStorage.getItem("spack_lang")`
   - `init_data` from `window.Telegram?.WebApp?.initData` (inside Telegram Mini Apps)
   - `spack_sid`, `spack_token`, and `spack_exp` for the 2-tier session layer
3. SPack dispatches the request to your Python handler, passing `ctx: WSContext`.
4. The handler returns a `PageResponse`, `PatchResponse`, `RedirectResponse`, or `JSONResponse`.
5. If `auto_translate=True`, `SPackTranslator.translate_html()` parses visible HTML text nodes via `HTMLParser` (skipping `<script>`, `<style>`, `<select>`, `<option>`, `<code>`, `<pre>`, attributes like `placeholder`, and `data-no-translate` blocks), resolves them from L1 RAM / L2 DB cache (or Gemini), and sends the result back.
6. The thin shell morphs only the updated DOM nodes and hides the translating badge.

---

## Quick Start

### 1. Install

```bash
pip install spack-framework
```

Requires Python `>=3.10`.

### 2. Configure Environment

```bash
spack setup
```

The interactive wizard creates your project directories, `spack.json`, and `.env` (including optional `GEMINI_API_KEY`, `BOT_TOKEN`, `WEBAPP_URL`, and `DATABASE_URL`).

### 3. Generate Starter Files

```bash
spack init
```

This creates:
- `app.py` — a ready-to-run starter web app with an SPFBT counter and multi-page SPA navigation.
- `AGENT_README.md` — a concise technical reference written specifically for AI coding agents working in your project.

### 4. Run Locally

```bash
spack run
# or customize host and port:
spack run --host 0.0.0.0 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

---

## Project Structure

After running `spack setup` and `spack init`, a typical SPack project looks like this:

```
my_project/
├── app.py              # Main SPackWebAPP entrypoint
├── bot.py              # Optional Telegram bot (aiogram via spack.telegram)
├── AGENT_README.md     # AI coding agent guide generated by `spack init`
├── spack.json          # Project config (port, debug, metadata)
├── .env                # Secrets (SPACK_SECRET, GEMINI_API_KEY, BOT_TOKEN, WEBAPP_URL, DATABASE_URL)
├── Page/               # Optional page modules
├── Companents/         # Optional reusable UI components
├── api/                # Optional backend/API modules
├── logs/
│   └── app.log.enc     # Encrypted audit & error logs
└── dist/
    └── app.spack       # Encrypted single-file production bundle (`spack build`)
```

---

## Routing & Lifecycle

`SPackWebAPP` supports `get`, `post`, `put`, and `delete` routes over WebSocket, plus `startup`, `shutdown`, and background `tasks`.

```python
from spack.core import SPackWebAPP
from spack.core.response import JSONResponse, PageResponse, RedirectResponse
from spack.ui import Div, H1, P


async def on_startup():
    print("App started!")


async def on_shutdown():
    print("App shutting down...")


app = SPackWebAPP(
    startup=on_startup,
    shutdown=on_shutdown,
    auto_translate=False,
    bot=None,   # Optional aiogram Bot
    dp=None,    # Optional aiogram Dispatcher
)


@app.get("/")
async def home(ctx=None):
    return PageResponse(
        content=Div(H1("Hello SPack"), P(f"Session: {ctx.user.token}")),
        title="Home — SPack",
    )


@app.post("/api/echo")
async def echo(ctx=None, message: str = ""):
    return JSONResponse({"echo": message, "user": ctx.user.token})


@app.put("/api/item")
async def update_item(ctx=None, item_id: int = 0, name: str = ""):
    return JSONResponse({"updated": item_id, "name": name})


@app.delete("/api/item")
async def delete_item(ctx=None, item_id: int = 0):
    return JSONResponse({"deleted": item_id})


@app.get("/redirect-me")
async def redirect_me(ctx=None):
    return RedirectResponse("/")
```

### Handler Context (`ctx`)

Every handler that declares a `ctx` parameter receives a `WSContext` object:

| Attribute | Description |
| :--- | :--- |
| `ctx.websocket` | Active FastAPI `WebSocket` connection |
| `ctx.sid` | Stable session ID string |
| `ctx.session` | Mutable per-session server dictionary |
| `ctx.user.token` | Stable session token (safe for DB ownership) |
| `ctx.user.lang` | Active language code (synced with browser `spack_lang`) |
| `ctx.user.localstorage` | Synced dictionary mirrored to browser `localStorage` |
| `ctx.user.tg_user` | Verified Telegram user dict (`id`, `first_name`, `username`, `language_code`) or `None` |

---

## SPFBT (Zero-Boilerplate RPC)

**SPFBT** registers a Python function under an opaque `fn_<hash>` token. The browser invokes it with `window.spfbt(token, args)` without needing to define REST endpoints.

> **Important:** `app.spfbt(fn)` returns the opaque token string (`str`). Do **not** both decorate with `@app.spfbt` and call `app.spfbt(fn)` a second time on the same variable.

```python
from spack.core import SPackWebAPP
from spack.core.response import PageResponse, PatchResponse
from spack.ui import BtnCyber, Button, Div

app = SPackWebAPP()
state = {"count": 0}


async def increment(ctx=None, step: int = 1):
    state["count"] += int(step)
    return PatchResponse(target_id="count", content=str(state["count"]))


inc_token = app.spfbt(increment)


@app.get("/")
async def home(ctx=None):
    return PageResponse(
        content=Div(
            Div(str(state["count"]), id="count"),
            Button("Add +1", style=[BtnCyber], on_click=inc_token),
            Button("Add +5", style=[BtnCyber], onclick=f"window.spfbt('{inc_token}', {{step: 5}})"),
        )
    )
```

### Automatic Parameter Filtering & Form Collection

- On the client (`shell.py`), `window.spfbt()` automatically gathers values from inputs inside the active `<form>` (or `[data-spack-form]` / page form) using `name` or `id` as keys.
- On the server (`ws.py`), `WSManager._call_handler()` inspects the handler signature: if it does not accept `**kwargs`, only matching parameter names are passed (preventing unexpected keyword argument errors).

---

## Live Rooms & Bidirectional Channels

Use `@app.live("channel")` for real-time streaming, chat, notifications, or telemetry:

```python
@app.live("chat")
async def live_chat(conn):
    await conn.send({"system": "Connected to live chat"})
    async for msg in conn.listen():
        await conn.send({"echo": msg})
```

You can also broadcast to subscribed rooms from anywhere in your backend:

```python
await app.ws.broadcast("notifications", {"text": "New order received!"})
```

---

## Response Types

Import all response classes from `spack.core.response`:

| Class | Signature | Description |
| :--- | :--- | :--- |
| `PageResponse` | `PageResponse(content, title=None, status=200)` | Renders full `#app` content via Virtual DOM |
| `PatchResponse` | `PatchResponse(target_id, content, status=200)` | Updates a single DOM element matching `id=target_id` |
| `RedirectResponse` | `RedirectResponse(path, status=302)` | Navigates the SPA router to `path` |
| `JSONResponse` | `JSONResponse(data, status=200)` | Returns structured JSON over WebSocket |

> Note: There is **no** `RenderResponse` class — always use `PageResponse`.

---

## 100% Python UI & StyleSheets (`spack.ui`)

SPack provides HTML element classes (`Div`, `Span`, `P`, `H1`, `H2`, `Button`, `Input`, `Textarea`, `Select`, `Option`, `Form`, `Link`, etc.) and composable style classes.

```python
from spack.ui import (
    BadgeCyber,
    BadgePill,
    BtnCyber,
    BtnGhost,
    BtnGlass,
    BtnLG,
    Button,
    ChooseLang,
    CyberBox,
    Div,
    FlexCenter,
    FlexCol,
    FlexRow,
    FontBold,
    Gap4,
    Gap6,
    GlassCard,
    Grid,
    H1,
    H2,
    HoverLift,
    Input,
    Link,
    MinHScreen,
    P,
    P6,
    P8,
    Text2XL,
    Text4XL,
    TextCenter,
    TextSlate300,
    TextWhite,
)

page = Div(
    Div(
        Div("● Live WebSocket", style=[BadgePill, BadgeCyber]),
        H1("Modern Python UI", style=[Text4XL, FontBold, TextWhite]),
        P("No separate CSS or JS build required.", style=[TextSlate300]),
        ChooseLang(),
        Div(
            Div("Panel A", style=[CyberBox, P6]),
            Div("Panel B", style=[CyberBox, P6]),
            style=[Grid, Gap4],
        ),
        style=[GlassCard, P8, FlexCol, FlexCenter, Gap6, HoverLift, TextCenter],
    ),
    style=[MinHScreen, FlexCenter, P6],
)
```

---

## High-Load Print Spooler Database (`spack.db`)

`spack.db` wraps async SQLAlchemy with zero-config SQLite (WAL mode) or PostgreSQL (`DATABASE_URL` in `.env`).

### Defining Models

```python
from spack.db import Field, Model


class User(Model):
    id = Field(int, primary_key=True)
    username = Field(str, unique=True, max_length=128)
    password_hash = Field(str, max_length=128)


class ChatMessage(Model):
    id = Field(int, primary_key=True)
    owner = Field(str, max_length=128)
    role = Field(str, max_length=32)
    text = Field(str, max_length=65535)
```

### Persistence Modes

- **`await obj.save_now()`**: Immediately inserts (`id is None` -> `s.add() + commit() + refresh()`) or merges (`id` present -> `s.merge() + commit() + refresh()`), updates `obj.id`, and writes to the RAM cache. Use for users, payments, and data that must survive immediate reads or restarts.
- **`obj.save_async()`**: Updates RAM cache immediately and queues a snapshot for the background Print Spooler worker. Use for high-frequency counters, logs, or analytics.

### Querying

```python
from sqlalchemy import select
from spack.db import get_session


async def get_user_messages(owner: str) -> list[ChatMessage]:
    async with get_session() as s:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.owner == owner)
            .order_by(ChatMessage.id.asc())
        )
        return list((await s.execute(stmt)).scalars().all())
```

---

## AI & 100+ Language Translator (`spack.ai`)

`spack.ai` re-exports `google-genai` and provides:

- `GeminiClient(api_key=None, model=None)` — async Gemini wrapper reading `GEMINI_API_KEY` from `.env`.
- `SPackTranslator` — two-tier cached HTML translator (`L1 RAM` + `L2 TranslationCache` DB table):
  - Automatically runs `await self.translator.warm_up()` during server startup right after `create_tables()`.
  - Returns in `0ms` when `target_lang` matches the project base language (e.g. `en`, `en-US`, `en-GB`).
  - Commits new translations immediately via `save_now()` so restarts never lose cache.
  - Uses Python's `html.parser.HTMLParser` (`_VisibleTextParser`) to translate only visible text nodes while skipping `<script>`, `<style>`, `<select>`, `<option>`, `<code>`, `<pre>`, attributes (like `placeholder`), and any element marked with `data-no-translate`.
- `ChooseLang(langs=None, style=None, current="en", all_langs=False, ctx=None)` — Dark-Glass capsule selector supporting 100+ languages (`uz`, `uz-cyrl`, `kaa`, `kk`, `tg`, `ky`, `ru`, `en-GB`, `en-US`, `tr`, `ar`, `zh-CN`, `ja`, `ko`, etc.).

```python
from spack.ai import GeminiClient
from spack.core import SPackWebAPP
from spack.core.response import PageResponse
from spack.ui import ChooseLang, Div, P

app = SPackWebAPP(auto_translate=True)
ai = GeminiClient(model="gemini-3.5-flash-lite")


@app.get("/")
async def home(ctx=None):
    reply = await ai.ask("Write a short greeting for developers.")
    return PageResponse(
        content=Div(
            ChooseLang(ctx=ctx),
            P("Welcome to SPack AI!"),
            # Never translated:
            P(reply, **{"data-no-translate": "true"}),
        ),
        title="SPack AI",
    )
```

---

## Telegram Bot (`spack.telegram`)

`spack.telegram` is a full re-export of `aiogram`:
`Bot`, `Dispatcher`, `Router`, `types`, `F`, `filters`, `enums`, `exceptions`, `fsm`, `utils`, `client`, `methods`, `webhook`, `__version__`, plus a module-level `__getattr__` fallback for 100% compatibility.

```python
from spack.telegram import Bot, Dispatcher, F, types
from spack.telegram.filters import CommandStart
from spack.tma import get_bot_token, get_webapp_url

token = get_bot_token()
bot = Bot(token=token) if token else None
dp = Dispatcher() if token else None

if dp is not None:
    @dp.message(CommandStart())
    async def cmd_start(message: types.Message):
        url = get_webapp_url()
        if url.startswith("https://"):
            kb = types.InlineKeyboardMarkup(
                inline_keyboard=[[
                    types.InlineKeyboardButton(
                        text="Open Mini App",
                        web_app=types.WebAppInfo(url=url),
                    )
                ]]
            )
            await message.answer("Open the app below:", reply_markup=kb)
        else:
            await message.answer(f"Open in browser: {url}")

    @dp.message(F.text)
    async def handle_message(message: types.Message):
        await message.answer(f"You said: {message.text}")
```

Pass `bot` and `dp` to `SPackWebAPP(bot=bot, dp=dp)`:
- On startup, SPack launches `asyncio.create_task(dp.start_polling(bot, handle_signals=False))`.
- On shutdown, SPack stops polling cleanly, silences disconnect noise, and closes `await bot.session.close()`.

---

## Telegram Mini App (`spack.tma`)

`spack.tma` provides:
- `get_bot_token(bot=None) -> str` — reads `bot.token` or `.env` `BOT_TOKEN`.
- `get_webapp_url() -> str` — reads `.env` `WEBAPP_URL` (defaults to `http://127.0.0.1:8000`).
- `verify_init_data(init_data: str, bot_token: str) -> dict | None` — verifies the official Telegram `WebAppData` HMAC-SHA256 signature and returns `{"id", "first_name", "username", "language_code"}` or `None`.

In the browser, `shell.py` automatically sends `window.Telegram?.WebApp?.initData` on every `/ws` message. `ws.py` verifies it and populates `ctx.user.tg_user`.

---

## Security, 2-Tier Tokens & Encrypted Builds

### 2-Tier Token System

- `ctx.user.token`: Stable session token for your application logic and database ownership.
- `ctx.user._ephemeral_secret`: Internal 5-second rotating secret exchanged automatically between `shell.py` and `ws.py`.

### `SPACK_SECRET` Encryption (`spack.security`)

SPack uses `.env` `SPACK_SECRET` with **`PBKDF2HMAC` (SHA-256) + `Fernet` (AES-128-CBC + HMAC-SHA256)** — no MAC-address locking, so encrypted builds work seamlessly across Docker containers and cloud VPS instances.

- `get_secret_key()` reads `SPACK_SECRET` from environment or `.env`. If missing, it generates `secrets.token_urlsafe(32)`, saves it to `.env`, and uses it automatically.
- `spack build` encrypts your project's `.py` files and `.env` into `dist/app.spack` **without modifying your original `app.py`**.
- `spack run` decrypts `dist/app.spack` directly in RAM when `app.py` is absent.

---

## Configuration & `.env` Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `SPACK_SECRET` | Master secret for `PBKDF2HMAC + Fernet` encryption | Auto-generated |
| `GEMINI_API_KEY` | Google AI Studio API key for `GeminiClient` & translator | `""` |
| `GEMINI_MODEL` | Default Gemini model ID | `gemini-3.5-flash-lite` |
| `BOT_TOKEN` | Telegram Bot token for `spack.telegram` & `spack.tma` | `""` |
| `WEBAPP_URL` | Telegram Mini App URL (`https://...` for inline WebApp button) | `http://127.0.0.1:8000` |
| `DATABASE_URL` | Async SQLAlchemy URL (`postgresql+asyncpg://...` or SQLite) | `sqlite+aiosqlite:///.spack/local.db` |

---

## CLI Reference

| Command | Description |
| :--- | :--- |
| `spack setup` | Interactive wizard creating folders, `spack.json`, and `.env` |
| `spack init` | Generates starter `app.py` and `AGENT_README.md` |
| `spack run [--host] [--port]` | Runs `app.py` or encrypted `dist/app.spack` in RAM |
| `spack build` | Encrypts project files into `dist/app.spack` using `SPACK_SECRET` |
| `spack logs` | Decrypts and prints application logs |
| `spack logs --errors` | Prints only `[ERROR]` entries |
| `spack logs --clear` | Deletes the encrypted log file |

---

## Complete Full-Stack Example

```python
from sqlalchemy import select
from spack.ai import GeminiClient
from spack.core import SPackWebAPP
from spack.core.response import PageResponse, PatchResponse
from spack.db import Field, Model, get_session
from spack.ui import BtnCyber, Button, ChooseLang, Div, GlassCard, H1, Input, P


class Note(Model):
    id = Field(int, primary_key=True)
    owner = Field(str, max_length=128)
    text = Field(str, max_length=65535)


app = SPackWebAPP(auto_translate=True)
ai = GeminiClient(model="gemini-3.5-flash-lite")


async def load_notes(owner: str) -> list[Note]:
    async with get_session() as s:
        stmt = select(Note).where(Note.owner == owner).order_by(Note.id.desc())
        return list((await s.execute(stmt)).scalars().all())


def render_notes(notes: list[Note]) -> Div:
    return Div(
        *[P(n.text, **{"data-no-translate": "true"}) for n in notes],
        id="notes-list",
    )


async def add_note(ctx=None, note_text: str = ""):
    text = (note_text or "").strip()
    if text:
        note = Note(owner=ctx.user.token, text=text)
        await note.save_now()
    return PatchResponse("notes-list", render_notes(await load_notes(ctx.user.token)))


add_token = app.spfbt(add_note)


@app.get("/")
async def home(ctx=None):
    notes = await load_notes(ctx.user.token)
    return PageResponse(
        content=Div(
            ChooseLang(ctx=ctx),
            H1("SPack Notes"),
            Input(id="note_text", name="note_text", placeholder="Write a note..."),
            Button(
                "Save",
                style=[BtnCyber],
                onclick=(
                    "const el = document.getElementById('note_text');"
                    f"window.spfbt('{add_token}', {{note_text: el.value}});"
                    "el.value = '';"
                ),
            ),
            render_notes(notes),
            style=[GlassCard],
        ),
        title="SPack Notes",
    )


if __name__ == "__main__":
    app.run()
```

---

## Deployment (VPS & Docker)

### VPS with Encrypted Bundle

1. Build locally:
   ```bash
   spack build
   ```
2. Copy only `dist/app.spack` and `.env` (containing `SPACK_SECRET`) to your server.
3. Install `spack-framework` and run:
   ```bash
   pip install spack-framework
   spack run --host 0.0.0.0 --port 8000
   ```

### Dockerfile Example

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir spack-framework
COPY dist/app.spack ./dist/app.spack
COPY .env ./.env
EXPOSE 8000
CMD ["spack", "run", "--host", "0.0.0.0", "--port", "8000"]
```

---

## Troubleshooting

- **`ImportError: cannot import name 'RenderResponse'`**: Use `PageResponse` from `spack.core.response`.
- **`AttributeError: 'str' object has no attribute '__module__'`**: Don't decorate with `@app.spfbt` and also call `app.spfbt(fn)` on the same function — do one or the other.
- **`InvalidToken` after upgrading to v0.2.0**: Old `dist/app.spack` bundles used MAC-based keys. Re-run `spack build` once to re-encrypt with `SPACK_SECRET`.
- **Telegram refuses WebApp button**: Telegram requires an `https://` URL for `InlineKeyboardButton(web_app=WebAppInfo(url=...))`. Check `WEBAPP_URL` in `.env`.
- **Translated text overlaps user data**: Add `**{"data-no-translate": "true"}` to any element containing user-generated content or usernames.

---

## License

MIT License — © Sardor Babakulov
