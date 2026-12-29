from ..ss import SS


class HoverScale(SS):
    transition = "transform 0.2s ease"

    class hover:
        transform = "scale(1.03)"


class HoverScale105(SS):
    transition = "transform 0.2s ease"

    class hover:
        transform = "scale(1.05)"


class HoverLift(SS):
    transition = "transform 0.2s ease, box-shadow 0.2s ease"

    class hover:
        transform = "translateY(-4px)"
        box_shadow = "0 12px 24px rgba(0, 0, 0, 0.3)"


class HoverGlow(SS):
    transition = "box-shadow 0.2s ease"

    class hover:
        box_shadow = "0 0 24px rgba(6, 182, 212, 0.55)"


class TransitionAll(SS):
    transition = "all 0.25s ease"


class TransitionFast(SS):
    transition = "all 0.15s ease"


class Duration300(SS):
    transition_duration = "300ms"


for _o in (0, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 100):
    globals()[f"Opacity{_o}"] = type(f"Opacity{_o}", (SS,), {"opacity": f"{_o / 100:g}"})
