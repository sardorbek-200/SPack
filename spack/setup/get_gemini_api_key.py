def get_gemini_api_key(default: str = "") -> str:
    prompt = (
        f"Gemini-API-KEY (vergul bilan bir nechta kalit) [{default}]: "
        if default
        else "Gemini-API-KEY (vergul bilan bir nechta kalit): "
    )
    value = input(prompt).strip()
    return value or default
