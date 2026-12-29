import asyncio
import inspect
import json
import os
import sys
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from spack.db import create_tables, flush_spool, init_db, start_spooler
from spack.security import flush_logs, load_project, write_secure_log
from .shell import THIN_SHELL_HTML
from .ws import WSManager


def _normalize_hooks(hooks: Callable | list[Callable] | None) -> list[Callable]:
    if hooks is None:
        return []
    if callable(hooks):
        return [hooks]
    return list(hooks)


async def _run_hooks(hooks: list[Callable]) -> None:
    for hook in hooks:
        result = hook()
        if inspect.isawaitable(result):
            await result


class SPackWebAPP:
    def __init__(
        self,
        startup: Callable | list[Callable] | None = None,
        shutdown: Callable | list[Callable] | None = None,
        tasks: list[Callable] | None = None,
        auto_translate: bool = False,
        bot: Any = None,
        dp: Any = None,
    ) -> None:
        self.startup = _normalize_hooks(startup)
        self.shutdown = _normalize_hooks(shutdown)
        self.tasks: list[Callable] = list(tasks) if tasks else []
        self._bg_tasks: list[asyncio.Task[Any]] = []
        self.bot = bot
        self.dp = dp
        self._bot_task: asyncio.Task[Any] | None = None

        self.project = load_project()
        self.auto_translate = auto_translate
        from spack.tma import get_bot_token

        self.bot_token = get_bot_token(bot)
        self.ws = WSManager(auto_translate=auto_translate, bot_token=self.bot_token)
        self.translator = self.ws.translator
        self.ws.auto_translate = auto_translate
        self.ws.translator = self.translator

        config_path = Path("spack.json")
        config: dict[str, Any] = {}
        if config_path.is_file():
            try:
                config = json.loads(config_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                config = {}

        self.config = config
        self.port: int = int(config.get("port", 8000))
        self.debug: bool = bool(config.get("debug", False))

        @asynccontextmanager
        async def lifespan(_app: FastAPI):
            if sys.platform == "win32":
                loop = asyncio.get_running_loop()
                default_handler = loop.get_exception_handler()

                def _win_exc_handler(lp: asyncio.AbstractEventLoop, context: dict[str, Any]) -> None:
                    exc = context.get("exception")
                    if isinstance(exc, ConnectionResetError) and getattr(exc, "winerror", None) == 10054:
                        return
                    if default_handler is not None:
                        default_handler(lp, context)
                    else:
                        lp.default_exception_handler(context)

                loop.set_exception_handler(_win_exc_handler)

            self.log("SPack application startup")
            init_db()
            await create_tables()
            if self.translator is not None:
                await self.translator.warm_up()
            start_spooler()
            await _run_hooks(self.startup)
            if self.bot is not None and self.dp is not None:
                self._bot_task = asyncio.create_task(
                    self.dp.start_polling(self.bot, handle_signals=False)
                )
            self._bg_tasks = [asyncio.create_task(task()) for task in self.tasks]
            try:
                yield
            finally:
                await self.ws.close_all()
                if self._bot_task is not None:
                    import logging

                    logging.getLogger("aiogram.dispatcher").setLevel(logging.CRITICAL)
                    if self.dp is not None and hasattr(self.dp, "stop_polling"):
                        try:
                            await self.dp.stop_polling()
                        except Exception:
                            pass
                    self._bot_task.cancel()
                    try:
                        await self._bot_task
                    except (asyncio.CancelledError, Exception):
                        pass
                    self._bot_task = None
                if self.bot is not None and hasattr(self.bot, "session"):
                    try:
                        await self.bot.session.close()
                    except Exception:
                        pass
                for bg_task in self._bg_tasks:
                    bg_task.cancel()
                if self._bg_tasks:
                    await asyncio.gather(*self._bg_tasks, return_exceptions=True)
                self._bg_tasks.clear()
                await _run_hooks(self.shutdown)
                await flush_spool()
                self.log("SPack application shutdown")
                flush_logs()
                os._exit(0)

        self.app = FastAPI(lifespan=lifespan)

        @self.app.get("/{path:path}", response_class=HTMLResponse)
        async def shell(path: str) -> HTMLResponse:
            cache_control = "no-store" if self.debug else "public, max-age=3600"
            return HTMLResponse(
                content=THIN_SHELL_HTML,
                headers={"Cache-Control": cache_control},
            )

        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket) -> None:
            await websocket.accept()
            try:
                while True:
                    data = await websocket.receive_json()
                    await self.ws.dispatch(websocket, data)
            except WebSocketDisconnect:
                self.ws.disconnect(websocket)

    def get(self, path: str) -> Callable:
        return self.ws.get(path)

    def post(self, path: str) -> Callable:
        return self.ws.post(path)

    def put(self, path: str) -> Callable:
        return self.ws.put(path)

    def delete(self, path: str) -> Callable:
        return self.ws.delete(path)

    def spfbt(self, func: Callable) -> str:
        return self.ws.register_spfbt(func)

    def live(self, channel: str) -> Callable:
        return self.ws.live(channel)

    def log(self, message: str) -> None:
        write_secure_log(message)

    def run(self, host: str = "127.0.0.1", port: int | None = None) -> None:
        import uvicorn

        uvicorn.run(
            self.app,
            host=host,
            port=port or self.port,
            timeout_graceful_shutdown=1,
        )
