def get_port(default: int = 8000) -> int:
    while True:
        raw = input(f"Port [{default}]: ").strip()
        if not raw:
            return default
        if raw.isdigit():
            return int(raw)
        print("Port raqam bo'lishi kerak.")
