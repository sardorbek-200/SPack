from ..ss import SS


class BtnPrimary(SS):
    background = "#2563eb"
    color = "#ffffff"
    border = "none"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnSecondary(SS):
    background = "#334155"
    color = "#f8fafc"
    border = "none"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnGlass(SS):
    background = "rgba(255, 255, 255, 0.1)"
    color = "#ffffff"
    backdrop_filter = "blur(12px)"
    border = "1px solid rgba(255, 255, 255, 0.2)"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnCyber(SS):
    background = "linear-gradient(135deg, #06b6d4 0%, #7c3aed 100%)"
    color = "#ffffff"
    border = "none"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnSuccess(SS):
    background = "#10b981"
    color = "#ffffff"
    border = "none"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnDanger(SS):
    background = "#ef4444"
    color = "#ffffff"
    border = "none"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnOutline(SS):
    background = "transparent"
    color = "#e2e8f0"
    border = "1px solid #475569"
    border_radius = "0.5rem"
    cursor = "pointer"


class BtnGhost(SS):
    background = "transparent"
    color = "#e2e8f0"
    border = "none"
    cursor = "pointer"


class BtnSM(SS):
    padding = "0.375rem 0.75rem"
    font_size = "0.875rem"


class BtnMD(SS):
    padding = "0.5rem 1rem"
    font_size = "1rem"


class BtnLG(SS):
    padding = "0.75rem 1.5rem"
    font_size = "1.125rem"


class BtnPill(SS):
    border_radius = "9999px"
