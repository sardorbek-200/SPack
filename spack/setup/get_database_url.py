DEFAULT_SQLITE_URL = "sqlite+aiosqlite:///.spack/local.db"


def get_database_url(default: str = "") -> str:
    prompt = (
        f"Database URL (Enter = {default or 'local SQLite .spack/local.db'}): "
    )
    value = input(prompt).strip()
    if value:
        return value
    return default or DEFAULT_SQLITE_URL
