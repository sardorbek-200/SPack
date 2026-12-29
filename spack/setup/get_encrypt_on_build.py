def get_encrypt_on_build(default: bool = False) -> bool:
    while True:
        raw = input(
            f"Encrypt Project on Build (True/False) [{default}]: "
        ).strip().lower()
        if not raw:
            return default
        if raw in ("false", "f", "no", "n", "0"):
            return False
        if raw in ("true", "t", "yes", "y", "1"):
            return True
        print("Iltimos, True yoki False kiriting.")
