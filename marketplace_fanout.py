from dataclasses import asdict, dataclass
import os
from typing import Iterable

from infrai_client import InfraiClient


@dataclass(frozen=True)
class SellerAsset:
    asset_id: str
    title: str


@dataclass(frozen=True)
class BuyerUpdate:
    buyer_id: str
    email: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    seller: SellerAsset
    buyer: BuyerUpdate


def fanout_order(handoff: OrderHandoff, subscribers: Iterable[BuyerUpdate], client: InfraiClient) -> int:
    """Publish one stable notification per subscriber and return the count."""
    sent = 0
    for subscriber in subscribers:
        payload = {"order": asdict(handoff), "subscriber": asdict(subscriber)}
        client.publish(payload, request_key=f"order:{handoff.order_id}:subscriber:{subscriber.buyer_id}")
        sent += 1
    return sent


def drain_notifications(client: InfraiClient, limit: int = 20) -> list[str]:
    data = client.consume(max_messages=limit, visibility_timeout=30)
    messages = data.get("messages") or data.get("items") or []
    acknowledged = []
    for message in messages:
        message_id = message["message_id"]
        client.ack(message_id)
        acknowledged.append(message_id)
    return acknowledged


if __name__ == "__main__":
    recipient = os.environ["INFRAI_DEMO_RECIPIENT"]
    api = InfraiClient(queue=os.environ.get("INFRAI_QUEUE", "marketplace-notifications"))
    api.create_queue()
    order = OrderHandoff("order-1042", SellerAsset("asset-7", "linen tote"), BuyerUpdate("buyer-1", recipient))
    subscribers = [order.buyer, BuyerUpdate("buyer-2", recipient)]
    print("published", fanout_order(order, subscribers, api))
    print("acknowledged", drain_notifications(api))
