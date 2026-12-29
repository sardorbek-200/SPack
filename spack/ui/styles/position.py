from ..ss import SS


class Relative(SS):
    position = "relative"


class Absolute(SS):
    position = "absolute"


class Fixed(SS):
    position = "fixed"


class Sticky(SS):
    position = "sticky"


class Inset0(SS):
    inset = "0px"


class Top0(SS):
    top = "0px"


class Bottom0(SS):
    bottom = "0px"


class Left0(SS):
    left = "0px"


class Right0(SS):
    right = "0px"


class OverflowHidden(SS):
    overflow = "hidden"


class OverflowAuto(SS):
    overflow = "auto"


class OverflowScroll(SS):
    overflow = "scroll"


for _z in (0, 10, 20, 30, 40, 50):
    globals()[f"Z{_z}"] = type(f"Z{_z}", (SS,), {"z_index": str(_z)})
