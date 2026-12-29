def get_version(default: str = "0.1.0") -> str:
    value = input(f"Versiya [{default}]: ").strip()
    return value or default
