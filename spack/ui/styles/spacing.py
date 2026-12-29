from ..ss import SS


_STEPS = [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32]


def _rem(n: int) -> str:
    return "0px" if n == 0 else f"{n * 0.25:g}rem"


for _n in _STEPS:
    _val = _rem(_n)
    globals()[f"P{_n}"] = type(f"P{_n}", (SS,), {"padding": _val})
    globals()[f"Px{_n}"] = type(f"Px{_n}", (SS,), {"padding_left": _val, "padding_right": _val})
    globals()[f"Py{_n}"] = type(f"Py{_n}", (SS,), {"padding_top": _val, "padding_bottom": _val})
    globals()[f"M{_n}"] = type(f"M{_n}", (SS,), {"margin": _val})
    globals()[f"Mx{_n}"] = type(f"Mx{_n}", (SS,), {"margin_left": _val, "margin_right": _val})
    globals()[f"My{_n}"] = type(f"My{_n}", (SS,), {"margin_top": _val, "margin_bottom": _val})
    if _n <= 24:
        globals()[f"Gap{_n}"] = type(f"Gap{_n}", (SS,), {"gap": _val})


class MxAuto(SS):
    margin_left = "auto"
    margin_right = "auto"
