"""Read the team file fields the headless CLI accepts."""


def parse_team(text: str) -> dict:
    lines = text.splitlines()
    data, index = _map(lines, 0, 0)
    if any(line.strip() for line in lines[index:]):
        raise ValueError(f"unparsed line {index + 1}")
    return data


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _next(lines: list[str], index: int) -> int:
    while index < len(lines) and not lines[index].strip():
        index += 1
    return index


def _map(lines: list[str], index: int, indent: int):
    data = {}
    while True:
        index = _next(lines, index)
        if index >= len(lines) or _indent(lines[index]) < indent:
            return data, index
        if _indent(lines[index]) != indent or lines[index].strip().startswith("- "):
            raise ValueError(f"bad indent at line {index + 1}")
        key, value, index = _pair(lines, index)
        data[key] = value


def _pair(lines: list[str], index: int):
    parent = _indent(lines[index])
    key, sep, raw = lines[index].strip().partition(":")
    key, raw = key.strip(), raw.strip()
    if sep != ":" or not key:
        raise ValueError(f"bad line {index + 1}")
    if raw == "|":
        return key, *_block(lines, index + 1, parent)
    if raw:
        return key, _coerce(raw), index + 1
    index = _next(lines, index + 1)
    if index >= len(lines) or _indent(lines[index]) <= parent:
        return key, None, index
    if lines[index].strip() == "[]":
        return key, [], index + 1
    child = _indent(lines[index])
    if lines[index].strip().startswith("- "):
        return key, *_list(lines, index, child)
    return key, *_map(lines, index, child)


def _block(lines: list[str], index: int, parent: int):
    rows = []
    while index < len(lines):
        if lines[index].strip() and _indent(lines[index]) <= parent:
            break
        rows.append(lines[index].strip())
        index += 1
    return "\n".join(rows).strip(), index


def _list(lines: list[str], index: int, indent: int):
    items = []
    while True:
        index = _next(lines, index)
        if index >= len(lines) or _indent(lines[index]) != indent or not lines[index].strip().startswith("- "):
            return items, index
        item = lines[index].strip()[2:]
        if ":" in item and not item.startswith(("'", '"')):
            mapping, index = _item_map(lines, index, indent)
            items.append(mapping)
        else:
            items.append(_coerce(item))
            index += 1


def _item_map(lines: list[str], index: int, indent: int):
    child = indent + 2
    block = [(" " * child) + lines[index].strip()[2:]]
    index += 1
    while True:
        peek = _next(lines, index)
        if peek >= len(lines) or _indent(lines[peek]) <= indent:
            break
        block.append(lines[index])
        index += 1
    data, _ = _map(block, 0, child)
    return data, index


def _coerce(value: str):
    if value == "[]":
        return []
    if value in {"true", "false"}:
        return value == "true"
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value
