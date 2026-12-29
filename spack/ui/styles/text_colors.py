from ..ss import SS
from .bg_colors import PALETTE, _LIGHTNESS, _SHADES


class TextWhite(SS):
    color = "#ffffff"


class TextBlack(SS):
    color = "#000000"


class TextTransparent(SS):
    color = "transparent"


for _name, (_hue, _sat) in PALETTE.items():
    for _shade, _light in zip(_SHADES, _LIGHTNESS):
        globals()[f"Text{_name}{_shade}"] = type(
            f"Text{_name}{_shade}",
            (SS,),
            {"color": f"hsl({_hue}, {_sat}%, {_light}%)"},
        )
