import asyncio
import hashlib
import hmac
import inspect
import secrets
import time
import traceback
from collections.abc import AsyncIterator, Callable
from typing import Any

from fastapi import WebSocket

from spack.security import write_secure_log
from .response import BaseResponse


EPHEMERAL_TTL = 5.0


class UserContext:
    """User context carrying the stable session token, language, and synced localStorage dict."""

    def __init__(
        self,
        token: str,
        lang: str = "en",
        localstorage: dict[str, Any] | None = None,
        _ephemeral_secret: str | None = None,
        tg_user: dict[str, Any] | None = None,
    ) -> None:
        self.token = token
        self.lang = lang or "en"
        self.localstorage: dict[str, Any] = dict(localstorage) if localstorage else {}
        self._ephemeral_secret = _ephemeral_secret
        self.tg_user: dict[str, Any] | None = tg_user


class WSContext:
    """Per-request context carrying the user's session dict and UserContext."""

    def __init__(
        self,
        websocket: WebSocket,
        sid: str,
        session: dict[str, Any],
        user: UserContext | None = None,
    ) -> None:
        self.websocket = websocket
        self.sid = sid
        self.session = session
        self.user = user or UserContext(token=sid)


class LiveConnector:
    """Persistent bidirectional live connection for a channel."""

    def __init__(self, websocket: WebSocket, channel: str, sid: str, session: dict[str, Any]) -> None:
        self.websocket = websocket
        self.channel = channel
        self.sid = sid
        self.session = session
        self._queue: asyncio.Queue[Any] = asyncio.Queue()
        self._closed = False

    async def send(self, data: Any) -> None:
        if not self._closed:
            await self.websocket.send_json(
                {"live": True, "channel": self.channel, "data": data}
            )

    async def push_incoming(self, data: Any) -> None:
        if not self._closed:
            await self._queue.put(data)

    async def listen(self) -> AsyncIterator[Any]:
        while not self._closed:
            item = await self._queue.get()
            if item is None:
                break
            yield item

    def close(self) -> None:
        self._closed = True
        self._queue.put_nowait(None)


class WSManager:
    """Unified WebSocket router supporting HTTP-over-WS, live rooms, LiveConnector, SPFBT, and AvtoCookie sessions."""

    def __init__(
        self,
        secret_key: str | None = None,
        auto_translate: bool = False,
        bot_token: str | None = None,
    ) -> None:
        self._routes: dict[tuple[str, str], Callable[..., Any]] = {}
        self._rooms: dict[str, set[WebSocket]] = {}
        self._spfbt: dict[str, Callable[..., Any]] = {}
        self._live_handlers: dict[str, Callable[..., Any]] = {}
        self._live_conns: dict[tuple[WebSocket, str], LiveConnector] = {}
        self._sessions: dict[str, dict[str, Any]] = {}
        self._token_meta: dict[str, float] = {}
        self.active_connections: set[WebSocket] = set()
        self._secret = (secret_key or secrets.token_hex(32)).encode("utf-8")
        self.bot_token = bot_token or ""
        self.auto_translate = auto_translate
        self.translator: Any = None
        if auto_translate:
            from spack.ai import SPackTranslator

            self.translator = SPackTranslator()

    def ensure_ephemeral_token(
        self,
        incoming_token: str | None = None,
        incoming_exp: float | None = None,
        lang: str | None = None,
    ) -> tuple[str, float, dict[str, Any], bool]:
        now = time.time()
        verified = self._verify_sid(incoming_token)
        stored_exp = self._token_meta.get(verified, 0.0) if verified else 0.0
        effective_exp = stored_exp or (float(incoming_exp) if incoming_exp else 0.0)

        if verified and now < effective_exp:
            sess = self._sessions.setdefault(verified, {})
            if lang and not sess.get("lang"):
                sess["lang"] = lang
            return verified, effective_exp, sess, False

        old_session = self._sessions.pop(verified, {}) if verified else {}
        if verified:
            self._token_meta.pop(verified, None)

        new_token = self._sign_sid(secrets.token_urlsafe(16))
        new_exp = now + EPHEMERAL_TTL
        if lang and not old_session.get("lang"):
            old_session["lang"] = lang
        self._sessions[new_token] = old_session
        self._token_meta[new_token] = new_exp
        return new_token, new_exp, old_session, True

    def _sign_sid(self, raw_sid: str) -> str:
        sig = hmac.new(self._secret, raw_sid.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
        return f"{raw_sid}.{sig}"

    def _verify_sid(self, token: str | None) -> str | None:
        if not token or "." not in token:
            return None
        raw_sid, sig = token.rsplit(".", 1)
        expected = hmac.new(self._secret, raw_sid.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
        if hmac.compare_digest(sig, expected):
            return token
        return None

    def ensure_session(self, incoming_sid: str | None = None) -> tuple[str, dict[str, Any], bool]:
        verified = self._verify_sid(incoming_sid)
        if verified and verified in self._sessions:
            return verified, self._sessions[verified], False
        if verified:
            self._sessions[verified] = {}
            return verified, self._sessions[verified], False
        new_sid = self._sign_sid(secrets.token_urlsafe(16))
        self._sessions[new_sid] = {}
        return new_sid, self._sessions[new_sid], True

    def _route(self, action: str, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            self._routes[(action.upper(), path)] = func
            return func

        return decorator

    def get(self, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._route("GET", path)

    def post(self, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._route("POST", path)

    def put(self, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._route("PUT", path)

    def delete(self, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._route("DELETE", path)

    def live(self, channel: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            self._live_handlers[channel] = func
            return func

        return decorator

    def register_spfbt(self, func: Callable[..., Any]) -> str:
        """Register a backend function under an opaque fn_<hash> token."""
        qualname = f"{func.__module__}.{func.__qualname__}"
        digest = hashlib.sha256(qualname.encode("utf-8")).hexdigest()[:12]
        token = f"fn_{digest}"
        self._spfbt[token] = func
        return token

    async def subscribe(self, websocket: WebSocket, room: str) -> None:
        self._rooms.setdefault(room, set()).add(websocket)

    async def unsubscribe(self, websocket: WebSocket, room: str) -> None:
        members = self._rooms.get(room)
        if members:
            members.discard(websocket)
            if not members:
                del self._rooms[room]

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)
        empty_rooms: list[str] = []
        for room, members in self._rooms.items():
            members.discard(websocket)
            if not members:
                empty_rooms.append(room)
        for room in empty_rooms:
            del self._rooms[room]

        stale_keys = [k for k in self._live_conns if k[0] is websocket]
        for key in stale_keys:
            conn = self._live_conns.pop(key)
            conn.close()

    async def close_all(self) -> None:
        conns = list(self.active_connections)
        self.active_connections.clear()
        for ws in conns:
            try:
                await ws.close()
            except Exception:
                pass

    async def broadcast(self, room: str, payload: Any) -> None:
        members = list(self._rooms.get(room, ()))
        for ws in members:
            try:
                await ws.send_json({"live": True, "room": room, "data": payload})
            except Exception:
                await self.unsubscribe(ws, room)

    async def _call_handler(
        self,
        func: Callable[..., Any],
        ctx: WSContext,
        kwargs: dict[str, Any],
    ) -> Any:
        sig = inspect.signature(func)
        params = sig.parameters
        has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
        if has_var_kw:
            filtered = kwargs
        else:
            filtered = {k: v for k, v in kwargs.items() if k in params and k != "ctx"}

        if "ctx" in params:
            result = func(ctx=ctx, **filtered)
        elif filtered:
            result = func(**filtered)
        else:
            result = func()
        if inspect.isawaitable(result):
            return await result
        return result

    async def _sync_user_storage(
        self,
        websocket: WebSocket,
        tok_session: dict[str, Any],
        user_ctx: UserContext,
        before_ls: dict[str, Any],
    ) -> None:
        tok_session["lang"] = user_ctx.lang
        tok_session["localstorage"] = dict(user_ctx.localstorage)
        changed = {
            k: v
            for k, v in user_ctx.localstorage.items()
            if before_ls.get(k) != v
        }
        if changed:
            await websocket.send_json({"type": "set_localstorage", "items": changed})
            if "spack_lang" in changed:
                await websocket.send_json({"type": "set_lang", "lang": changed["spack_lang"]})

    async def _send_result(
        self,
        websocket: WebSocket,
        req_id: Any,
        result: Any,
        lang: str | None = None,
    ) -> None:
        if isinstance(result, BaseResponse):
            payload = result.to_payload()
            if (
                self.auto_translate
                and self.translator is not None
                and lang
                and lang != "en"
                and payload.get("type") in ("render", "patch")
                and payload.get("html")
            ):
                write_secure_log(f"[AI] Translating page to {lang}")
                payload["html"] = await self.translator.translate_html(payload["html"], lang)
            if payload.get("type") == "render":
                payload["data"] = payload.get("html", "")
            if req_id is not None:
                payload["req_id"] = req_id
            payload["ok"] = True
            await websocket.send_json(payload)
            return
        await websocket.send_json({"req_id": req_id, "ok": True, "data": result})

    async def dispatch(self, websocket: WebSocket, data: dict[str, Any]) -> None:
        self.active_connections.add(websocket)
        req_id = data.get("req_id")
        incoming_sid = data.get("spack_sid")
        incoming_token = data.get("spack_token")
        incoming_exp = data.get("spack_exp")
        raw_lang = data.get("lang") or (data.get("headers") or {}).get("lang") or "en"
        incoming_lang = str(raw_lang).strip().lower() or "en"

        sid, session, is_new = self.ensure_session(incoming_sid)
        if is_new:
            await websocket.send_json({"type": "set_cookie", "name": "spack_sid", "value": sid})

        ephemeral_secret, expires_at, tok_session, rotated = self.ensure_ephemeral_token(
            incoming_token=incoming_token,
            incoming_exp=incoming_exp,
            lang=incoming_lang,
        )
        if rotated:
            await websocket.send_json({"type": "set_token", "token": ephemeral_secret, "expires_at": expires_at})

        tg_user: dict[str, Any] | None = None
        init_data = data.get("init_data")
        if init_data and self.bot_token:
            from spack.tma import verify_init_data

            tg_user = verify_init_data(str(init_data), self.bot_token)

        # Always sync incoming language from client localStorage so language switches take effect immediately
        tok_session["lang"] = incoming_lang
        stored_ls = dict(tok_session.get("localstorage", {}))
        stored_ls["spack_lang"] = incoming_lang
        user_lang = incoming_lang
        user_ctx = UserContext(
            token=sid,
            lang=user_lang,
            localstorage=stored_ls,
            _ephemeral_secret=ephemeral_secret,
            tg_user=tg_user,
        )
        before_ls = dict(user_ctx.localstorage)

        ctx = WSContext(websocket=websocket, sid=sid, session=session, user=user_ctx)
        action = str(data.get("action") or "").upper()

        if action in ("GET", "POST", "PUT", "DELETE"):
            path = str(data.get("path") or "/")
            body = data.get("body") or {}
            handler = self._routes.get((action, path))
            if handler is None:
                await websocket.send_json({"req_id": req_id, "ok": False, "error": "Route not found"})
                return
            started = time.perf_counter()
            try:
                res = await self._call_handler(handler, ctx, body if isinstance(body, dict) else {})
                target_lang = user_ctx.localstorage.get("spack_lang") or user_ctx.lang
                await self._sync_user_storage(websocket, tok_session, user_ctx, before_ls)
                await self._send_result(websocket, req_id, res, lang=target_lang)
                elapsed_ms = (time.perf_counter() - started) * 1000
                write_secure_log(f"[AUDIT] {action} {path} -> 200 ({elapsed_ms:.1f}ms)")
            except Exception as exc:
                traceback.print_exc()
                write_secure_log(f"[ERROR] {action} {path}: {traceback.format_exc()}", level="ERROR")
                await websocket.send_json({"req_id": req_id, "ok": False, "error": str(exc)})
            return

        if action == "SUB":
            room = str(data.get("room") or "default")
            await self.subscribe(websocket, room)
            await websocket.send_json({"req_id": req_id, "ok": True, "room": room, "subscribed": True})
            return

        if action == "UNSUB":
            room = str(data.get("room") or "default")
            await self.unsubscribe(websocket, room)
            await websocket.send_json({"req_id": req_id, "ok": True, "room": room, "subscribed": False})
            return

        if action == "LIVE":
            channel = str(data.get("channel") or "default")
            key = (websocket, channel)
            if "data" in data and key in self._live_conns:
                await self._live_conns[key].push_incoming(data["data"])
                return
            handler = self._live_handlers.get(channel)
            if handler is None:
                await websocket.send_json({"req_id": req_id, "ok": False, "error": "Live channel not found"})
                return
            conn = LiveConnector(websocket=websocket, channel=channel, sid=sid, session=session)
            self._live_conns[key] = conn
            asyncio.create_task(handler(conn))
            await websocket.send_json({"req_id": req_id, "ok": True, "channel": channel, "live": True})
            return

        if action == "SPFBT":
            fn_token = str(data.get("fn") or "")
            args = data.get("args") or {}
            handler = self._spfbt.get(fn_token)
            if handler is None:
                await websocket.send_json({"req_id": req_id, "ok": False, "error": "SPFBT function not found"})
                return
            started = time.perf_counter()
            try:
                res = await self._call_handler(handler, ctx, args if isinstance(args, dict) else {})
                target_lang = user_ctx.localstorage.get("spack_lang") or user_ctx.lang
                await self._sync_user_storage(websocket, tok_session, user_ctx, before_ls)
                await self._send_result(websocket, req_id, res, lang=target_lang)
                elapsed_ms = (time.perf_counter() - started) * 1000
                write_secure_log(f"[AUDIT] SPFBT {fn_token} -> 200 ({elapsed_ms:.1f}ms)")
            except Exception as exc:
                traceback.print_exc()
                write_secure_log(f"[ERROR] SPFBT {fn_token}: {traceback.format_exc()}", level="ERROR")
                await websocket.send_json({"req_id": req_id, "ok": False, "error": str(exc)})
            return
