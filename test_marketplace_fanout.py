from marketplace_fanout import BuyerUpdate, OrderHandoff, SellerAsset, fanout_order
from infrai_client import InfraiClient


class FakeClient:
    def __init__(self):
        self.calls = []

    def publish(self, payload, request_key):
        self.calls.append((payload, request_key))
        return {}


def test_fanout_publishes_one_order_update_per_subscriber():
    order = OrderHandoff("order-1", SellerAsset("asset-1", "mug"), BuyerUpdate("buyer-1", "a@example.com"))
    subscribers = [order.buyer, BuyerUpdate("buyer-2", "b@example.com")]
    client = FakeClient()

    assert fanout_order(order, subscribers, client) == 2
    assert [key for _, key in client.calls] == ["order:order-1:subscriber:buyer-1", "order:order-1:subscriber:buyer-2"]
    assert client.calls[0][0]["order"]["seller"]["asset_id"] == "asset-1"


def test_queue_requests_include_required_routing_fields(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    client = InfraiClient(queue="test-orders")
    calls = []
    client._request = lambda *args: calls.append(args) or {}

    client.create_queue()
    client.publish({"order_id": "order-1"}, "publish-1")
    client.consume()
    client.ack("message-1")

    assert calls[0][2] == {"name": "test-orders"}
    assert calls[1][2] == {"queue": "test-orders", "payload": {"order_id": "order-1"}}
    assert calls[2][2] == {"queue": "test-orders", "max_messages": 10, "visibility_timeout": 30}
    assert calls[3][2] == {"queue": "test-orders", "message_id": "message-1"}
