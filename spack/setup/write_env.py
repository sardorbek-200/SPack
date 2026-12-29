from pathlib import Path


def write_env(secrets: dict, env_path: str | Path = ".env") -> Path:
    """Write secret keys to a .env file."""
    path = Path(env_path)
    lines = [
        f"GEMINI_API_KEY={secrets.get('GEMINI_API_KEY', '')}",
        f"BOT_TOKEN={secrets.get('BOT_TOKEN', '')}",
        f"WEBAPP_URL={secrets.get('WEBAPP_URL', 'http://127.0.0.1:8000')}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
