def get_author(default: str = "") -> str:
    prompt = f"Muallif [{default}]: " if default else "Muallif: "
    value = input(prompt).strip()
    return value or default
