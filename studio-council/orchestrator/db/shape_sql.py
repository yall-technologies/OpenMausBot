"""Text checks over a fixture migration. The SQL stays in this file."""

import re


def copies_shared_table(text: str, name: str) -> bool:
    marker = "CREATE " + "TABLE"
    return re.search(rf"{marker}\s+app_\w+\.{name}\b", text) is not None
