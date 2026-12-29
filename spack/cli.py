import argparse
import importlib
import os
import sys
from pathlib import Path

from spack.security import clear_encrypted_logs, encrypt_project, read_encrypted_logs
from spack.setup import run_setup


SAMPLE_APP_PY = '''from spack.core import SPackWebAPP
from spack.core.response import PageResponse, PatchResponse
from spack.ui import (
    BadgeCyber,
    BadgePill,
    BtnCyber,
    BtnGhost,
    BtnGlass,
    BtnLG,
    Button,
    Div,
    FlexCenter,
    FlexCol,
    FlexRow,
    FontBold,
    Gap4,
    Gap6,
    GlassCard,
    H1,
    H2,
    HoverLift,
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

app = SPackWebAPP()
server = app.app
_counter = {"value": 0}


def increment(ctx=None):
    _counter["value"] += 1
    return PatchResponse("counter-value", str(_counter["value"]))


def reset(ctx=None):
    _counter["value"] = 0
    return PatchResponse("counter-value", str(_counter["value"]))


increment_token = app.spfbt(increment)
reset_token = app.spfbt(reset)


@app.get("/")
async def home(ctx=None):
    return PageResponse(
        Div(
            Div(
                Div("● Live WebSocket • 1 GET + 1 WS", style=[BadgePill, BadgeCyber]),
                H1(
                    "Build Faster with SPack",
                    style=[Text4XL, FontBold, TextWhite],
                ),
                P(
                    "A lightweight full-stack Python framework with Virtual DOM diffing, scoped StyleSheets, and zero-boilerplate RPC.",
                    style=[TextSlate300],
                ),
                Div(
                    P("Interactive SPFBT Counter", style=[TextSlate300]),
                    Div(
                        str(_counter["value"]),
                        id="counter-value",
                        style=[Text4XL, FontBold, TextWhite],
                    ),
                    Div(
                        Button(
                            "Increment +1",
                            style=[BtnCyber, BtnLG, HoverLift],
                            on_click=increment_token,
                        ),
                        Button(
                            "Reset",
                            style=[BtnGhost, BtnLG],
                            on_click=reset_token,
                        ),
                        style=[FlexRow, FlexCenter, Gap4],
                    ),
                    style=[GlassCard, P6, FlexCol, FlexCenter, Gap4],
                ),
                Div(
                    Link("Architecture & About →", href="/about", style=[BtnGlass, BtnLG]),
                    style=[FlexRow, FlexCenter, Gap4],
                ),
                style=[P8, FlexCol, FlexCenter, Gap6, TextCenter],
            ),
            style=[MinHScreen, FlexCenter, P6],
        ),
        title="SPack — Modern Python Full-Stack",
    )


@app.get("/about")
async def about(ctx=None):
    return PageResponse(
        Div(
            Div(
                Div("● Architecture Overview", style=[BadgePill, BadgeCyber]),
                H1("Why SPack?", style=[Text4XL, FontBold, TextWhite]),
                Div(
                    Div(
                        H2("1 GET + 1 WS", style=[Text2XL, FontBold, TextWhite]),
                        P("A single thin HTML shell and one persistent WebSocket carry every route and action.", style=[TextSlate300]),
                        style=[GlassCard, P6, HoverLift],
                    ),
                    Div(
                        H2("Virtual DOM Diffing", style=[Text2XL, FontBold, TextWhite]),
                        P("Minimal zero-dependency JS patches only the exact nodes that change.", style=[TextSlate300]),
                        style=[GlassCard, P6, HoverLift],
                    ),
                    Div(
                        H2("100% Python UI", style=[Text2XL, FontBold, TextWhite]),
                        P("Build layouts and scoped styles directly in Python using SS StyleSheets.", style=[TextSlate300]),
                        style=[GlassCard, P6, HoverLift],
                    ),
                    style=[FlexCol, Gap4],
                ),
                Link("← Back Home", href="/", style=[BtnCyber, BtnLG]),
                style=[P8, FlexCol, FlexCenter, Gap6, TextCenter],
            ),
            style=[MinHScreen, FlexCenter, P6],
        ),
        title="About — SPack",
    )


if __name__ == "__main__":
    app.run()
'''


AGENT_README_MD = '''# AGENT_README.md — SPack Framework Guide for AI Coding Agents

You are working inside an **SPack Framework** (`spack-framework` v0.2.0+) project. Follow these exact conventions when reading, creating, or modifying code.

## Architecture
- **1 GET + 1 WS + Virtual DOM**: One thin HTML shell served over HTTP, everything else (routes, forms, RPC, live channels) travels over `/ws`.
- Do NOT introduce React, Vue, Vite, npm, or separate frontend build pipelines unless explicitly asked.

## Correct Imports & Signatures
```python
from spack.core import SPackWebAPP
from spack.core.response import (
    PageResponse,      # NOT RenderResponse!
    PatchResponse,     # PatchResponse(target_id="...", content=...)
    RedirectResponse,  # RedirectResponse("/path")
    JSONResponse,      # JSONResponse({"key": "value"})
)
from spack.db import Model, Field, get_session
from spack.ai import GeminiClient, SPackTranslator, SUPPORTED_LANGUAGES
from spack.ui import (
    Div, Span, P, H1, H2, Button, Input, Textarea, Select, Option, Form, Link,
    ChooseLang, GlassCard, CyberBox, BtnCyber, BtnGlass, BtnGhost,
    FlexCenter, FlexCol, FlexRow, Grid, Gap4, Gap6, P6, P8,
)
from spack.telegram import Bot, Dispatcher, Router, types, F
from spack.telegram.filters import CommandStart
from spack.tma import get_bot_token, get_webapp_url, verify_init_data
```

## Critical Rules (Avoid Common Pitfalls)
1. **Response classes**:
   - Always use `PageResponse(content=..., title=...)` (never `RenderResponse`).
   - Always use `PatchResponse(target_id="...", content=...)` (not `id=` / `html=`).
2. **SPFBT registration**:
   - `app.spfbt(func)` returns a `str` token.
   - NEVER decorate with `@app.spfbt` AND call `app.spfbt(func)` again on the same name.
   - Recommended pattern:
     ```python
     async def my_action(ctx=None, value: str = ""):
         return PatchResponse("target-id", value)

     my_token = app.spfbt(my_action)
     ```
3. **Database persistence (`spack.db`)**:
   - Use `await obj.save_now()` for critical writes (users, messages, auth, payments) — inserts immediately when `id is None`.
   - Use `obj.save_async()` only for high-throughput, non-critical background writes.
4. **Translation (`auto_translate=True`)**:
   - Add `**{"data-no-translate": "true"}` to user-generated text, usernames, chat messages, or dynamic IDs.
   - Use `ChooseLang(ctx=ctx)` for language selection; do not strip `data-spack-lang="true"`.
5. **Security & Tokens**:
   - Use `ctx.user.token` (stable session token) for DB ownership and auth.
   - Do not rely on `ctx.user._ephemeral_secret` in app logic (internal 5s rotating transport secret).
   - Encryption uses `SPACK_SECRET` in `.env` (`PBKDF2HMAC + Fernet`), never MAC addresses.
6. **Telegram Bot & Mini App**:
   - Pass `bot` and `dp` directly to `SPackWebAPP(bot=bot, dp=dp)`.
   - Guard bot creation when `BOT_TOKEN` is empty so the web app still runs standalone.
   - Check `ctx.user.tg_user` for verified Telegram Mini App users.
   - Only attach `WebAppInfo(url=...)` inline buttons when `get_webapp_url()` starts with `https://`.
7. **CLI**:
   - Run: `spack run`
   - Build encrypted bundle: `spack build` (writes `dist/app.spack`, never modifies `app.py`)
   - Logs: `spack logs`, `spack logs --errors`, `spack logs --clear`
'''


def main() -> None:
    parser = argparse.ArgumentParser(prog="spack", description="Spack framework CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("setup", help="Initialize the spack project structure")
    subparsers.add_parser("init", help="Create a sample app.py in the current directory")
    run_parser = subparsers.add_parser("run", help="Run the SPack application with uvicorn")
    run_parser.add_argument("--host", default="127.0.0.1")
    run_parser.add_argument("--port", type=int, default=None)
    subparsers.add_parser("build", help="Encrypt project into dist/app.spack")
    logs_parser = subparsers.add_parser("logs", aliases=["log"], help="Read and print encrypted logs")
    logs_parser.add_argument("--errors", action="store_true", help="Show only [ERROR] log entries")
    logs_parser.add_argument("--clear", action="store_true", help="Clear the encrypted log file")

    args = parser.parse_args()

    if args.command == "setup":
        run_setup()
        print("Spack project structure created.")
    elif args.command == "init":
        app_file = Path("app.py")
        app_file.write_text(SAMPLE_APP_PY, encoding="utf-8")
        agent_readme = Path("AGENT_README.md")
        agent_readme.write_text(AGENT_README_MD, encoding="utf-8")
        print(f"Created {app_file} and {agent_readme}")
    elif args.command == "run":
        import uvicorn

        cwd = os.getcwd()
        if cwd not in sys.path:
            sys.path.insert(0, cwd)

        if Path("app.py").is_file():
            module = importlib.import_module("app")
            app_obj = getattr(module, "app", None)
            if hasattr(app_obj, "app"):
                uvicorn.run(
                    app_obj.app,
                    host=args.host,
                    port=args.port or getattr(app_obj, "port", 8000),
                    timeout_graceful_shutdown=1,
                )
            elif hasattr(module, "server"):
                uvicorn.run(
                    module.server,
                    host=args.host,
                    port=args.port or 8000,
                    timeout_graceful_shutdown=1,
                )
            else:
                uvicorn.run(
                    app_obj,
                    host=args.host,
                    port=args.port or 8000,
                    timeout_graceful_shutdown=1,
                )
        elif Path("dist/app.spack").is_file():
            from spack.security import load_project

            project_files = load_project()
            modules = project_files.get("modules", {}) if isinstance(project_files, dict) else {}
            if "app.py" not in modules:
                print("Error: dist/app.spack does not contain app.py")
                sys.exit(1)
            ns: dict[str, object] = {"__name__": "app", "__file__": "dist/app.spack/app.py"}
            exec(compile(modules["app.py"], "app.py", "exec"), ns)
            app_obj = ns.get("app")
            if hasattr(app_obj, "app"):
                uvicorn.run(
                    app_obj.app,
                    host=args.host,
                    port=args.port or getattr(app_obj, "port", 8000),
                    timeout_graceful_shutdown=1,
                )
            elif "server" in ns:
                uvicorn.run(
                    ns["server"],
                    host=args.host,
                    port=args.port or 8000,
                    timeout_graceful_shutdown=1,
                )
            else:
                uvicorn.run(
                    app_obj,
                    host=args.host,
                    port=args.port or 8000,
                    timeout_graceful_shutdown=1,
                )
        else:
            uvicorn.run(
                "spack.core:app",
                host=args.host,
                port=args.port or 8000,
                timeout_graceful_shutdown=1,
            )
    elif args.command == "build":
        out = encrypt_project()
        print(f"Encrypted project written to {out}")
    elif args.command in ("logs", "log"):
        if args.clear:
            clear_encrypted_logs()
            print("Logs cleared.")
        else:
            entries = read_encrypted_logs()
            if args.errors:
                entries = [
                    e
                    for e in entries
                    if e.get("level") == "ERROR" or "[ERROR]" in str(e.get("message", ""))
                ]
            if not entries:
                print("No encrypted logs found.")
            for entry in entries:
                print(f"[{entry.get('timestamp')}] {entry.get('level')}: {entry.get('message')}")


if __name__ == "__main__":
    main()
