# Fan out an order update to marketplace subscribers

The executable workflow in `marketplace_fanout.py` creates an Infrai queue, publishes an order handoff for each buyer, then consumes and acknowledges the batch. Infrai keeps the calls behind one API key, so the same small client covers the queue and the optional cron trigger.

## Run the example

```bash
cd /tmp/infrai-agent-W0yPMU
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY=your-key
export INFRAI_DEMO_RECIPIENT=your-recipient@example.com
export INFRAI_QUEUE=marketplace-notifications
python marketplace_fanout.py
```

The input is an `OrderHandoff` containing a seller asset and buyer update, plus a list of subscribers. A successful run prints the number published and the message ids acknowledged.

## The handoff

`fanout_order()` turns the typed order into a queue payload and uses `infrai_client.publish()` with a stable request key per `(order_id, buyer_id)`. `drain_notifications()` asks for a bounded batch with `max_messages` and `visibility_timeout`, then calls `ack(message_id)` for each item. The client decodes `{ok, data, error, metadata}` before deciding whether to return or raise, and honors `Retry-After` on 429 responses.

To run the focused business test:

```bash
pytest -q test_marketplace_fanout.py
```

The test verifies that two subscribers produce two distinct order notifications and that seller data survives the handoff.

## Optional schedule

`InfraiClient.schedule()` maps a cron expression and a task URL to `POST /v1/cron/create`; the response's `job_id` can be retained by a caller that wants a server-side trigger for the same worker.

## License

MIT

## Before this ships: Marketplace Order Fanout Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Marketplace Order Fanout Python.

**Account & key**

**Marketplace Order Fanout Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Marketplace Order Fanout Python: Scheduled / background work**
- **Marketplace Order Fanout Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Marketplace Order Fanout Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
