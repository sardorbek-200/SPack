from __future__ import annotations

from typing import Any

from spack.ai import SUPPORTED_LANGUAGES
from spack.security import write_secure_log
from .html import Option, Select

DEFAULT_LANGS = [
    "uz",
    "kaa",
    "kk",
    "tg",
    "ru",
    "en-GB",
    "en-US",
    "tr",
    "ar",
    "zh-CN",
    "es",
    "de",
    "fr",
    "ko",
    "ja",
]
_BOUND_TOKEN: str = ""


def bind_choose_lang_spfbt(ws_manager: Any) -> str:
    """Register the SPFBT handler that updates user.lang and localStorage."""
    global _BOUND_TOKEN

    async def _set_lang(ctx: Any = None, lang: str = "en") -> dict[str, Any]:
        selected = (lang or "en").strip()
        if ctx is not None and hasattr(ctx, "user"):
            ctx.user.lang = selected
            ctx.user.localstorage["spack_lang"] = selected
        write_secure_log(f"[AI] Language switched to: {selected}")
        return {"action": "reload_lang", "lang": selected}

    _set_lang.__qualname__ = "ChooseLang.set_lang"
    _BOUND_TOKEN = ws_manager.register_spfbt(_set_lang)
    return _BOUND_TOKEN


def _lang_label(code: str) -> str:
    info = SUPPORTED_LANGUAGES.get(code)
    if info:
        return info["label"]
    lower = code.lower()
    for k, v in SUPPORTED_LANGUAGES.items():
        if k.lower() == lower:
            return v["label"]
    return code.upper()


_SVG_ARROW = (
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' "
    "viewBox='0 0 24 24' fill='none' stroke='%2322d3ee' stroke-width='2.5' "
    "stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E\")"
)

_DEFAULT_SELECT_STYLE = (
    "appearance: none; -webkit-appearance: none; color-scheme: dark; "
    "width: auto; min-width: 140px; padding: 8px 34px 8px 14px; border-radius: 9999px; "
    "background-color: rgba(15, 23, 42, 0.75); "
    f"background-image: {_SVG_ARROW}; "
    "background-repeat: no-repeat; background-position: right 12px center; background-size: 12px; "
    "backdrop-filter: blur(12px); color: #f8fafc; "
    "border: 1px solid rgba(34, 211, 238, 0.35); "
    "font-size: 13px; font-weight: 500; cursor: pointer; outline: none; "
    "transition: border-color 0.2s ease, box-shadow 0.2s ease;"
)

_DEFAULT_OPTION_STYLE = "background: #0f172a; color: #f8fafc;"


def ChooseLang(
    langs: list[str] | None = None,
    style: Any = None,
    current: str = "en",
    all_langs: bool = False,
    ctx: Any = None,
) -> Select:
    """Ready-to-use language selector component supporting Central Asian and 100+ world languages."""
    if langs is not None:
        choices = langs
    elif all_langs:
        choices = list(SUPPORTED_LANGUAGES.keys())
    else:
        choices = DEFAULT_LANGS

    active_lang = current
    if ctx is not None and hasattr(ctx, "user"):
        active_lang = (
            getattr(ctx.user, "lang", None)
            or (getattr(ctx.user, "localstorage", None) or {}).get("spack_lang")
            or current
        )

    options = [
        Option(
            _lang_label(code),
            value=code,
            selected=(code.lower() == (active_lang or "").lower()),
            style=_DEFAULT_OPTION_STYLE,
        )
        for code in choices
    ]
    if _BOUND_TOKEN:
        onchange = (
            f"const lang = this.value;"
            f"localStorage.setItem('spack_lang', lang);"
            f"window.showTranslating && window.showTranslating(true);"
            f"window.spfbt('{_BOUND_TOKEN}', {{lang: lang}})"
            f".then((res) => {{"
            f"if (res && res.action === 'reload_lang' && res.lang) localStorage.setItem('spack_lang', res.lang);"
            f"window.navigate(location.pathname);"
            f"}});"
        )
    else:
        onchange = (
            "localStorage.setItem('spack_lang', this.value);"
            "window.showTranslating && window.showTranslating(true);"
            "window.navigate(location.pathname);"
        )
    final_style = style if style is not None else _DEFAULT_SELECT_STYLE
    return Select(*options, style=final_style, onchange=onchange, **{"data-spack-lang": "true"})
