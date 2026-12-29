import json
from typing import Any


class Component:
    """Base class for SPack UI components."""

    def render(self) -> str:
        return ""


def _collect_styles_from(node: Any, out: list[type]) -> None:
    if hasattr(node, "collect_styles"):
        out.extend(node.collect_styles())
    elif isinstance(node, (list, tuple)):
        for item in node:
            _collect_styles_from(item, out)
    elif isinstance(node, dict):
        for value in node.values():
            _collect_styles_from(value, out)


def _render_style_block(styles: list[type], style_id: str | None = None) -> str:
    if not styles:
        return ""
    try:
        from spack.ui.ss import SS
    except ImportError:
        return ""
    seen: set[str] = set()
    rules: list[str] = []
    for style in styles:
        if isinstance(style, type) and issubclass(style, SS) and style is not SS:
            if style.class_name not in seen and style._css_rule:
                seen.add(style.class_name)
                rules.append(style._css_rule)
    if not rules:
        return ""
    id_attr = f' id="{style_id}"' if style_id else ""
    return f"<style{id_attr}>\n{chr(10).join(rules)}\n</style>"


def _render_content(content: Any) -> str:
    if isinstance(content, Component):
        return content.render()
    if isinstance(content, (list, tuple)):
        return "".join(_render_content(item) for item in content)
    if isinstance(content, dict):
        parts: list[str] = []
        for tag, children in content.items():
            inner = _render_content(children)
            parts.append(f"<{tag}>{inner}</{tag}>")
        return "".join(parts)
    if content is None:
        return ""
    return str(content)


class BaseResponse:
    def __init__(self, status: int = 200) -> None:
        self.status = status

    def to_payload(self) -> dict[str, Any]:
        return {"status": self.status}


class PageResponse(BaseResponse):
    def __init__(self, content: Any, title: str | None = None, status: int = 200) -> None:
        super().__init__(status=status)
        self.content = content
        self.title = title

    def to_html(self) -> str:
        styles: list[type] = []
        _collect_styles_from(self.content, styles)
        parts: list[str] = []
        style_block = _render_style_block(styles, style_id="spack-ss")
        if style_block:
            parts.append(style_block)
        if self.title is not None:
            parts.append(f"<script>document.title = {json.dumps(self.title)};</script>")
        parts.append(_render_content(self.content))
        return "".join(parts)

    def to_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": "render",
            "html": self.to_html(),
            "status": self.status,
        }
        if self.title is not None:
            payload["title"] = self.title
        return payload


class PatchResponse(BaseResponse):
    def __init__(self, target_id: str, content: Any, status: int = 200) -> None:
        super().__init__(status=status)
        self.target_id = target_id
        self.content = content

    def to_html(self) -> str:
        styles: list[type] = []
        _collect_styles_from(self.content, styles)
        parts: list[str] = []
        style_block = _render_style_block(styles)
        if style_block:
            parts.append(style_block)
        parts.append(_render_content(self.content))
        return "".join(parts)

    def to_payload(self) -> dict[str, Any]:
        return {
            "type": "patch",
            "id": self.target_id,
            "html": self.to_html(),
            "status": self.status,
        }


class RedirectResponse(BaseResponse):
    def __init__(self, path: str, status: int = 302) -> None:
        super().__init__(status=status)
        self.path = path

    def to_payload(self) -> dict[str, Any]:
        return {
            "type": "redirect",
            "path": self.path,
            "status": self.status,
        }


class JSONResponse(BaseResponse):
    def __init__(self, data: Any, status: int = 200) -> None:
        super().__init__(status=status)
        self.data = data

    def to_payload(self) -> dict[str, Any]:
        return {
            "type": "json",
            "data": self.data,
            "status": self.status,
        }
