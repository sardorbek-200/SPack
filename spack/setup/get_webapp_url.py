def get_webapp_url(default: str = "http://127.0.0.1:8000") -> str:
    effective = default or "http://127.0.0.1:8000"
    prompt = f"Telegram Mini App URL (Enter = {effective}): "
    value = input(prompt).strip()
    return value or effective
