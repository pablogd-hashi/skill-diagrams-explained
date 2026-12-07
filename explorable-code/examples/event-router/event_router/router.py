"""event-router: take a payment event from the broker, store it, publish it, acknowledge it."""

TOPIC = "payments.accepted"


class Router:
    def __init__(self, store, queue, broker):
        self.store = store
        self.queue = queue
        self.broker = broker

    def handle(self, delivery):
        event = delivery.event
        if self.store.seen(event["id"]):
            self.broker.ack(delivery)
            return "duplicate"
        self.store.save(event)
        self.queue.publish(TOPIC, event)
        self.broker.ack(delivery)
        return "routed"
