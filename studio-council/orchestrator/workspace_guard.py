"""A surprise copy of HorseGPT is an escalation. Caches are not."""

QUIET = {"node_modules", ".next"}


class Escalation(Exception):
    def __init__(self, folder: str):
        self.folder = folder
        super().__init__(folder)


def inspect(folder_name: str, exists: bool) -> Escalation | None:
    if not exists or folder_name in QUIET:
        return None
    if folder_name == "horsegpt-copy":
        raise Escalation(folder_name)
    return None
