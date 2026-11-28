import unittest

from demo import OrderAPI, place_order_tool


class IdempotencyTest(unittest.TestCase):
    def test_no_key_creates_duplicate(self):
        api = OrderAPI(use_idempotency=False)
        place_order_tool(api, "beans", 2, key_strategy=None)
        self.assertEqual(len(api.orders), 2)

    def test_new_key_per_retry_still_duplicates(self):
        api = OrderAPI(use_idempotency=True)
        place_order_tool(api, "beans", 2, key_strategy="per_attempt")
        self.assertEqual(len(api.orders), 2)

    def test_one_key_per_intent_creates_one_order(self):
        api = OrderAPI(use_idempotency=True)
        result = place_order_tool(api, "beans", 2, key_strategy="once")
        self.assertEqual(len(api.orders), 1)
        self.assertTrue(result["replayed"])

    def test_same_key_different_request_is_rejected(self):
        api = OrderAPI(use_idempotency=True)
        api.calls = 1  # skip the simulated timeout
        api.create_order("beans", 2, idempotency_key="k1")
        with self.assertRaises(ValueError):
            api.create_order("beans", 5, idempotency_key="k1")


if __name__ == "__main__":
    unittest.main()
