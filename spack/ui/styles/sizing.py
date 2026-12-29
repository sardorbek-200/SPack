from ..ss import SS


class WFull(SS):
    width = "100%"


class WScreen(SS):
    width = "100vw"


class WAuto(SS):
    width = "auto"


class W1_2(SS):
    width = "50%"


class W1_3(SS):
    width = "33.333333%"


class W2_3(SS):
    width = "66.666667%"


class W1_4(SS):
    width = "25%"


class W3_4(SS):
    width = "75%"


class HFull(SS):
    height = "100%"


class HScreen(SS):
    height = "100vh"


class HAuto(SS):
    height = "auto"


class MinHScreen(SS):
    min_height = "100vh"


_MAX_WIDTHS = {
    "SM": "24rem",
    "MD": "28rem",
    "LG": "32rem",
    "XL": "36rem",
    "2XL": "42rem",
    "3XL": "48rem",
    "4XL": "56rem",
    "5XL": "64rem",
    "6XL": "72rem",
    "7XL": "80rem",
}

for _label, _val in _MAX_WIDTHS.items():
    globals()[f"MaxW{_label}"] = type(
        f"MaxW{_label}",
        (SS,),
        {"max_width": _val},
    )
