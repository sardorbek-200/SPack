from ..ss import SS


class ShadowNone(SS):
    box_shadow = "none"


class ShadowSM(SS):
    box_shadow = "0 1px 2px 0 rgba(0, 0, 0, 0.25)"


class ShadowMD(SS):
    box_shadow = "0 4px 6px -1px rgba(0, 0, 0, 0.35)"


class ShadowLG(SS):
    box_shadow = "0 10px 15px -3px rgba(0, 0, 0, 0.4)"


class ShadowXL(SS):
    box_shadow = "0 20px 25px -5px rgba(0, 0, 0, 0.45)"


class Shadow2XL(SS):
    box_shadow = "0 25px 50px -12px rgba(0, 0, 0, 0.55)"


class NeonGlowCyan(SS):
    box_shadow = "0 0 20px rgba(6, 182, 212, 0.55)"


class NeonGlowPurple(SS):
    box_shadow = "0 0 20px rgba(168, 85, 247, 0.55)"


class NeonGlowEmerald(SS):
    box_shadow = "0 0 20px rgba(16, 185, 129, 0.55)"


class NeonGlowAmber(SS):
    box_shadow = "0 0 20px rgba(245, 158, 11, 0.55)"
