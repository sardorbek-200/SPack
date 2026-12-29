def get_telegram_bot_token(default: str = "") -> str:
    prompt = (
        f"Telegram Bot Token (optional, Enter to skip) [{default}]: "
        if default
        else "Telegram Bot Token (optional, Enter to skip): "
    )
    value = input(prompt).strip()
    return value or default
