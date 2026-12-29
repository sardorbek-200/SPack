from __future__ import annotations

import asyncio
import os
import platform
import secrets
import shutil
import subprocess
from collections import OrderedDict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Self

from sqlalchemy import Boolean, Float, Integer, LargeBinary, String, event, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, declared_attr, mapped_column


class Base(DeclarativeBase):
    """Base model class for SPack SQLAlchemy models."""


_TYPE_MAP: dict[type[Any], Any] = {
    int: Integer,
    float: Float,
    bool: Boolean,
    bytes: LargeBinary,
}


def Field(
    py_type: Any,
    primary_key: bool = False,
    unique: bool = False,
    default: Any = None,
    max_length: int = 255,
) -> Any:
    """Short helper returning a standard SQLAlchemy mapped_column."""
    kwargs: dict[str, Any] = {
        "primary_key": primary_key,
        "unique": unique,
    }
    if default is not None:
        kwargs["default"] = default
    if py_type is str:
        sql_type = String(max_length)
    else:
        sql_type = _TYPE_MAP.get(py_type, py_type)
    return mapped_column(sql_type, **kwargs)


_MAX_RAM_CACHE = 10_000
_ram_cache: OrderedDict[tuple[type[Any], Any], Any] = OrderedDict()
_spool_queue: dict[tuple[type[Any], Any], dict[str, Any]] = {}
_spool_event: asyncio.Event | None = None
_spool_task: asyncio.Task[None] | None = None


def _get_spool_event() -> asyncio.Event:
    global _spool_event
    if _spool_event is None:
        _spool_event = asyncio.Event()
    return _spool_event


def _cache_put(key: tuple[type[Any], Any], obj: Any) -> None:
    if key in _ram_cache:
        _ram_cache.move_to_end(key)
    _ram_cache[key] = obj
    while len(_ram_cache) > _MAX_RAM_CACHE:
        _ram_cache.popitem(last=False)


async def _drain_spool_once() -> None:
    if not _spool_queue:
        return
    batch = list(_spool_queue.items())
    _spool_queue.clear()
    async with get_session() as s:
        for (model_cls, _pk), snapshot in batch:
            await s.merge(model_cls(**snapshot))


async def _spool_worker() -> None:
    ev = _get_spool_event()
    while True:
        await ev.wait()
        ev.clear()
        try:
            await _drain_spool_once()
        except Exception:
            pass


def start_spooler() -> None:
    """Start the continuous background spooler worker if an event loop is running."""
    global _spool_task
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if _spool_task is None or _spool_task.done():
        _spool_task = loop.create_task(_spool_worker())


async def flush_spool() -> None:
    """Flush all pending queued objects to the database and stop the spooler worker."""
    global _spool_task
    if _spool_queue:
        await _drain_spool_once()
    if _spool_task is not None and not _spool_task.done():
        _spool_task.cancel()
        try:
            await _spool_task
        except asyncio.CancelledError:
            pass
    _spool_task = None


class Model(Base):
    """Declarative base with automatic table name and async CRUD helpers."""

    __abstract__ = True

    @declared_attr.directive
    def __tablename__(cls) -> str:
        name = cls.__name__.lower()
        return name if name.endswith("s") else f"{name}s"

    @classmethod
    async def all(cls, session: AsyncSession) -> list[Self]:
        result = await session.execute(select(cls))
        return list(result.scalars().all())

    @classmethod
    async def create(cls, session: AsyncSession, **kwargs: Any) -> Self:
        obj = cls(**kwargs)
        session.add(obj)
        await session.flush()
        await session.refresh(obj)
        return obj

    def _snapshot(self) -> dict[str, Any]:
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}

    @classmethod
    async def get_cached(cls, pk: Any) -> Self | None:
        """Read object from RAM cache first, falling back to the database."""
        key = (cls, pk)
        cached = _ram_cache.get(key)
        if cached is not None:
            _ram_cache.move_to_end(key)
            return cached
        async with get_session() as s:
            obj = await s.get(cls, pk)
            if obj is not None:
                _cache_put(key, obj)
            return obj

    def save_async(self) -> None:
        """Update RAM cache and enqueue a pure dict snapshot for background spool write."""
        pk = getattr(self, "id", id(self))
        key = (self.__class__, pk)
        _cache_put(key, self)
        _spool_queue[key] = self._snapshot()
        start_spooler()
        _get_spool_event().set()

    async def save_now(self) -> Self:
        """Immediately insert (when id is None) or merge and commit to the database."""
        snapshot = self._snapshot()
        raw_id = snapshot.get("id")
        async with get_session() as s:
            if raw_id is None:
                snapshot.pop("id", None)
                instance = self.__class__(**snapshot)
                s.add(instance)
                await s.commit()
                await s.refresh(instance)
                saved = instance
            else:
                merged = await s.merge(self.__class__(**snapshot))
                await s.commit()
                await s.refresh(merged)
                saved = merged
        pk = getattr(saved, "id", id(saved))
        self.id = pk
        _cache_put((self.__class__, pk), saved)
        return saved

    _spfbt_tokens: dict[str, str] = {}

    @classmethod
    def bind_spfbt(cls, ws_manager: Any, target_id: str | None = None) -> dict[str, str]:
        """Register on_create, on_update, and on_delete SPFBT tokens for this model."""
        from spack.core.response import PatchResponse

        dom_target = target_id or f"{cls.__tablename__}-list"

        async def _on_create(ctx: Any = None, **kwargs: Any) -> PatchResponse:
            async with get_session() as s:
                item = await cls.create(s, **kwargs)
            return PatchResponse(dom_target, str(getattr(item, "id", "")))

        async def _on_update(ctx: Any = None, id: Any = None, **kwargs: Any) -> PatchResponse:
            async with get_session() as s:
                obj = await s.get(cls, id)
                if obj is not None:
                    for key, value in kwargs.items():
                        if hasattr(obj, key):
                            setattr(obj, key, value)
                    await s.flush()
                    await s.refresh(obj)
            return PatchResponse(dom_target, str(id if id is not None else ""))

        async def _on_delete(ctx: Any = None, id: Any = None) -> PatchResponse:
            async with get_session() as s:
                obj = await s.get(cls, id)
                if obj is not None:
                    await s.delete(obj)
                    await s.flush()
            return PatchResponse(dom_target, "")

        _on_create.__qualname__ = f"{cls.__qualname__}.on_create"
        _on_update.__qualname__ = f"{cls.__qualname__}.on_update"
        _on_delete.__qualname__ = f"{cls.__qualname__}.on_delete"

        tokens = {
            "create": ws_manager.register_spfbt(_on_create),
            "update": ws_manager.register_spfbt(_on_update),
            "delete": ws_manager.register_spfbt(_on_delete),
        }
        cls._spfbt_tokens = tokens
        return tokens

    @classmethod
    def create_action(cls) -> str:
        return cls._spfbt_tokens.get("create", "")

    @classmethod
    def update_action(cls, item_id: Any = None) -> str:
        token = cls._spfbt_tokens.get("update", "")
        return f"{token}:{item_id}" if item_id is not None else token

    @classmethod
    def delete_action(cls, item_id: Any = None) -> str:
        token = cls._spfbt_tokens.get("delete", "")
        return f"{token}:{item_id}" if item_id is not None else token


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _read_env_database_url(env_path: Path) -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if not env_path.is_file():
        return None
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if key.strip() == "DATABASE_URL":
            val = value.strip().strip('"').strip("'")
            if val:
                return val
    return None


def _write_env_database_url(env_path: Path, url: str) -> None:
    lines: list[str] = []
    if env_path.is_file():
        lines = env_path.read_text(encoding="utf-8").splitlines()
    updated = False
    new_lines: list[str] = []
    for line in lines:
        if line.strip().startswith("DATABASE_URL="):
            new_lines.append(f"DATABASE_URL={url}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"DATABASE_URL={url}")
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def _provision_postgres(env_path: Path) -> str | None:
    if platform.system().lower() != "linux" or shutil.which("psql") is None:
        return None
    db_name = f"spack_{Path.cwd().name.lower().replace('-', '_')}"
    db_user = f"{db_name}_user"
    db_pass = secrets.token_urlsafe(24)
    try:
        subprocess.run(
            [
                "psql",
                "-U",
                "postgres",
                "-c",
                f"CREATE USER {db_user} WITH PASSWORD '{db_pass}';",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            [
                "psql",
                "-U",
                "postgres",
                "-c",
                f"CREATE DATABASE {db_name} OWNER {db_user};",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except Exception:
        return None

    url = f"postgresql+asyncpg://{db_user}:{db_pass}@localhost:5432/{db_name}"
    _write_env_database_url(env_path, url)
    os.environ["DATABASE_URL"] = url
    return url


def init_db(database_url: str | None = None) -> AsyncEngine:
    """Initialize the async SQLAlchemy engine and session factory (Zero-Config)."""
    global _engine, _session_factory

    env_path = Path(".env")
    url = database_url or _read_env_database_url(env_path)

    if not url:
        url = _provision_postgres(env_path)

    if not url:
        db_dir = Path(".spack")
        db_dir.mkdir(parents=True, exist_ok=True)
        url = "sqlite+aiosqlite:///.spack/local.db"

    _engine = create_async_engine(url, echo=False, future=True)
    if url.startswith("sqlite"):
        @event.listens_for(_engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_conn: Any, _connection_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA busy_timeout=5000;")
            cursor.close()
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    return _engine


def get_engine() -> AsyncEngine:
    if _engine is None:
        return init_db()
    return _engine


async def create_tables() -> None:
    """Create all tables defined on Base.metadata."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    """Async context manager yielding an AsyncSession."""
    global _session_factory
    if _session_factory is None:
        init_db()
    assert _session_factory is not None
    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


session = get_session
