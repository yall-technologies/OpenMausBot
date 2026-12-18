"""Read one column from a sqlite row."""


def cell(row, key: str, index: int):
    if row is None:
        return None
    if hasattr(row, "keys"):
        return row[key]
    return row[index]
