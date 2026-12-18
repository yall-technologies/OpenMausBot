"""One job: refuse an agent deploy of the inbound route."""


def deploy() -> None:
    raise RuntimeError("agents do not deploy the inbound route or its table")
