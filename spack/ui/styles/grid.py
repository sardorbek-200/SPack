from ..ss import SS


class Grid(SS):
    display = "grid"


class InlineGrid(SS):
    display = "inline-grid"


class PlaceCenter(SS):
    display = "grid"
    place_items = "center"


for _i in range(1, 13):
    globals()[f"GridCols{_i}"] = type(
        f"GridCols{_i}",
        (SS,),
        {"grid_template_columns": f"repeat({_i}, minmax(0, 1fr))"},
    )
    globals()[f"ColSpan{_i}"] = type(
        f"ColSpan{_i}",
        (SS,),
        {"grid_column": f"span {_i} / span {_i}"},
    )
