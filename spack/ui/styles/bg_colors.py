from ..ss import SS


_SHADES = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900)
_LIGHTNESS = (97, 94, 86, 76, 64, 52, 43, 35, 26, 17)

PALETTE: dict[str, tuple[int, int]] = {
    "Slate": (215, 20),
    "Gray": (220, 10),
    "Zinc": (240, 5),
    "Neutral": (0, 0),
    "Stone": (25, 6),
    "Red": (0, 84),
    "Orange": (24, 94),
    "Amber": (38, 92),
    "Yellow": (48, 96),
    "Lime": (84, 81),
    "Green": (142, 71),
    "Emerald": (160, 84),
    "Teal": (173, 80),
    "Cyan": (189, 94),
    "Sky": (199, 89),
    "Blue": (217, 91),
    "Indigo": (239, 84),
    "Violet": (258, 90),
    "Purple": (271, 81),
    "Pink": (330, 81),
}


class BgWhite(SS):
    background_color = "#ffffff"


class BgBlack(SS):
    background_color = "#000000"


class BgTransparent(SS):
    background_color = "transparent"


for _name, (_hue, _sat) in PALETTE.items():
    for _shade, _light in zip(_SHADES, _LIGHTNESS):
        globals()[f"Bg{_name}{_shade}"] = type(
            f"Bg{_name}{_shade}",
            (SS,),
            {"background_color": f"hsl({_hue}, {_sat}%, {_light}%)"},
        )
