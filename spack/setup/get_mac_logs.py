def get_mac_logs(default: bool = False) -> bool:
    while True:
        raw = input(
            f"Logs with MAC ID (True/False) [{default}]: "
        ).strip().lower()
        if not raw:
            return default
        if raw in ("false", "f", "no", "n", "0"):
            return False
        if raw in ("true", "t", "yes", "y", "1"):
            return True
        print("Iltimos, True yoki False kiriting.")
