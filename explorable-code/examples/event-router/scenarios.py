"""The four situations the explanation shows. The tests assert their outcomes; record.py traces them."""
from event_router.parts import Broker, Queue, Store
from event_router.router import Router

EVENT = {"id": "evt_8f3a", "type": "payment.accepted", "amount": 4200, "currency": "EUR"}


def build():
    store, queue, broker = Store(), Queue(), Broker()
    return store, queue, broker, Router(store, queue, broker)


def normal(watch=lambda *a: None):
    store, queue, broker, router = build()
    watch(store, queue, broker)
    return store, queue, broker, [broker.deliver(router, EVENT)]


def duplicate(watch=lambda *a: None):
    """The sender delivers the same event a second time, as a new delivery."""
    store, queue, broker, router = build()
    watch(store, queue, broker)
    first = broker.deliver(router, EVENT)
    again = dict(EVENT)  # same id, separate delivery
    return store, queue, broker, [first, broker.deliver(router, again)]


def database_down(watch=lambda *a: None):
    """The database is down for the first delivery and back for the redelivery."""
    store, queue, broker, router = build()
    watch(store, queue, broker)
    store.down = True
    first = broker.deliver(router, EVENT)
    store.down = False
    return store, queue, broker, [first, broker.deliver(router, EVENT)]


def queue_down(watch=lambda *a: None):
    """The queue is down for the first delivery and back for the redelivery."""
    store, queue, broker, router = build()
    watch(store, queue, broker)
    queue.down = True
    first = broker.deliver(router, EVENT)
    queue.down = False
    return store, queue, broker, [first, broker.deliver(router, EVENT)]


ALL = {"normal": normal, "duplicate": duplicate, "database_down": database_down, "queue_down": queue_down}
