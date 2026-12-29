import json
from pathlib import Path

from spack import setup as create_structure
from spack.security import get_mac_hash

from .get_author import get_author
from .get_database_url import get_database_url
from .get_encrypt_on_build import get_encrypt_on_build
from .get_gemini_api_key import get_gemini_api_key
from .get_github_repo import get_github_repo
from .get_mac_logs import get_mac_logs
from .get_port import get_port
from .get_project_name import get_project_name
from .get_telegram_bot_token import get_telegram_bot_token
from .get_version import get_version
from .get_virtual_domain import get_virtual_domain
from .get_webapp_url import get_webapp_url
from .write_env import write_env


def _load_existing_env(env_path: Path = Path(".env")) -> dict[str, str]:
    if not env_path.is_file():
        return {}
    data: dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        data[key.strip()] = value.strip()
    return data


def _load_existing_config(config_path: Path = Path("spack.json")) -> dict:
    if not config_path.is_file():
        return {}
    try:
        return json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def run_setup() -> dict:
    existing_env = _load_existing_env()
    existing_cfg = _load_existing_config()

    project_name = get_project_name(existing_cfg.get("project_name", ""))
    version = get_version(existing_cfg.get("version", "0.1.0"))
    author = get_author(existing_cfg.get("author", ""))
    gemini_api_key = get_gemini_api_key(existing_env.get("GEMINI_API_KEY", ""))
    bot_token = get_telegram_bot_token(existing_env.get("BOT_TOKEN", ""))
    webapp_url = get_webapp_url(existing_env.get("WEBAPP_URL", "http://127.0.0.1:8000"))
    database_url = get_database_url(existing_env.get("DATABASE_URL", ""))
    domain = get_virtual_domain(existing_cfg.get("domain", "loyiha.test"))
    port = get_port(int(existing_cfg.get("port", 8000)))
    github_url = get_github_repo(existing_cfg.get("github_url", ""))
    encrypt_build = get_encrypt_on_build(bool(existing_cfg.get("encrypt_build", False)))
    mac_logs = get_mac_logs(bool(existing_cfg.get("mac_logs", False)))
    mac_hash = existing_cfg.get("mac_hash") or get_mac_hash()

    config = {
        "project_name": project_name,
        "version": version,
        "author": author,
        "port": port,
        "domain": domain,
        "github_url": github_url,
        "encrypt_build": encrypt_build,
        "mac_logs": mac_logs,
        "mac_hash": mac_hash,
    }
    secrets = {
        "GEMINI_API_KEY": gemini_api_key,
        "BOT_TOKEN": bot_token,
        "WEBAPP_URL": webapp_url,
        "DATABASE_URL": database_url,
    }

    create_structure()
    write_env(secrets)
    Path("spack.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return {"config": config, "secrets": secrets}
