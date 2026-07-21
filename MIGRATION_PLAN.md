# Migration Plan

Purpose: define a pragmatic path from the current flat restaurant schema to the proposed next-generation architecture.

This plan is intentionally incremental.
The current system is useful now, so the migration should preserve functionality while gradually improving the model.

---

## Migration goals

We are trying to achieve all of these without breaking the current product:
- preserve the working local app and API
- preserve Alfred-first conversational updates
- separate canonical place facts from personal memory
- support future multi-user accounts
- support future shared dish confidence
- keep MCP/OpenAPI integrations viable throughout

---

## Current state summary

Current implemented model is effectively:
- one flat `restaurants` table
- supporting tables for aliases, locations, hours, tags, saved dishes, visits, visit_items, raw_mentions
- no true user table
- no split between shared place facts and personal memory
- no explicit shared dish candidate model

That is fine for phase 0, but it is not the final architecture.

---

## Migration principles

### 1) Keep the current app useful at every stage
Never require a full stop / rewrite just to gain architectural purity.

### 2) Prefer dual-write or compatibility views during transitions
If new tables are introduced, old interfaces should keep working until replaced.

### 3) Migrate semantics first, then UI, then cleanup
The data model should be made correct before the front-end is heavily reworked.

### 4) Personal memory must not be lost during normalization
If forced to choose, keep user meaning over structural elegance.

### 5) Dish migration must be conservative
Do not accidentally turn personal dish notes into universal dish facts.

---

## Recommended phases

## Phase 0 — current baseline

Status: already complete.

Current system already supports:
- local/LAN web app
- HTTP API
- MCP wrapper
- assistant-friendly recommendation fields
- visit logging
- AI-facing docs/discovery

Deliverables already present:
- `app.py`
- `mcp_server.py`
- `openapi.json`
- `ai_instructions.json`
- `NEXTGEN_SCHEMA_PROPOSAL.md`

---

## Phase 1 — introduce explicit user model

Goal: make the current system user-aware without major UX churn.

### Add
- `users`
- optional `ai_clients`

### Migration approach
- create a default bootstrap user (Kevin)
- backfill all current restaurant-related data as belonging to that user
- do **not** yet split the whole restaurant model

### Compatibility strategy
- keep current APIs functioning as if there is one default active user
- add optional user scoping internally, even if not yet exposed publicly

### Why first
- almost everything after this is easier if ownership exists
- future AI-of-choice story becomes more coherent

---

## Phase 2 — split restaurant into place facts + user place profile

Goal: separate shared/canonical facts from personal memory.

### Introduce
- `places`
- `place_aliases`
- `place_locations`
- `place_hours`
- `place_source_refs`
- `user_place_profiles`
- `user_place_locations`

### Mapping from current schema
Current `restaurants` data should split like this:

#### Move to `places`
- canonical name
- broad category
- maybe cuisine summary if available

#### Move to `place_locations`
- city
- address
- drive-through at location level
- dine-in/takeout/delivery flags where they are truly operational facts
- Google Maps/Yelp links

#### Move to `place_hours`
- current location hours rows
- late-night close info when it is really operational data

#### Move to `place_source_refs`
- external source linkage
- freshness metadata as added later

#### Move to `user_place_profiles`
- liked / want_to_try / archived
- notes
- assistant tips
- recommended order summary
- avoid order summary
- good for dinner / late night / quick bite / groups
- subjective price/value/ambience later

#### Move to `user_place_locations`
- preferences like "this location is the best"
- location-specific personal tips

### Compatibility strategy
Recommended options:

#### Option A: compatibility view
Build a `v_restaurants_compat` view that reassembles current flat behavior from new tables.

#### Option B: compatibility service layer
Keep the API contract stable while the backend reads from the new tables.

Preferred: **service-layer compatibility first**, then optional views.

### Risk
- some current fields are ambiguous between operational and personal
- builders should choose conservatively and document assumptions

---

## Phase 3 — split dish data into personal + shared candidate layers

Goal: handle the dish gray area correctly.

### Introduce
- `shared_dish_candidates`
- `dish_evidence`
- `user_dish_profiles`

### Mapping from current schema
Current `saved_dishes` should not all become shared dishes.

#### Default behavior
Each current saved dish becomes at least:
- a `user_dish_profile` for the bootstrap user

#### Optional promotion path
If a dish appears strong enough, create:
- a `shared_dish_candidate`
- supporting `dish_evidence`

But promotion should be conservative.

### Visit migration
Current `visit_items` should become:
- personal visit-item history immediately
- optional `dish_evidence` for shared candidates when matched confidently

### Suggested migration rules
- one-off personal dish note -> personal only
- repeat positive dish note across visits -> candidate for evidence
- cross-user repeat later -> stronger candidate

### Important rule
Preserve raw item text even if canonical mapping is uncertain.

---

## Phase 4 — source freshness and caching model

Goal: make operational data usable without live dependency on Yelp/Google every query.

### Add/expand
- `place_source_refs`
- freshness fields on hours/source data
- background refresh policy metadata

### Data fields to add
- `source_type`
- `source_identifier`
- `source_url`
- `last_checked_at`
- `confidence_score`
- `refresh_after`
- `notes`

### Behavior goal
- answer from cache first
- indicate uncertainty when useful
- refresh selectively when stale

### Why here
This can be layered in after the place split without changing core user-memory semantics.

---

## Phase 5 — API and MCP evolution

Goal: shift interfaces onto the new model without breaking user experience.

### HTTP API
Recommended path:
- keep current endpoint shapes for a while
- introduce versioned/internal mapping to the new schema
- add richer user/place/dish endpoints only when the new model is stable

### MCP
Recommended path:
- keep current tool names if possible
- improve tool internals to use new tables
- later add more specific tools if they truly help the AI

Examples of future tools:
- `find_order_suggestions`
- `get_place_hours_confidence`
- `promote_shared_dish_candidate`

### Important
Do not bloat the MCP surface prematurely.

---

## Phase 6 — auth and multi-user exposure

Goal: make the system real for multiple users and multiple AI clients.

### Add
- auth model
- ownership rules
- write permissions
- API key/session/token strategy

### Considerations
- LAN/local mode may remain simple
- hosted or shared mode will need stronger boundaries
- MCP and HTTP access should both respect user scoping

---

## Migration checklist by artifact

### Database
- [ ] add `users`
- [ ] add canonical place tables
- [ ] add user place profile tables
- [ ] add dish candidate/evidence/profile tables
- [ ] add source freshness fields

### API
- [ ] preserve current routes during migration
- [ ] make route handlers internally user-aware
- [ ] progressively migrate handlers to the new schema

### MCP
- [ ] preserve current tools
- [ ] move tool implementations to new schema
- [ ] add dish-specific guidance tools only if needed

### Web UI
- [ ] keep existing browsing stable
- [ ] add editing UIs only after schema semantics are stable
- [ ] later expose personal vs shared dish distinctions clearly

### Docs
- [ ] keep `BUILDER_MEMORY.md` current
- [ ] keep `NEXTGEN_SCHEMA_PROPOSAL.md` current
- [ ] update OpenAPI as routes evolve
- [ ] document user-facing onboarding for AI connections

---

## Suggested implementation order

If one builder were actually executing this, I would recommend:

1. Add `users` with bootstrap Kevin
2. Add `places` + `place_locations`
3. Add `user_place_profiles`
4. Migrate current restaurant reads through a compatibility layer
5. Add `user_dish_profiles`
6. Add `shared_dish_candidates` + `dish_evidence`
7. Add source freshness model
8. Add auth
9. Expand UI and iOS-facing API shapes

This order minimizes breakage while getting the architecture pointed the right way.

---

## Hard decisions to watch for

### 1) What counts as universal?
Not every field cleanly belongs to shared place facts.
When unsure:
- default subjective/recommendation content to user memory
- default operational facts to canonical place/location layers

### 2) When to promote dishes
This should be conservative.
False shared dish certainty is worse than under-sharing.

### 3) Whether MCP reads DB directly or calls HTTP API
Current MCP reads SQLite directly.
Long-term options:
- keep direct DB access for local mode
- switch to HTTP-backed MCP for deployed mode
- support both, depending on environment

### 4) How much compatibility to preserve
Preserve enough to avoid chaos, but don’t freeze the old model forever.

---

## Success condition

The migration is successful if, after the transition, the system can answer all of these better than it can now:
- Where should I eat tonight?
- Which favorites are still open?
- Which location do I like best?
- What should I order there?
- Is that dish just my note, or is it a strong shared recommendation?

If those answers get sharper without losing user-owned memory, the migration is working.
