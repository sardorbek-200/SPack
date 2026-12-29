import base64
import hashlib
import json
import os
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

_KDF_SALT = b"spack-framework-v0.2-secret-salt"


def _write_env_var(env_path: Path, key: str, value: str) -> None:
    lines: list[str] = []
    if env_path.is_file():
        lines = env_path.read_text(encoding="utf-8").splitlines()
    updated = False
    new_lines: list[str] = []
    for line in lines:
        if line.strip().startswith(f"{key}="):
            new_lines.append(f"{key}={value}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"{key}={value}")
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def get_secret_key(env_path: str | Path = ".env") -> str:
    """Read SPACK_SECRET from env or .env; auto-generate and save if missing."""
    existing = os.environ.get("SPACK_SECRET", "").strip()
    if existing:
        return existing
    path = Path(env_path)
    if path.is_file():
        parsed = _parse_env(path.read_text(encoding="utf-8"))
        val = parsed.get("SPACK_SECRET", "").strip().strip('"').strip("'")
        if val:
            os.environ["SPACK_SECRET"] = val
            return val
    new_secret = secrets.token_urlsafe(32)
    _write_env_var(path, "SPACK_SECRET", new_secret)
    os.environ["SPACK_SECRET"] = new_secret
    return new_secret


def get_mac_hash() -> str:
    """Backward-compatible helper returning SHA-256 hex digest of SPACK_SECRET."""
    return hashlib.sha256(get_secret_key().encode("utf-8")).hexdigest()


def _get_fernet(secret: str | None = None) -> Fernet:
    """Derive a Fernet key from SPACK_SECRET using PBKDF2HMAC (SHA-256)."""
    resolved = secret or get_secret_key()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=_KDF_SALT,
        iterations=100_000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(resolved.encode("utf-8")))
    return Fernet(key)


def _parse_env(content: str) -> dict[str, str]:
    """Parse simple KEY=VALUE lines from .env content."""
    env_vars: dict[str, str] = {}
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        env_vars[key.strip()] = value.strip()
    return env_vars


def _collect_files(root: Path, dir_names: tuple[str, ...]) -> dict[str, str]:
    """Read text files from the given subdirectories relative to root."""
    files: dict[str, str] = {}
    for name in dir_names:
        directory = root / name
        if not directory.is_dir():
            continue
        for file_path in sorted(directory.rglob("*")):
            if "__pycache__" in file_path.parts or file_path.suffix == ".pyc":
                continue
            if file_path.is_file():
                rel_path = file_path.relative_to(root).as_posix()
                files[rel_path] = file_path.read_text(encoding="utf-8")
    return files


def encrypt_project(
    base_dir: str | Path = ".",
    output_path: str | Path = "dist/app.spack",
    mac_hash: str | None = None,
) -> Path:
    """Bundle .env, Page/, Components/ (Companents/), and api/ and encrypt to dist/app.spack."""
    root = Path(base_dir)
    env_file = root / ".env"
    env_content = env_file.read_text(encoding="utf-8") if env_file.is_file() else ""

    modules = _collect_files(root, ("Page", "Components", "Companents", "api"))
    for py_file in sorted(root.glob("*.py")):
        if py_file.is_file():
            modules[py_file.name] = py_file.read_text(encoding="utf-8")

    bundle = {
        "env": env_content,
        "modules": modules,
    }

    payload = json.dumps(bundle, ensure_ascii=False).encode("utf-8")
    encrypted = _get_fernet(mac_hash).encrypt(payload)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(encrypted)
    return out


def load_project(
    base_dir: str | Path = ".",
    bundle_path: str | Path = "dist/app.spack",
    mac_hash: str | None = None,
) -> dict:
    """Load project from encrypted dist/app.spack in RAM, or fall back to plain files."""
    root = Path(base_dir)
    spack_file = Path(bundle_path)

    if spack_file.is_file():
        encrypted = spack_file.read_bytes()
        try:
            decrypted = _get_fernet(mac_hash).decrypt(encrypted)
            bundle = json.loads(decrypted.decode("utf-8"))
            env_vars = _parse_env(bundle.get("env", ""))
            os.environ.update(env_vars)
            return {
                "encrypted": True,
                "env": env_vars,
                "modules": bundle.get("modules", {}),
            }
        except Exception:
            if not (root / "app.py").is_file():
                raise
            print("[SPack WARNING] Existing dist/app.spack uses an old key. Re-run 'spack build' to update it.")

    env_file = root / ".env"
    env_content = env_file.read_text(encoding="utf-8") if env_file.is_file() else ""
    env_vars = _parse_env(env_content)
    os.environ.update(env_vars)
    modules = _collect_files(root, ("Page", "Components", "Companents", "api"))
    return {
        "encrypted": False,
        "env": env_vars,
        "modules": modules,
    }


_log_buffer: list[tuple[Path, bytes]] = []
_log_lock = threading.Lock()
_log_event = threading.Event()
_log_thread: threading.Thread | None = None


def _flush_log_buffer_once() -> None:
    with _log_lock:
        if not _log_buffer:
            return
        batch = list(_log_buffer)
        _log_buffer.clear()
    for path, token in batch:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("ab") as f:
                f.write(token + b"\n")
        except OSError:
            pass


def _log_worker() -> None:
    while True:
        _log_event.wait()
        _log_event.clear()
        _flush_log_buffer_once()


def _ensure_log_thread() -> None:
    global _log_thread
    if _log_thread is None or not _log_thread.is_alive():
        _log_thread = threading.Thread(target=_log_worker, daemon=True)
        _log_thread.start()


def flush_logs() -> None:
    """Synchronously flush all buffered encrypted logs to disk."""
    _flush_log_buffer_once()


def write_encrypted_log(
    message: str,
    log_path: str | Path = "logs/app.log.enc",
    level: str = "INFO",
    mac_hash: str | None = None,
) -> Path:
    """Encrypt a log entry with the MAC address hash and buffer it for async disk write."""
    path = Path(log_path)

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "message": message,
    }
    token = _get_fernet(mac_hash).encrypt(
        json.dumps(entry, ensure_ascii=False).encode("utf-8")
    )
    with _log_lock:
        _log_buffer.append((path, token))
    _ensure_log_thread()
    _log_event.set()
    return path


def read_encrypted_logs(
    log_path: str | Path = "logs/app.log.enc",
    mac_hash: str | None = None,
) -> list[dict]:
    """Decrypt and return all log entries from the encrypted log file."""
    path = Path(log_path)
    if not path.is_file():
        return []

    fernet = _get_fernet(mac_hash)
    entries: list[dict] = []
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        decrypted = fernet.decrypt(line)
        entries.append(json.loads(decrypted.decode("utf-8")))
    return entries


write_secure_log = write_encrypted_log
read_secure_log = read_encrypted_logs


def clear_encrypted_logs(log_path: str | Path = "logs/app.log.enc") -> None:
    """Remove the encrypted log file if it exists."""
    path = Path(log_path)
    if path.is_file():
        path.unlink()


clear_secure_logs = clear_encrypted_logs
