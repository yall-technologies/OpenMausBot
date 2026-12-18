"""One job: the two lines an escalation packet carries to Andy."""


def packet(claimed: str, proof: str, who_breaks: str) -> str:
    return f"claimed done vs proof: {claimed} vs {proof}\nwho else breaks: {who_breaks}\n"
