def get_github_repo(default: str = "") -> str:
    prompt = f"GitHub URL [{default}]: " if default else "GitHub URL: "
    value = input(prompt).strip()
    return value or default
