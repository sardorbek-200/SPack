def get_virtual_domain(default: str = "loyiha.test") -> str:
    value = input(f"Virtual-Domen [{default}]: ").strip()
    return value or default
