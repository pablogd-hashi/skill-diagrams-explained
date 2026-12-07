import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scenarios


class Scenarios(unittest.TestCase):
    def test_normal_stores_publishes_and_acks_once(self):
        store, queue, broker, results = scenarios.normal()
        self.assertEqual(results, ["routed"])
        self.assertEqual(list(store.rows), ["evt_8f3a"])
        self.assertEqual(len(queue.messages), 1)
        self.assertEqual(broker.unacked(), [])

    def test_duplicate_is_acked_but_not_stored_or_published_again(self):
        store, queue, broker, results = scenarios.duplicate()
        self.assertEqual(results, ["routed", "duplicate"])
        self.assertEqual(len(store.rows), 1)
        self.assertEqual(len(queue.messages), 1)
        self.assertEqual(broker.unacked(), [])

    def test_database_down_means_nothing_published_and_no_ack(self):
        store, queue, broker, router = scenarios.build()
        store.down = True
        self.assertEqual(broker.deliver(router, scenarios.EVENT), "failed: database unavailable")
        self.assertEqual(store.rows, {})
        self.assertEqual(queue.messages, [])
        self.assertEqual(len(broker.unacked()), 1)

    def test_database_back_then_redelivery_routes_the_event(self):
        store, queue, broker, results = scenarios.database_down()
        self.assertEqual(results, ["failed: database unavailable", "routed"])
        self.assertEqual(len(queue.messages), 1)
        self.assertEqual(len(broker.unacked()), 1)  # the failed first delivery stays unacknowledged
        self.assertTrue(broker.deliveries[-1].acked)

    def test_queue_down_leaves_a_stored_event_that_is_never_published(self):
        """Not a feature. The redelivery finds the row, calls it a duplicate and acknowledges it."""
        store, queue, broker, results = scenarios.queue_down()
        self.assertEqual(results, ["failed: queue unavailable", "duplicate"])
        self.assertEqual(len(store.rows), 1)
        self.assertEqual(queue.messages, [])
        self.assertTrue(broker.deliveries[-1].acked)


if __name__ == "__main__":
    unittest.main()
