from ..ss import SS


class InputModern(SS):
    padding = "0.625rem 0.875rem"
    border_radius = "0.5rem"
    border = "1px solid #cbd5e1"
    outline = "none"


class InputDark(SS):
    padding = "0.625rem 0.875rem"
    background = "#0f172a"
    color = "#f8fafc"
    border_radius = "0.5rem"
    border = "1px solid #334155"
    outline = "none"


class InputGlass(SS):
    padding = "0.625rem 0.875rem"
    background = "rgba(255, 255, 255, 0.08)"
    color = "#ffffff"
    backdrop_filter = "blur(12px)"
    border_radius = "0.5rem"
    border = "1px solid rgba(255, 255, 255, 0.18)"
    outline = "none"


class InputCyber(SS):
    padding = "0.625rem 0.875rem"
    background = "#030712"
    color = "#22d3ee"
    border_radius = "0.5rem"
    border = "1px solid rgba(6, 182, 212, 0.5)"
    outline = "none"


class SelectModern(SS):
    padding = "0.625rem 0.875rem"
    border_radius = "0.5rem"
    border = "1px solid #334155"
    outline = "none"


class TextareaModern(SS):
    padding = "0.625rem 0.875rem"
    border_radius = "0.5rem"
    border = "1px solid #334155"
    min_height = "6rem"
    outline = "none"


class BadgePill(SS):
    display = "inline-flex"
    align_items = "center"
    padding = "0.125rem 0.625rem"
    border_radius = "9999px"
    font_size = "0.75rem"
    font_weight = "600"


class BadgeCyber(SS):
    display = "inline-flex"
    align_items = "center"
    padding = "0.125rem 0.625rem"
    border_radius = "9999px"
    font_size = "0.75rem"
    background = "rgba(6, 182, 212, 0.15)"
    color = "#22d3ee"
    border = "1px solid rgba(6, 182, 212, 0.4)"


class AvatarCircle(SS):
    border_radius = "9999px"
    object_fit = "cover"


class Divider(SS):
    width = "100%"
    height = "1px"
    background = "rgba(148, 163, 184, 0.25)"
