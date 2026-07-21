# Restaurant Database

A small SQLite starter database for Kevin's restaurant tracking.

## What it supports already

- Restaurants you **like**, **want to try**, or haven't classified yet
- Multiple locations per restaurant
- Late-night filtering fields (`latest_known_close_time`, `late_night_cutoff`, detailed `location_hours`)
- Saved dish ideas / favorite orders
- Future Yelp and Google Maps links per location
- Future visit logging (`visits`, `visit_items`)
- Raw source-list preservation so messy notes are not lost

## Files

- `restaurants.db` — generated SQLite database
- `schema.sql` — schema definition
- `seed_restaurants.json` — editable seed data
- `build_restaurant_db.py` — rebuilds the database from schema + seed
- `migrate_live_db.py` — live DB migration / enrichment script
- `app.py` — lightweight local web server + JSON API
- `mcp_server.py` — lightweight stdio MCP server for AI clients
- `web/` — frontend assets
- `BUILDER_MEMORY.md` — builder-facing working memory, design philosophy, and project direction
- `MCP_INTEGRATION.md` — MCP usage, bring-your-own-AI workflow, and product framing
- `NEXTGEN_SCHEMA_PROPOSAL.md` — proposed future split between canonical place facts, personal memory, and shared dish confidence
- `MIGRATION_PLAN.md` — stepwise path from the current flat schema to the next-gen architecture
- `PRODUCT_POSITIONING.md` — product story, user value, and marketing framing

## Rebuild

```bash
cd /home/kevin/.openclaw/workspace/projects/restaurant-database
python3 build_restaurant_db.py
```

## Run the local app

```bash
cd /home/kevin/.openclaw/workspace/projects/restaurant-database
python3 app.py
```

By default it now binds to `0.0.0.0:8787` so other devices on your local network can reach it.

Then open:

- local machine: <http://127.0.0.1:8787>
- LAN devices: `http://YOUR-LAN-IP:8787`

## Current API endpoints

- `GET /api/restaurants`
- `GET /api/restaurants/:id`
- `POST /api/restaurants`
- `PATCH /api/restaurants/:id`
- `POST /api/restaurants/:id/visits`
- `GET /api/meta`
- `GET /openapi.json`
- `GET /ai/instructions.json`
- `GET /.well-known/ai-plugin.json`

### Useful query params

- `search=...`
- `status=liked|want_to_try|unknown|archived`
- `late_after=23:00`
- `wants_hours=1`
- `drive_through=1`
- `occasion=dinner|late_night|quick_bite|groups`

## AI-friendly integration direction

This backend is now being shaped for **multiple AI clients**, not just Alfred.

Current compatibility layers:

- **OpenAPI** at `/openapi.json` for general tooling, SDK generation, and agent integration
- **AI instructions** at `/ai/instructions.json` for machine-readable usage guidance
- **Legacy plugin manifest** at `/.well-known/ai-plugin.json` for compatibility with older plugin-style consumers

Recommended forward path:

1. Keep the HTTP JSON API as the stable foundation
2. Keep the OpenAPI spec current as the canonical contract
3. Use the included **MCP server wrapper** so AI tools can consume this as a first-class tool source
4. Build the iOS app against the same API contract

## MCP server

There is now a minimal stdio MCP server at:

- `mcp_server.py`

It exposes tool-style access for AI clients with MCP support.

Current tools:
- `list_restaurants`
- `get_restaurant`
- `add_restaurant`
- `update_restaurant`
- `log_visit`
- `get_builder_context`

See `MCP_INTEGRATION.md` for product framing and connection workflow examples.

## Useful starter queries

### All restaurants

```sql
SELECT id, canonical_name, status, category
FROM restaurants
ORDER BY canonical_name;
```

### Places with saved favorite dishes

```sql
SELECT r.canonical_name, sd.item_name, sd.recommendation_strength
FROM saved_dishes sd
JOIN restaurants r ON r.id = sd.restaurant_id
ORDER BY r.canonical_name, sd.item_name;
```

### Places that stay open at or after 11:00 PM

```sql
SELECT r.canonical_name, l.label, l.city, l.latest_known_close_time
FROM restaurants r
JOIN locations l ON l.restaurant_id = r.id
WHERE l.latest_known_close_time >= '23:00'
ORDER BY l.latest_known_close_time DESC, r.canonical_name;
```

### Restaurants still needing hour research

```sql
SELECT canonical_name, notes
FROM restaurants
WHERE wants_followup_hours = 1
ORDER BY canonical_name;
```

### Raw entries that still need cleanup

```sql
SELECT sequence_number, group_name, raw_text, notes
FROM raw_mentions
WHERE restaurant_id IS NULL OR confidence = 'low'
ORDER BY sequence_number;
```

## Notes on the first pass

- I preserved ambiguous entries like `MDK`, `Ted's`, `Cowgirls`, and `Orange Roll` instead of guessing too hard.
- I resolved `Temecula. Breaking bad guy` to **Swing Inn Cafe & BBQ** in Temecula, likely the place associated with **Dean Norris** from *Breaking Bad*.
- The schema now includes assistant-friendly decision fields such as drive-through, takeout/dine-in, and good-for tags, plus recommendation / avoid notes and visit logging.
- Sizzler now has a Bellflower location note plus a logged visit noting that the **Classic Trio steak was surprisingly great** and worth trying again.
- I still kept junk or unclear lines like `skjdhf` in `raw_mentions` so we can clean them up later.
- Only one closing time was explicit in the source list so far: `Portillo's` at `10:30pm`.
- The schema is ready for Yelp / Google Maps URLs, but those links still need to be added.
