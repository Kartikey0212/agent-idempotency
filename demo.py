"""
Why AI agents create duplicate orders, and how an idempotency key fixes it.

Run:  python3 demo.py
No dependencies. Python 3.9+.
"""
import hashlib
import json
import uuid


class LostResponse(Exception):
    """The server did the work, but the reply never reached the caller (a timeout)."""


class OrderAPI:
    """A tiny fake order service. The first call 'times out' AFTER saving the order."""

    def __init__(self, use_idempotency):
        self.orders = []
        self.use_idempotency = use_idempotency
        self.saved = {}  # idempotency key -> (request fingerprint, response)
        self.calls = 0

    def create_order(self, item, qty, idempotency_key=None):
        self.calls += 1
        body = {"item": item, "qty": qty}

        if self.use_idempotency and idempotency_key:
            fingerprint = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            if idempotency_key in self.saved:
                old_fingerprint, old_response = self.saved[idempotency_key]
                if old_fingerprint != fingerprint:
                    raise ValueError("same key, different request: rejecting")
                return {**old_response, "replayed": True}

        order = {"order_id": f"ord_{len(self.orders) + 1}", **body}
        self.orders.append(order)
        if self.use_idempotency and idempotency_key:
            # In a real service, save this in the SAME transaction as the order.
            self.saved[idempotency_key] = (fingerprint, order)

        if self.calls == 1:
            raise LostResponse("timed out")  # order is saved, caller never hears back
        return order


def place_order_tool(api, item, qty, key_strategy):
    """What an agent's tool usually looks like: call the API, retry on timeout."""
    key = str(uuid.uuid4()) if key_strategy == "once" else None  # one key per intent

    for attempt in range(1, 4):
        if key_strategy == "per_attempt":
            key = str(uuid.uuid4())  # common bug: new key every retry
        try:
            return api.create_order(item, qty, idempotency_key=key)
        except LostResponse:
            print(f"    attempt {attempt}: timed out, retrying")
    raise RuntimeError("gave up")


def run(title, use_idempotency, key_strategy):
    print(f"\n{title}")
    api = OrderAPI(use_idempotency)
    result = place_order_tool(api, "coffee beans", 2, key_strategy)
    print(f"    agent saw:      {result}")
    print(f"    orders created: {len(api.orders)}  {'OK' if len(api.orders) == 1 else '<-- duplicate!'}")
    return len(api.orders)


if __name__ == "__main__":
    print("The agent asks for 2 bags of coffee beans. The first call times out after the order is saved.")
    run("1) No idempotency key", use_idempotency=False, key_strategy=None)
    run("2) New key on every retry (looks right, is not)", use_idempotency=True, key_strategy="per_attempt")
    run("3) One key per intent, reused on retry", use_idempotency=True, key_strategy="once")
