from ..ss import SS


_SIZES = {
    "XS": ("0.75rem", "1rem"),
    "SM": ("0.875rem", "1.25rem"),
    "Base": ("1rem", "1.5rem"),
    "LG": ("1.125rem", "1.75rem"),
    "XL": ("1.25rem", "1.75rem"),
    "2XL": ("1.5rem", "2rem"),
    "3XL": ("1.875rem", "2.25rem"),
    "4XL": ("2.25rem", "2.5rem"),
    "5XL": ("3rem", "1"),
    "6XL": ("3.75rem", "1"),
    "7XL": ("4.5rem", "1"),
}

for _label, (_fs, _lh) in _SIZES.items():
    globals()[f"Text{_label}"] = type(
        f"Text{_label}",
        (SS,),
        {"font_size": _fs, "line_height": _lh},
    )

_WEIGHTS = {
    "Thin": "100",
    "ExtraLight": "200",
    "Light": "300",
    "Normal": "400",
    "Medium": "500",
    "SemiBold": "600",
    "Bold": "700",
    "ExtraBold": "800",
    "Black": "900",
}

for _label, _w in _WEIGHTS.items():
    globals()[f"Font{_label}"] = type(
        f"Font{_label}",
        (SS,),
        {"font_weight": _w},
    )


class TextCenter(SS):
    text_align = "center"


class TextLeft(SS):
    text_align = "left"


class TextRight(SS):
    text_align = "right"


class Uppercase(SS):
    text_transform = "uppercase"


class Lowercase(SS):
    text_transform = "lowercase"


class Capitalize(SS):
    text_transform = "capitalize"


class LeadingRelaxed(SS):
    line_height = "1.625"


class LeadingTight(SS):
    line_height = "1.25"
