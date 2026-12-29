from typing import Any


def _format_props(mapping: dict[str, Any]) -> str:
    lines: list[str] = []
    for key, value in mapping.items():
        if key.startswith("_") or callable(value) or isinstance(value, type):
            continue
        css_prop = key.replace("_", "-")
        lines.append(f"{css_prop}: {value};")
    return " ".join(lines)


class _SSMeta(type):
    def __new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any]) -> type:
        cls = super().__new__(mcs, name, bases, namespace)
        if name == "SS" and not bases:
            cls.class_name = ""
            cls._css_rule = ""
            return cls

        class_name = f"sp-{name}"
        cls.class_name = class_name

        base_props = {
            k: v
            for k, v in namespace.items()
            if not k.startswith("_") and not callable(v) and not isinstance(v, type)
        }
        rules: list[str] = []
        if base_props:
            rules.append(f".{class_name} {{ {_format_props(base_props)} }}")

        for k, v in namespace.items():
            if not k.startswith("_") and isinstance(v, type):
                pseudo_props = {
                    pk: pv
                    for pk, pv in vars(v).items()
                    if not pk.startswith("_") and not callable(pv) and not isinstance(pv, type)
                }
                if pseudo_props:
                    rules.append(f".{class_name}:{k} {{ {_format_props(pseudo_props)} }}")

        cls._css_rule = "\n".join(rules)
        return cls


class SS(metaclass=_SSMeta):
    """Python StyleSheet engine that compiles class attributes to scoped CSS."""

    class_name: str = ""
    _css_rule: str = ""

    @classmethod
    def to_css(cls) -> str:
        return cls._css_rule

    @staticmethod
    def collect_css(styles: list[type] | set[type] | tuple[type, ...]) -> str:
        seen: set[str] = set()
        chunks: list[str] = []
        for style in styles:
            if isinstance(style, type) and issubclass(style, SS) and style is not SS:
                if style.class_name not in seen and style._css_rule:
                    seen.add(style.class_name)
                    chunks.append(style._css_rule)
        if not chunks:
            return ""
        return f"<style>\n{chr(10).join(chunks)}\n</style>"
