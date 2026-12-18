"""One job: accept a private studio blob path addressed by its hash."""


def accept(path: str, digest: str) -> str:
    private = "studio/" + digest
    if path != private:
        raise ValueError("the blob path is the private studio hash")
    return path
