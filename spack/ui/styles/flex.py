from ..ss import SS


class Flex(SS):
    display = "flex"


class InlineFlex(SS):
    display = "inline-flex"


class FlexRow(SS):
    display = "flex"
    flex_direction = "row"


class FlexCol(SS):
    display = "flex"
    flex_direction = "column"


class FlexWrap(SS):
    flex_wrap = "wrap"


class FlexNoWrap(SS):
    flex_wrap = "nowrap"


class FlexCenter(SS):
    display = "flex"
    align_items = "center"
    justify_content = "center"


class FlexBetween(SS):
    display = "flex"
    align_items = "center"
    justify_content = "space-between"


class ItemsStart(SS):
    align_items = "flex-start"


class ItemsCenter(SS):
    align_items = "center"


class ItemsEnd(SS):
    align_items = "flex-end"


class JustifyStart(SS):
    justify_content = "flex-start"


class JustifyCenter(SS):
    justify_content = "center"


class JustifyEnd(SS):
    justify_content = "flex-end"


class JustifyBetween(SS):
    justify_content = "space-between"


class JustifyAround(SS):
    justify_content = "space-around"


class Flex1(SS):
    flex = "1 1 0%"


class FlexGrow(SS):
    flex_grow = "1"


class FlexShrink0(SS):
    flex_shrink = "0"
