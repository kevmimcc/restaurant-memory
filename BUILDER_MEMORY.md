# BUILDER_MEMORY.md

Purpose: working memory for future builders of this restaurant system.

This file is for the **builder/maintainer**, not the end user.
It should help a new AI or human contributor get up to speed quickly on:
- what Kevin wants
- the current architecture
- key design philosophies
- what has already been implemented
- what still needs to happen

Update this file as the project evolves.

---

## Project Identity

This project is a **restaurant knowledge backend** that started as a simple personal restaurant database, but it is intentionally being shaped into something broader:
- useful directly by Kevin
- useful through Alfred/chat-based interaction
- useful by other AIs
- usable later by a native iOS app
- usable even without AI via a simple web UI

It should be thought of as a **shared restaurant memory + recommendation engine**, not just a CRUD list.

---

## Kevin's Design Philosophy

These points are important and should guide future implementation decisions.

### 1) AI-first, not webapp-first

Kevin explicitly said that most of the time he will probably use **Alfred as the UI**.
Examples:
- "Where should I eat dinner tonight?"
- "What good restaurants are still open?"
- "What has a drive-through?"
- "I'm going somewhere with friends; remind me what to order or avoid."

Implication:
- The data model should optimize for **good assistant judgment and retrieval**, not just forms and tables.
- The web app is useful, but it is **secondary**.
- The backend should support conversational use cases naturally.

### 2) The web app still matters

Even though AI/chat is primary, Kevin agreed that a web app still makes sense for:
- browsing
- cleanup
- manual editing
- later richer admin workflows

Implication:
- Keep the web app simple and helpful.
- Do not let the web app architecture distort the underlying model away from AI usefulness.

### 3) Multi-AI / future-client friendly

Kevin explicitly said this may be used by **other AIs besides Alfred**.
He wants the backend to be:
- AI-friendly
- future-thinking
- standards-aware
- not locked to one assistant

Implication:
- Alfred should not be treated as the only consumer.
- The backend should expose machine-readable contracts and discovery.
- OpenAPI is the baseline standard.
- MCP is a strong future direction.
- The system should be clean enough for other agents to use as a tool or data source.

### 4) iOS app later, but not today

Kevin expects a future iOS app, possibly one that can be used:
- with no AI at all
- with Alfred
- with another AI chosen by the user

Implication:
- The HTTP API contract should be stable and reusable.
- The iOS app should ideally consume the same backend contract the AI uses.

### 5) Preserve ambiguity instead of fake certainty

Kevin gave a rough, messy initial list.
The first pass preserved ambiguity where needed rather than guessing hard.
This was the right call and should continue.

Implication:
- Store uncertainty explicitly.
- Keep raw mentions where useful.
- Don't "clean up" user intent so aggressively that meaning is lost.

### 6) Conversational updates are a core feature

Kevin expects to casually tell Alfred things like:
- add a note to a place
- log a visit
- remember what was good
- remember what to avoid next time

Implication:
- Conversational update flows are not a side feature; they are central.
- The backend should make it easy to patch records and log visits quickly.

### 7) Separate universal place facts from personal memory

Kevin explicitly does **not** want to build another Yelp.
However, some externally sourced place data is still operationally necessary, especially for questions like:
- what's still open?
- which favorites are open late?
- which place has drive-through?

Implication:
- Separate **shared/canonical place facts** from **personal user memory**.
- Treat hours, address, phone, map links, and similar place facts as a **cached local reference layer**, not as the product's core identity.
- The product moat is the personal memory and assistant-friendly decision layer, not generic place facts.

### 8) Do not depend on live external lookups for every answer

Kevin explicitly raised the concern that store-hour data overlaps with Yelp/Google Maps, but querying those services every time would be undesirable.

Implication:
- The system should answer most questions from local cached data.
- External facts should have freshness metadata like:
  - source
  - source identifier
  - last verified time
  - confidence
  - refresh window / staleness policy
- Refresh external facts selectively, not on every read.
- A future good UX pattern is:
  - answer from cache first
  - note uncertainty when appropriate
  - offer or trigger refresh only when stale or explicitly requested

### 9) Dishes live in a gray area between personal and universal

Kevin explicitly pointed out that dishes are not exactly Yelp/Google-style universal facts, but they also are not purely personal in every case.

Implication:
- Dish data likely needs a **hybrid model**.
- A user's own dish notes should always be available in that user's personal layer.
- Shared/canonical dish suggestions should only emerge when confidence is high enough.
- Do not prematurely treat every user-entered dish as globally canonical.

Practical rule:
- `my dish memory` is private/personal by default
- `shared dish knowledge` should require a confidence threshold
- dish confidence can come from:
  - repeated mentions across users
  - repeated positive visits/orders
  - explicit admin or builder promotion
  - external menu/source corroboration later if desired

Kevin also explicitly sees the "what should I order here?" problem as a potentially major feature.
That matters because many users reach for reviews or ask staff when they are unsure what to order.

Implication:
- dish recommendation memory should be treated as a first-class product surface
- not just a minor add-on to restaurant storage
- personal dish memory + confidence-aware shared dish guidance may become one of the most-used features

### 10) Google Maps should remain a companion, not be replaced

Kevin wants to keep using Google Maps for map-native saving and discovery, especially the `Want to go` flag, while also importing that context into this system.
He also wants future awareness of when he happens to be near places he saved there.

Implication:
- Treat Google Maps as a **companion source and interface**, not something this product needs to replace.
- Imported Google Maps places should keep source metadata and map links.
- The product should support a distinction between:
  - `saved in Google Maps / want to go`
  - `personal restaurant memory inside this app`
- Location/proximity awareness is strategically important, but should be used with judgment rather than noisy alerting.
- Nearby awareness should eventually support prompts like:
  - places I already like near here
  - places I flagged in Google Maps and still want to try near here
- Design future schema and ingestion paths so Google-sourced places can coexist cleanly with conversationally added places and later sync/import workflows.

---

## Current Architecture

### Storage
- SQLite database: `restaurants.db`

### API / server
- `app.py`
- lightweight Python HTTP server using `http.server`
- currently intended for LAN/local use
- binds to `0.0.0.0:8787` by default

### Schema / seed / migrations
- `schema.sql`
- `seed_restaurants.json`
- `build_restaurant_db.py`
- `migrate_live_db.py`

### Web UI
- `web/index.html`
- `web/app.js`
- `web/styles.css`

### AI-facing discovery artifacts
- `openapi.json`
- `ai_instructions.json`
- `ai-plugin.json`

### MCP layer
- `mcp_server.py`
- stdio MCP wrapper around the restaurant database
- `MCP_INTEGRATION.md` documents user workflow and product framing

---

## What Has Been Implemented

### Core restaurant tracking
- restaurants
- aliases
- locations
- hours
- tags
- saved dishes
- raw source mentions

### Decision-support fields for assistant use
The schema includes fields intended to help an AI answer recommendation questions:
- `has_drive_through`
- `supports_dine_in`
- `supports_takeout`
- `supports_delivery`
- `good_for_dinner`
- `good_for_late_night`
- `good_for_quick_bite`
- `good_for_groups`
- `assistant_tips`
- `recommended_order`
- `avoid_order_notes`
- `area_summary`

### Visit logging
Implemented:
- `visits`
- `visit_items`

This supports logging:
- date
- meal period
- rating
- notes
- dish-specific impressions

### API endpoints
Currently implemented:
- `GET /api/meta`
- `GET /api/restaurants`
- `POST /api/restaurants`
- `GET /api/restaurants/:id`
- `PATCH /api/restaurants/:id`
- `POST /api/restaurants/:id/visits`

### Query/filter support
Current filter direction includes:
- search
- status
- late closing time
- wants hour research
- drive-through
- occasion (`dinner`, `late_night`, `quick_bite`, `groups`)

### AI-friendly discovery
Implemented:
- `GET /openapi.json`
- `GET /ai/instructions.json`
- `GET /.well-known/ai-plugin.json`

This makes the project more usable by other AI systems and future clients.

### MCP compatibility
Implemented:
- minimal stdio MCP server
- tools for listing, reading, updating, adding restaurants, logging visits, and retrieving builder context

This is the first serious step toward the product promise of:
**"Use your AI of choice with your restaurant memory."**

### Architecture direction: personal memory + canonical place facts
The next strong architectural direction is to split the model into at least two conceptual layers:

1. **Canonical/shared place facts**
   - place identity
   - locations
   - hours
   - map links
   - operational attributes like drive-through/takeout

2. **Personal user memory**
   - likes/dislikes
   - recommended orders
   - avoid notes
   - assistant tips
   - visits
   - personal dish impressions

This should help the product scale without becoming "another Yelp."

### Dish modeling direction
Dish data likely needs two layers too:

1. **Personal dish memory**
   - what a given user liked/disliked
   - what they personally want recommended again

2. **Shared/canonical dish candidates**
   - dishes that seem real and commonly relevant at a restaurant
   - promoted only when confidence is high enough

Future schema likely needs explicit confidence and provenance around shared dishes.

There is now a dedicated next-step design proposal for this at:
- `NEXTGEN_SCHEMA_PROPOSAL.md`

There is also now:
- `MIGRATION_PLAN.md` for how to get there incrementally
- `PRODUCT_POSITIONING.md` for how to describe the product and keep implementation aligned with the user promise

---

## Important Data Decisions Already Made

### Temecula / Breaking Bad restaurant note
Kevin said one record meant:
- a Temecula restaurant
- owned/associated with the actor from Breaking Bad

Current resolution:
- `Swing Inn Cafe & BBQ`
- associated in notes with Dean Norris

This was recorded as a likely match rather than as absolute truth.

### Sizzler note from Kevin
Kevin provided a concrete experiential note:
- likely Bellflower Sizzler
- the steak in the Classic Trio was surprisingly great
- recommend trying it again in the future

This has been logged as:
- a Bellflower location record for Sizzler
- a saved dish note
- a visit log
- assistant-facing recommendation text

This is an example of the kind of conversational memory the system should support well.

---

## Why the Current Shape Makes Sense

The current design tries to balance 4 roles:

1. **Database**
   - structured source of truth

2. **Assistant memory layer**
   - supports recommendation and recall in conversation

3. **Web admin/browse tool**
   - useful for direct inspection and editing

4. **Future API product surface**
   - usable by mobile apps and other AIs

This is intentionally not just "a website with a database behind it."

---

## Current Weak Spots / Incomplete Areas

### 1) Authentication / security
Current server is local/LAN oriented and unauthenticated.
That is fine for now, but it is not sufficient for broader exposure.

Future likely needs:
- auth
- user scoping / ownership
- write controls
- possibly API keys or token auth

### 2) Multi-user model
Current data model is essentially single-user / Kevin-centric.
If this becomes a real multi-user product, it will need:
- user/account tables
- ownership / sharing model
- per-user AI connections or agent preferences

### 3) MCP is implemented, but still minimal
The backend now has a working MCP layer, but it is intentionally lightweight.
Still missing:
- broader client testing
- richer resource/prompt surfaces if needed
- auth-aware deployment model
- possible future decision about direct DB access vs HTTP-backed MCP calls

### 4) More assistant-quality fields are still needed
Likely valuable future fields:
- cuisine tags
- neighborhood / city confidence
- approximate distance/travel relevance
- open-late confidence/source freshness
- price/value impressions
- ambience
- group-size fit nuance
- order reliability / consistency
- special cravings (wings, steak, fries, brunch, etc.)

### 5) Shared-vs-personal data model is not yet explicit enough
The current schema is still fairly flat.
It does not yet cleanly separate:
- canonical place facts
- per-user memory
- shared dish candidates
- per-user dish notes

This is one of the most important future architectural upgrades.

### 6) Better write UX
The API supports patching and visit logging, but the web UI is still light.
Likely future work:
- edit forms
- visit logging UI
- dish editing UI
- location/hour editing

### 7) Better temporal modeling
Hours and "what's open right now" are only partially developed.
Eventually, better support may be needed for:
- source freshness
- per-day hours
- holiday exceptions
- confidence in current open/closed status

---

## Recommended Near-Term Next Steps

### High priority
1. Add better editing flows in the web UI
2. Add richer structured fields for recommendations
3. Design the split between canonical place facts and personal memory explicitly
4. Improve location/hour capture with freshness metadata
5. Add more real data through conversational updates
6. Keep OpenAPI and AI instructions current with the real API
7. Design shared-dish confidence / promotion rules

### Strong medium-term move
6. Test the MCP server with real external AI clients and refine the workflow

### Longer-term
7. Introduce auth + user model
8. Build iOS client against the same API
9. Support multiple AI clients cleanly

---

## Guidance for Future Builders

If you are another AI taking a second pass:

### Preserve the core philosophy
Do not accidentally turn this into only:
- a CRUD dashboard
- a notes app
- a Yelp clone

It should remain a **decision-support memory system** for restaurants.

### Prefer additive evolution
Add capabilities without breaking:
- conversational update flows
- AI-readable structure
- API stability
- future iOS reuse

### Treat assistant-facing fields as first-class
Fields like `assistant_tips`, `recommended_order`, and `avoid_order_notes` are not hacks.
They are central to making the system useful in conversation.

### Keep raw user meaning alive
Messy source data is often still valuable.
Normalization is good, but not at the cost of losing the user's original intent.

### Keep this file updated
If you make meaningful architectural or philosophical changes, update this file.
That is part of the job.

---

## Practical Working Rule

When deciding between two designs, prefer the one that better supports this future user moment:

> "Hey, where should I eat tonight, and what should I order there based on what I already know I like?"

If the system gets better at answering that well — for Alfred, for another AI, or for a future app — it is moving in the right direction.
