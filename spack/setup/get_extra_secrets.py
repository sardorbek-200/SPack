import ast


def get_extra_secrets() -> dict:
    while True:
        raw = input("Qo'shimcha secretlar (format {'AUTHER': '...'}): ").strip()
        if not raw:
            return {}
        try:
            data = ast.literal_eval(raw)
            if isinstance(data, dict):
                return data
            print("Iltimos, dictionary formatida kiriting: {'KEY': 'VALUE'}")
        except (SyntaxError, ValueError):
            print("Noto'g'ri format. Misol: {'AUTHER': '...'}")
