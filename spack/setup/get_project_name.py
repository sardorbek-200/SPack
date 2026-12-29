def get_project_name(default: str = "") -> str:
    prompt = f"Project nomi [{default}]: " if default else "Project nomi: "
    value = input(prompt).strip()
    return value or default
