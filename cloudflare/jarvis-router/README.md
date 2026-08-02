# jarvis-router

> Cloudflare Worker · OpenJarvis routing boundary · King Wen + Globe fan-out

Live: https://jarvis-router.kristain33rs.workers.dev

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | JSON health + route manifest |
| GET | `/health` | Same as `/` |
| POST | `/kingwen/consult` | Proxy to kingwen-oracle |
| POST | `/kingwen/blueprint` | Proxy to kingwen-oracle |
| WS | `/kingwen/ws` | WebSocket passthrough to kingwen-oracle |
| POST | `/jarvis/wake` | Wake sequence + KV write + globe fan-out |
| POST | `/jarvis/intent` | Intent decoder bridge |
| POST | `/jarvis/delegate` | Delegation webhook + queue |
| WS | `/globe/ws` | WebSocket passthrough to openjarvis-kingwen-globe |
| POST | `/training/export` | Enqueue trace to pog3-collapse-events |
| GET | `/training/status` | Queue depth + last wake |
| GET | `/secrets/endpoints` | Endpoint manifest [Bearer auth] |

## Bindings

| Binding | Type | Identifier |
|---|---|---|
| `KINGWEN_WORKER` | Service | `kingwen-oracle` |
| `GLOBE_WORKER` | Service | `openjarvis-kingwen-globe` |
| `POG3_SOVEREIGN` | KV Namespace | `06bb2cad53044973b59cdc9c97551402` |
| `POG3_COLLAPSE_QUEUE` | Queue | `pog3-collapse-events` |

## KV keys used

- `jarvis:last_wake` — last wake payload, 24h TTL

## Separation

- Jarvis ↔ ichingoracle: none
- King Wen ↔ ichingoracle: none
- King Wen → Jarvis intent: active

## Deploy

```bash
wrangler deploy
```

## Local dev

```bash
wrangler dev --port 8790
```
