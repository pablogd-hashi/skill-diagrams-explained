"""In-memory stand-ins for the database, the outgoing queue and the incoming broker.

They are deliberately small. Each can be switched off to see what the router does without it.
"""


class Unavailable(Exception):
    pass


class Store:
    def __init__(self):
        self.rows = {}
        self.down = False

    def seen(self, event_id):
        if self.down:
            raise Unavailable("database")
        return event_id in self.rows

    def save(self, event):
        if self.down:
            raise Unavailable("database")
        self.rows[event["id"]] = dict(event)


class Queue:
    def __init__(self):
        self.messages = []
        self.down = False

    def publish(self, topic, event):
        if self.down:
            raise Unavailable("queue")
        self.messages.append({"topic": topic, "id": event["id"]})


class Delivery:
    def __init__(self, event, attempt):
        self.event = event
        self.attempt = attempt
        self.acked = False


class Broker:
    """Delivers at least once: a delivery that is not acknowledged is delivered again."""

    def __init__(self):
        self.deliveries = []

    def deliver(self, router, event):
        attempt = 1 + sum(1 for d in self.deliveries if d.event is event)
        delivery = Delivery(event, attempt)
        self.deliveries.append(delivery)
        try:
            return router.handle(delivery)
        except Unavailable as failure:
            return "failed: %s unavailable" % failure

    def ack(self, delivery):
        delivery.acked = True

    def unacked(self):
        return [d for d in self.deliveries if not d.acked]
