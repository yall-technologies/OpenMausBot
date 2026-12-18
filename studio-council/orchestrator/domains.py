"""One job: check a name, offer near names, and buy only on an approved card."""

from orchestrator.db import domain_io


def check_name(registrar, name: str, slug: str) -> dict:
    taken, price = registrar.check(name)
    if not taken:
        return {"name": name, "price": price, "near": [], "subdomain": None}
    near = list(registrar.near(name))
    if len(near) != 3:
        raise RuntimeError("a taken name returns three near names")
    return {"name": name, "price": price, "near": near, "subdomain": f"{slug}.horsegpt.com"}


def buy(conn, registrar, *, name: str, expected_price: int, years: int, auto_renew: bool,
        registrant: str, customer: str, deploy_card_id: str, approved: set[str]) -> str:
    if deploy_card_id not in approved:
        raise RuntimeError("no buy call without an approved deploy card id")
    if registrant != customer:
        raise RuntimeError("the registrant is the customer")
    live = registrar.price(name)
    if live != expected_price:
        raise RuntimeError("the price moved")
    order_id = registrar.order(name, expected_price, years, auto_renew, registrant)
    renewal = registrar.renewal(order_id)
    domain_io.watch(conn, order_id, renewal)
    confirmed = registrar.confirmed(order_id)
    domain_io.confirm(conn, order_id, confirmed)
    return order_id
