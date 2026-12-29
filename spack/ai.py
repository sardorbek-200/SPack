from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

from sqlalchemy import select

from spack.db import Field, Model, get_session
from spack.security import write_secure_log


def _load_dotenv(env_path: Path = Path(".env")) -> None:
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


_load_dotenv()

try:
    from google import genai
    from google.genai import types

    Client = genai.Client
except ImportError:
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]
    Client = None  # type: ignore[assignment]

GEMINI_MODELS: list[str] = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-helium",
    "gemini-4-hydrogen",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
]
DEFAULT_MODEL = "gemini-3.5-flash-lite"

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    # Central Asia
    "uz": {"label": "Oʻzbekcha", "prompt_name": "Uzbek language in Latin script"},
    "uz-cyrl": {"label": "Ўзбекча", "prompt_name": "Uzbek language in Cyrillic script"},
    "kaa": {"label": "Qaraqalpaqsha", "prompt_name": "Karakalpak language in Latin script"},
    "kk": {"label": "Қазақша", "prompt_name": "Kazakh language in Cyrillic script"},
    "tg": {"label": "Тоҷикӣ", "prompt_name": "Tajik language in Cyrillic script"},
    "ky": {"label": "Кыргызча", "prompt_name": "Kyrgyz language in Cyrillic script"},
    "tk": {"label": "Türkmençe", "prompt_name": "Turkmen language in Latin script"},
    # Major world languages
    "en-GB": {"label": "English (UK)", "prompt_name": "British English"},
    "en-US": {"label": "English (US)", "prompt_name": "American English"},
    "en": {"label": "English", "prompt_name": "English"},
    "ru": {"label": "Русский", "prompt_name": "Russian"},
    "tr": {"label": "Türkçe", "prompt_name": "Turkish"},
    "ar": {"label": "العربية", "prompt_name": "Arabic"},
    "zh-CN": {"label": "简体中文", "prompt_name": "Simplified Chinese"},
    "zh-TW": {"label": "繁體中文", "prompt_name": "Traditional Chinese"},
    "ja": {"label": "日本語", "prompt_name": "Japanese"},
    "ko": {"label": "한국어", "prompt_name": "Korean"},
    "es": {"label": "Español", "prompt_name": "Spanish"},
    "fr": {"label": "Français", "prompt_name": "French"},
    "de": {"label": "Deutsch", "prompt_name": "German"},
    "it": {"label": "Italiano", "prompt_name": "Italian"},
    "pt": {"label": "Português", "prompt_name": "Portuguese"},
    "hi": {"label": "हिन्दी", "prompt_name": "Hindi"},
    "fa": {"label": "فارسی", "prompt_name": "Persian (Farsi)"},
    "ur": {"label": "اردو", "prompt_name": "Urdu"},
    "az": {"label": "Azərbaycan", "prompt_name": "Azerbaijani"},
    "uk": {"label": "Українська", "prompt_name": "Ukrainian"},
    "id": {"label": "Bahasa Indonesia", "prompt_name": "Indonesian"},
    "ms": {"label": "Bahasa Melayu", "prompt_name": "Malay"},
    "th": {"label": "ไทย", "prompt_name": "Thai"},
    "vi": {"label": "Tiếng Việt", "prompt_name": "Vietnamese"},
    "pl": {"label": "Polski", "prompt_name": "Polish"},
    "nl": {"label": "Nederlands", "prompt_name": "Dutch"},
    "sv": {"label": "Svenska", "prompt_name": "Swedish"},
    "no": {"label": "Norsk", "prompt_name": "Norwegian"},
    "da": {"label": "Dansk", "prompt_name": "Danish"},
    "fi": {"label": "Suomi", "prompt_name": "Finnish"},
    "cs": {"label": "Čeština", "prompt_name": "Czech"},
    "sk": {"label": "Slovenčina", "prompt_name": "Slovak"},
    "hu": {"label": "Magyar", "prompt_name": "Hungarian"},
    "ro": {"label": "Română", "prompt_name": "Romanian"},
    "bg": {"label": "Български", "prompt_name": "Bulgarian"},
    "el": {"label": "Ελληνικά", "prompt_name": "Greek"},
    "he": {"label": "עברית", "prompt_name": "Hebrew"},
    "be": {"label": "Беларуская", "prompt_name": "Belarusian"},
    "ka": {"label": "ქართული", "prompt_name": "Georgian"},
    "hy": {"label": "Հայերեն", "prompt_name": "Armenian"},
    "mn": {"label": "Монгол", "prompt_name": "Mongolian"},
    "bn": {"label": "বাংলা", "prompt_name": "Bengali"},
    "pa": {"label": "ਪੰਜਾਬੀ", "prompt_name": "Punjabi"},
    "ta": {"label": "தமிழ்", "prompt_name": "Tamil"},
    "te": {"label": "తెలుగు", "prompt_name": "Telugu"},
    "mr": {"label": "मराठी", "prompt_name": "Marathi"},
    "gu": {"label": "ગુજરાતી", "prompt_name": "Gujarati"},
    "kn": {"label": "ಕನ್ನಡ", "prompt_name": "Kannada"},
    "ml": {"label": "മലയാളം", "prompt_name": "Malayalam"},
    "ne": {"label": "नेपाली", "prompt_name": "Nepali"},
    "si": {"label": "සිංහල", "prompt_name": "Sinhala"},
    "my": {"label": "မြန်မာ", "prompt_name": "Burmese"},
    "km": {"label": "ខ្មែរ", "prompt_name": "Khmer"},
    "lo": {"label": "ລາວ", "prompt_name": "Lao"},
    "tl": {"label": "Filipino", "prompt_name": "Filipino (Tagalog)"},
    "sw": {"label": "Kiswahili", "prompt_name": "Swahili"},
    "am": {"label": "አማርኛ", "prompt_name": "Amharic"},
    "ha": {"label": "Hausa", "prompt_name": "Hausa"},
    "yo": {"label": "Yorùbá", "prompt_name": "Yoruba"},
    "ig": {"label": "Igbo", "prompt_name": "Igbo"},
    "zu": {"label": "isiZulu", "prompt_name": "Zulu"},
    "af": {"label": "Afrikaans", "prompt_name": "Afrikaans"},
    "so": {"label": "Soomaali", "prompt_name": "Somali"},
    "ps": {"label": "پښتو", "prompt_name": "Pashto"},
    "ku": {"label": "Kurdî", "prompt_name": "Kurdish"},
    "ug": {"label": "ئۇيغۇرچە", "prompt_name": "Uyghur"},
    "tt": {"label": "Татарча", "prompt_name": "Tatar"},
    "ba": {"label": "Башҡортса", "prompt_name": "Bashkir"},
    "sr": {"label": "Српски", "prompt_name": "Serbian"},
    "hr": {"label": "Hrvatski", "prompt_name": "Croatian"},
    "bs": {"label": "Bosanski", "prompt_name": "Bosnian"},
    "sl": {"label": "Slovenščina", "prompt_name": "Slovenian"},
    "mk": {"label": "Македонски", "prompt_name": "Macedonian"},
    "sq": {"label": "Shqip", "prompt_name": "Albanian"},
    "lt": {"label": "Lietuvių", "prompt_name": "Lithuanian"},
    "lv": {"label": "Latviešu", "prompt_name": "Latvian"},
    "et": {"label": "Eesti", "prompt_name": "Estonian"},
    "is": {"label": "Íslenska", "prompt_name": "Icelandic"},
    "ga": {"label": "Gaeilge", "prompt_name": "Irish"},
    "cy": {"label": "Cymraeg", "prompt_name": "Welsh"},
    "mt": {"label": "Malti", "prompt_name": "Maltese"},
    "ca": {"label": "Català", "prompt_name": "Catalan"},
    "eu": {"label": "Euskara", "prompt_name": "Basque"},
    "gl": {"label": "Galego", "prompt_name": "Galician"},
    "lb": {"label": "Lëtzebuergesch", "prompt_name": "Luxembourgish"},
    "eo": {"label": "Esperanto", "prompt_name": "Esperanto"},
    "la": {"label": "Latina", "prompt_name": "Latin"},
    "jv": {"label": "Basa Jawa", "prompt_name": "Javanese"},
    "su": {"label": "Basa Sunda", "prompt_name": "Sundanese"},
    "ceb": {"label": "Cebuano", "prompt_name": "Cebuano"},
    "haw": {"label": "ʻŌlelo Hawaiʻi", "prompt_name": "Hawaiian"},
    "mi": {"label": "Te Reo Māori", "prompt_name": "Maori"},
    "sm": {"label": "Gagana Sāmoa", "prompt_name": "Samoan"},
    "ht": {"label": "Kreyòl Ayisyen", "prompt_name": "Haitian Creole"},
    "yi": {"label": "ייִדיש", "prompt_name": "Yiddish"},
    "sd": {"label": "سنڌي", "prompt_name": "Sindhi"},
    "or": {"label": "ଓଡ଼ିଆ", "prompt_name": "Odia"},
    "as": {"label": "অসমীয়া", "prompt_name": "Assamese"},
    "bo": {"label": "བོད་ཡིག", "prompt_name": "Tibetan"},
    "dz": {"label": "རྫོང་ཁ", "prompt_name": "Dzongkha"},
    "ti": {"label": "ትግርኛ", "prompt_name": "Tigrinya"},
    "om": {"label": "Oromoo", "prompt_name": "Oromo"},
    "rw": {"label": "Kinyarwanda", "prompt_name": "Kinyarwanda"},
    "sn": {"label": "chiShona", "prompt_name": "Shona"},
    "xh": {"label": "isiXhosa", "prompt_name": "Xhosa"},
    "st": {"label": "Sesotho", "prompt_name": "Southern Sotho"},
    "tn": {"label": "Setswana", "prompt_name": "Tswana"},
    "lg": {"label": "Luganda", "prompt_name": "Luganda"},
    "mg": {"label": "Malagasy", "prompt_name": "Malagasy"},
    "cy-gb": {"label": "Cymraeg (UK)", "prompt_name": "Welsh"},
    "pt-BR": {"label": "Português (BR)", "prompt_name": "Brazilian Portuguese"},
    "es-MX": {"label": "Español (MX)", "prompt_name": "Mexican Spanish"},
    "fr-CA": {"label": "Français (CA)", "prompt_name": "Canadian French"},
}


def get_language_prompt(code: str) -> str:
    """Return the descriptive prompt language name for an ISO/BCP-47 language code."""
    if not code:
        return "English"
    info = SUPPORTED_LANGUAGES.get(code)
    if info:
        return info["prompt_name"]
    lower = code.lower()
    for k, v in SUPPORTED_LANGUAGES.items():
        if k.lower() == lower:
            return v["prompt_name"]
    return f"language with code '{code}'"


__all__ = [
    "genai",
    "types",
    "Client",
    "GeminiClient",
    "SPackTranslator",
    "SUPPORTED_LANGUAGES",
    "get_language_prompt",
]


class GeminiClient:
    """Async Gemini client built on the official google-genai SDK."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        _load_dotenv()
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.model = model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
        self._client: Any = None
        if not self.api_key:
            msg = "[AI ERROR] GEMINI_API_KEY not found in .env"
            print(msg)
            write_secure_log(msg, level="ERROR")
        elif Client is not None:
            self._client = Client(api_key=self.api_key)

    async def ask(
        self,
        prompt: str,
        model: str | None = None,
        system: str | None = None,
    ) -> str:
        used_model = model or self.model
        if not self.api_key:
            msg = "[AI ERROR] GEMINI_API_KEY not found in .env"
            print(msg)
            write_secure_log(msg, level="ERROR")
            return prompt
        if self._client is None:
            if Client is None:
                msg = "[AI ERROR] google-genai package is not installed"
                print(msg)
                write_secure_log(msg, level="ERROR")
                return prompt
            self._client = Client(api_key=self.api_key)

        started = time.perf_counter()
        try:
            config = None
            if system and types is not None:
                config = types.GenerateContentConfig(system_instruction=system)
            response = await self._client.aio.models.generate_content(
                model=used_model,
                contents=prompt,
                config=config,
            )
            elapsed_ms = (time.perf_counter() - started) * 1000
            actual_model = getattr(response, "model_version", None) or used_model
            write_secure_log(
                f"[AI] Model: {actual_model} | Action: ask | Time: {elapsed_ms:.1f}ms"
            )
            return getattr(response, "text", "") or ""
        except Exception as exc:
            write_secure_log(f"[AI ERROR] {exc}", level="ERROR")
            return prompt

    async def list_models(self) -> list[str]:
        """Fetch live available model IDs from AI Studio."""
        if self._client is None:
            return list(GEMINI_MODELS)
        try:
            models: list[str] = []
            async for m in await self._client.aio.models.list():
                name = getattr(m, "name", "")
                if name:
                    models.append(str(name).replace("models/", ""))
            return models
        except Exception as exc:
            write_secure_log(f"[AI ERROR] {exc}", level="ERROR")
            return list(GEMINI_MODELS)

    def live_connect(self, model: str | None = None, config: Any = None) -> Any:
        """Return the async live.connect context manager for Gemini Live models."""
        used_model = model or self.model
        if self._client is None:
            raise RuntimeError("Gemini client is not initialized (missing GEMINI_API_KEY or google-genai)")
        write_secure_log(f"[AI] Model: {used_model} | Action: live_connect | Time: 0.0ms")
        return self._client.aio.live.connect(model=used_model, config=config)


class TranslationCache(Model):
    """L2 SQLAlchemy database cache for AI translations."""

    id = Field(int, primary_key=True)
    lang = Field(str, max_length=16)
    source_hash = Field(str, max_length=64)
    source_text = Field(str, max_length=65535)
    translated_text = Field(str, max_length=65535)


_TOKEN_OR_TAG_RE = re.compile(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<[^>]+>)", re.IGNORECASE | re.DOTALL)
_HAS_LETTER_RE = re.compile(r"[A-Za-z]")


def _should_translate_text(text: str) -> bool:
    stripped = text.strip()
    if not stripped or not _HAS_LETTER_RE.search(stripped):
        return False
    # Skip opaque session/ephemeral tokens (long unbroken strings with digits/dots/dashes)
    if " " not in stripped and len(stripped) >= 20 and ("." in stripped or "_" in stripped or "-" in stripped):
        return False
    return True


from html.parser import HTMLParser


class _VisibleTextParser(HTMLParser):
    """Collect visible text nodes while skipping script, style, select, option, and data-no-translate elements."""

    _SKIP_TAGS = {"script", "style", "select", "option", "code", "pre"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.tokens: list[tuple[str, str]] = []
        self._skip_depth = 0
        self._no_translate_stack: list[bool] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        has_no_translate = any(k.lower() == "data-no-translate" for k, _ in attrs)
        self._no_translate_stack.append(has_no_translate)
        if tag.lower() in self._SKIP_TAGS or has_no_translate:
            self._skip_depth += 1
        self.tokens.append(("tag", self.get_starttag_text() or f"<{tag}>"))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tokens.append(("tag", self.get_starttag_text() or f"<{tag}/>"))

    def handle_endtag(self, tag: str) -> None:
        was_no_translate = self._no_translate_stack.pop() if self._no_translate_stack else False
        if (tag.lower() in self._SKIP_TAGS or was_no_translate) and self._skip_depth > 0:
            self._skip_depth -= 1
        self.tokens.append(("tag", f"</{tag}>"))

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            self.tokens.append(("raw", data))
        else:
            self.tokens.append(("text", data))

    def handle_comment(self, data: str) -> None:
        self.tokens.append(("raw", f"<!--{data}-->"))

    def handle_entityref(self, name: str) -> None:
        self.tokens.append(("raw", f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self.tokens.append(("raw", f"&#{name};"))

    def handle_decl(self, decl: str) -> None:
        self.tokens.append(("raw", f"<!{decl}>"))


class SPackTranslator:
    """Two-tier (L1 RAM + L2 DB) text-node cached async HTML translator backed by GeminiClient."""

    def __init__(self, client: GeminiClient | None = None, base_lang: str = "en") -> None:
        self.client = client or GeminiClient()
        self.base_lang = (base_lang or "en").strip().lower()
        self._l1_cache: dict[tuple[str, str], str] = {}

    async def warm_up(self) -> int:
        """Load all persisted translations from L2 DB into L1 RAM cache."""
        count = 0
        try:
            async with get_session() as s:
                rows = (await s.execute(select(TranslationCache))).scalars().all()
                for row in rows:
                    row_lang = (row.lang or "").strip().lower()
                    self._l1_cache[(row_lang, row.source_hash)] = row.translated_text
                    count += 1
            write_secure_log(f"[AI] Warmed up {count} cached translations from DB")
        except Exception as exc:
            write_secure_log(f"[AI ERROR] Failed to warm up translation cache: {exc}", level="ERROR")
        return count

    @staticmethod
    def _hash_text(lang: str, text: str) -> str:
        return hashlib.sha256(f"{lang}:{text}".encode("utf-8")).hexdigest()

    async def translate(self, text: str, target_lang: str) -> str:
        lang = (target_lang or "en").strip().lower()
        base = (self.base_lang or "en").strip().lower()
        if not text or lang == base or lang.split("-")[0] == base.split("-")[0]:
            return text
        started = time.perf_counter()

        parser = _VisibleTextParser()
        parser.feed(text)
        parser.close()

        unique_texts: list[str] = []
        seen: set[str] = set()
        for kind, val in parser.tokens:
            if kind == "text" and _should_translate_text(val):
                s = val.strip()
                if s not in seen:
                    seen.add(s)
                    unique_texts.append(s)

        if not unique_texts:
            return text

        resolved: dict[str, str] = {}
        missing_hashes: dict[str, str] = {}
        cached_count = 0

        # L1 RAM cache lookup
        for item in unique_texts:
            h = self._hash_text(lang, item)
            key = (lang, h)
            if key in self._l1_cache:
                resolved[item] = self._l1_cache[key]
                cached_count += 1
            else:
                missing_hashes[h] = item

        # L2 DB cache lookup
        if missing_hashes:
            async with get_session() as s:
                stmt = select(TranslationCache).where(
                    TranslationCache.lang == lang,
                    TranslationCache.source_hash.in_(list(missing_hashes.keys())),
                )
                rows = (await s.execute(stmt)).scalars().all()
                for row in rows:
                    orig = missing_hashes.pop(row.source_hash, None)
                    if orig is not None:
                        self._l1_cache[(lang, row.source_hash)] = row.translated_text
                        resolved[orig] = row.translated_text
                        cached_count += 1

        new_items = list(missing_hashes.values())
        new_count = 0

        if new_items:
            prompt_lang = get_language_prompt(lang)
            system = (
                f"Translate each string in the JSON array into {prompt_lang}. "
                "Return ONLY a valid JSON array of translated strings in the exact same order and length. "
                "Do not add markdown code fences or explanations."
            )
            raw = await self.client.ask(json.dumps(new_items, ensure_ascii=False), system=system)
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
            try:
                translated_list = json.loads(cleaned)
            except Exception as exc:
                write_secure_log(f"[AI ERROR] Failed to parse batch translation JSON: {exc}", level="ERROR")
                translated_list = new_items

            if isinstance(translated_list, list) and len(translated_list) == len(new_items):
                for orig, trans in zip(new_items, translated_list):
                    trans_str = str(trans)
                    h = self._hash_text(lang, orig)
                    self._l1_cache[(lang, h)] = trans_str
                    resolved[orig] = trans_str
                    entry = TranslationCache(
                        lang=lang,
                        source_hash=h,
                        source_text=orig,
                        translated_text=trans_str,
                    )
                    await entry.save_now()
                    new_count += 1
            else:
                for orig in new_items:
                    resolved[orig] = orig

        # Rebuild HTML preserving whitespace around each text node
        rebuilt: list[str] = []
        for kind, val in parser.tokens:
            if kind == "text":
                stripped = val.strip()
                if stripped in resolved:
                    leading = val[: len(val) - len(val.lstrip())]
                    trailing = val[len(val.rstrip()) :]
                    rebuilt.append(f"{leading}{resolved[stripped]}{trailing}")
                else:
                    rebuilt.append(val)
            else:
                rebuilt.append(val)

        elapsed_ms = (time.perf_counter() - started) * 1000
        if new_count == 0:
            write_secure_log(
                f"[AI] Cache HIT ({cached_count} items) for '{lang}' (0 tokens, {elapsed_ms:.1f}ms)"
            )
        else:
            write_secure_log(
                f"[AI] Gemini ({self.client.model}) translated {new_count} items, {cached_count} from cache ({elapsed_ms:.1f}ms)"
            )
        return "".join(rebuilt)

    translate_html = translate
