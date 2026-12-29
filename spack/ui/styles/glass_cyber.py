from ..ss import SS


class GlassCard(SS):
    background = "rgba(255, 255, 255, 0.08)"
    backdrop_filter = "blur(16px)"
    border = "1px solid rgba(255, 255, 255, 0.14)"
    border_radius = "1rem"


class GlassDark(SS):
    background = "rgba(15, 23, 42, 0.65)"
    backdrop_filter = "blur(16px)"
    border = "1px solid rgba(148, 163, 184, 0.18)"


class GlassLight(SS):
    background = "rgba(255, 255, 255, 0.65)"
    backdrop_filter = "blur(16px)"
    border = "1px solid rgba(255, 255, 255, 0.5)"


class GlassNav(SS):
    background = "rgba(15, 23, 42, 0.72)"
    backdrop_filter = "blur(12px)"
    border_bottom = "1px solid rgba(255, 255, 255, 0.08)"


class CyberBox(SS):
    background = "rgba(10, 15, 30, 0.9)"
    border = "1px solid rgba(6, 182, 212, 0.45)"
    border_radius = "0.5rem"


class CyberCard(SS):
    background = "rgba(15, 23, 42, 0.9)"
    border = "1px solid rgba(168, 85, 247, 0.45)"
    border_radius = "0.75rem"
    box_shadow = "0 0 24px rgba(124, 58, 237, 0.2)"


class CyberGridBg(SS):
    background_color = "#030712"
    background_image = (
        "linear-gradient(rgba(6, 182, 212, 0.08) 1px, transparent 1px), "
        "linear-gradient(90deg, rgba(6, 182, 212, 0.08) 1px, transparent 1px)"
    )
    background_size = "32px 32px"


class MinimalCard(SS):
    background = "#111827"
    border = "1px solid #1f2937"
    border_radius = "0.75rem"


class EduCard(SS):
    background = "#ffffff"
    border = "1px solid #e2e8f0"
    border_radius = "1rem"
    box_shadow = "0 4px 12px rgba(15, 23, 42, 0.06)"


class BlurSM(SS):
    backdrop_filter = "blur(4px)"


class BlurMD(SS):
    backdrop_filter = "blur(8px)"


class BlurLG(SS):
    backdrop_filter = "blur(16px)"


class BlurXL(SS):
    backdrop_filter = "blur(24px)"
