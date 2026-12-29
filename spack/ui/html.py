import hashlib
import html as _html
from typing import Any

from spack.core.response import Component
from .ss import SS


VOID_TAGS = {"img", "input", "br", "hr", "meta", "link"}


def _spfbt_token_for(fn: Any) -> str:
    if isinstance(fn, str):
        return fn
    qualname = f"{getattr(fn, '__module__', '')}.{getattr(fn, '__qualname__', str(fn))}"
    digest = hashlib.sha256(qualname.encode("utf-8")).hexdigest()[:12]
    return f"fn_{digest}"


class Element(Component):
    """Base HTML element component with tree representation, SS styling, and SPFBT events."""

    tag: str = "div"
    _registered_styles: list[type[SS]] = []

    def __init__(
        self,
        *children: Any,
        id: str | None = None,
        class_name: str | None = None,
        style: type[SS] | list[type[SS]] | tuple[type[SS], ...] | dict[str, Any] | str | None = None,
        on_click: Any = None,
        **attrs: Any,
    ) -> None:
        self.children: list[Any] = list(children)
        self.attrs: dict[str, Any] = {}
        self.styles: list[type[SS]] = []

        if id is not None:
            self.attrs["id"] = id

        classes: list[str] = []
        if class_name:
            classes.append(class_name)

        if isinstance(style, (list, tuple)):
            for item in style:
                if isinstance(item, type) and issubclass(item, SS) and item is not SS:
                    classes.append(item.class_name)
                    self.styles.append(item)
                    if item not in Element._registered_styles:
                        Element._registered_styles.append(item)
        elif isinstance(style, type) and issubclass(style, SS) and style is not SS:
            classes.append(style.class_name)
            self.styles.append(style)
            if style not in Element._registered_styles:
                Element._registered_styles.append(style)
        elif isinstance(style, dict):
            inline = "; ".join(f"{k.replace('_', '-')}: {v}" for k, v in style.items())
            if inline:
                self.attrs["style"] = inline
        elif isinstance(style, str) and style:
            self.attrs["style"] = style

        if classes:
            self.attrs["class"] = " ".join(classes)

        if on_click is not None:
            token = _spfbt_token_for(on_click)
            self.attrs["onclick"] = f"window.spfbt('{token}')"

        for key, value in attrs.items():
            if value is None or value is False:
                continue
            attr_name = key.rstrip("_").replace("_", "-")
            self.attrs[attr_name] = value

    def to_tree(self) -> dict[str, Any]:
        rendered_children: list[Any] = []
        for child in self.children:
            if isinstance(child, Element):
                rendered_children.append(child.to_tree())
            else:
                rendered_children.append(child)
        return {self.tag: rendered_children}

    def collect_styles(self) -> list[type[SS]]:
        found: list[type[SS]] = list(self.styles)
        for child in self.children:
            if isinstance(child, Element):
                found.extend(child.collect_styles())
        return found

    def _render_attrs(self) -> str:
        parts: list[str] = []
        for key, value in self.attrs.items():
            if value is True:
                parts.append(key)
            else:
                parts.append(f'{key}="{_html.escape(str(value), quote=True)}"')
        return (" " + " ".join(parts)) if parts else ""

    def render(self) -> str:
        attr_str = self._render_attrs()
        if self.tag in VOID_TAGS:
            return f"<{self.tag}{attr_str} />"

        inner_parts: list[str] = []
        for child in self.children:
            if isinstance(child, Component):
                inner_parts.append(child.render())
            elif child is None:
                continue
            else:
                inner_parts.append(str(child))
        return f"<{self.tag}{attr_str}>{''.join(inner_parts)}</{self.tag}>"


class H1(Element):
    tag = "h1"


class H2(Element):
    tag = "h2"


class H3(Element):
    tag = "h3"


class H4(Element):
    tag = "h4"


class H5(Element):
    tag = "h5"


class H6(Element):
    tag = "h6"


class P(Element):
    tag = "p"


class Span(Element):
    tag = "span"


class Strong(Element):
    tag = "strong"


class Div(Element):
    tag = "div"


class Section(Element):
    tag = "section"


class Header(Element):
    tag = "header"


class Footer(Element):
    tag = "footer"


class Nav(Element):
    tag = "nav"


class Main(Element):
    tag = "main"


class Img(Element):
    tag = "img"


class Link(Element):
    tag = "a"


class Form(Element):
    tag = "form"


class Input(Element):
    tag = "input"


class Textarea(Element):
    tag = "textarea"


class Select(Element):
    tag = "select"


class Option(Element):
    tag = "option"


class Button(Element):
    tag = "button"


class Ul(Element):
    tag = "ul"


class Ol(Element):
    tag = "ol"


class Li(Element):
    tag = "li"
