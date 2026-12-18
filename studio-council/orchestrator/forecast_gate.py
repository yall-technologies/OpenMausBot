"""The daily forecast line stays unmeasured until the bake-off records a rate."""

UNMEASURED = "forecast: not yet measured"


def line(measured: bool) -> str:
    if measured:
        return "forecast: measured"
    return UNMEASURED
