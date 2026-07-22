# Next-Gen Schema Proposal

Purpose: define the next architectural step for the restaurant knowledge system.

This proposal is meant to translate the current philosophy into an explicit data model that can support:
- personal restaurant memory
- shared/canonical place facts
- assistant-friendly recommendations
- future multi-user support
- future iOS app support
- future multi-AI support

This is a proposal, not yet the implemented schema.

---

## Core design goal

Split the system into distinct layers so we do not confuse:
- generic place facts
- user-specific memory
- user-specific dish preference
- emerging shared dish knowledge

This is the main architectural shift needed to avoid becoming "another Yelp" while still supporting operational questions like:
- what's open now?
- which of my favorites are still open?
- what should I order there?

---

## Conceptual layers

### Layer 1: Canonical/shared place facts

This is the reusable place graph.
It should contain things that are broadly true about the place or location:
- canonical identity
- branch/location info
- address
- phone
- hours
- map links
- operational flags like drive-through or takeout
- source/freshness metadata

This layer can eventually be shared across users.

### Layer 2: User-specific place memory

This is the personal relationship layer.
It should contain things like:
- liked / want to try / archived
- personal notes
- assistant tips
- recommended order
- avoid notes
- subjective judgments like good for groups or dinner for this user
- maybe personal ranking or preference score later

This is where the real product differentiation lives.

### Layer 3: User-specific dish memory

This captures a user's own dish experiences.
Examples:
- what they ordered
- what they liked
- what they disliked
- what they want recommended again
- dish-specific caution notes

This should always exist independently of shared dish confidence.

### Layer 4: Shared/canonical dish candidates

This is the "gray area" layer Kevin called out.
A dish can become shared if there is enough evidence that:
- it is real
- it belongs to that restaurant
- it is commonly relevant or recommended

This should be confidence-based, not assumed by default.

---

## Proposed entities

## 1) users

Represents a person using the system.

Suggested fields:
- `id`
- `display_name`
- `email` (optional)
- `created_at`
- `updated_at`

Notes:
- needed for real multi-user support
- current system is effectively single-user, but should evolve here

---

## 2) ai_clients

Represents an AI/tool connection a user has chosen.

Suggested fields:
- `id`
- `user_id`
- `client_name` (e.g. Claude, Cursor, OpenAI custom action)
- `client_type` (mcp, openapi, internal, ios_app, etc.)
- `config_ref` or `connection_metadata`
- `created_at`
- `updated_at`

Notes:
- not strictly required for first multi-user pass
- useful if the product promise is "bring your own AI"

---

## 3) places

Canonical place identity shared across users when possible.

Suggested fields:
- `id`
- `canonical_name`
- `normalized_name`
- `brand_group` (optional)
- `category`
- `cuisine_summary`
- `website_url`
- `description`
- `created_at`
- `updated_at`

Notes:
- this is not the user's opinion of the place
- one place can have multiple physical locations

---

## 4) place_aliases

Alternative names for matching and ingestion.

Suggested fields:
- `id`
- `place_id`
- `alias_name`
- `alias_type`
- `notes`

---

## 5) place_locations

Specific branches / physical locations.

Suggested fields:
- `id`
- `place_id`
- `label`
- `city`
- `area_summary`
- `address`
- `latitude`
- `longitude`
- `phone`
- `is_primary`
- `drive_through_available`
- `supports_dine_in`
- `supports_takeout`
- `supports_delivery`
- `google_maps_url`
- `yelp_url`
- `created_at`
- `updated_at`

Notes:
- this is the right home for many operational facts
- drive-through probably belongs at location level more than place level

---

## 6) place_hours

Structured hours per location.

Suggested fields:
- `id`
- `location_id`
- `day_of_week`
- `open_time`
- `close_time`
- `closes_next_day`
- `is_special_override`
- `effective_start`
- `effective_end`
- `source_ref_id`
- `last_verified_at`
- `confidence_score`
- `refresh_after`
- `notes`

Notes:
- this should support cached local operation
- the app should not need live external lookups for every query

---

## 7) place_source_refs

Source/provenance for shared/canonical place facts.

Suggested fields:
- `id`
- `place_id` or `location_id`
- `source_type` (google_maps, yelp, manual, user, imported, etc.)
- `source_identifier`
- `source_url`
- `last_checked_at`
- `confidence_score`
- `refresh_after`
- `notes`

Notes:
- critical for handling stale hours elegantly
- helps separate source truth from app truth

---

## 8) user_place_profiles

This is the core personal relationship layer.

Suggested fields:
- `id`
- `user_id`
- `place_id`
- `status` (liked, want_to_try, unknown, archived)
- `personal_rating`
- `personal_priority`
- `notes`
- `assistant_tips`
- `recommended_order_summary`
- `avoid_order_summary`
- `good_for_dinner`
- `good_for_late_night`
- `good_for_quick_bite`
- `good_for_groups`
- `good_for_take_home`
- `travels_well`
- `price_value_feeling`
- `ambience_notes`
- `external_list_memberships` or normalized related table for things like `google_maps:want_to_go`
- `discovery_source_summary`
- `updated_at`
- `created_at`

Notes:
- many currently flat restaurant fields should likely move here eventually
- these are not universal truths; they are user-specific guidance

---

## 8b) user_place_reasons

Optional place-linked reasons, obligations, or incentives to go.

Suggested fields:
- `id`
- `user_id`
- `place_id`
- `reason_type` (gift_card, store_credit, expiring_reward, social_plan, craving, errand_pairing, other)
- `title`
- `notes`
- `value_remaining`
- `expiration_date`
- `estimated_visits_remaining`
- `urgency`
- `status` (active, used_up, expired, snoozed)
- `created_at`
- `updated_at`

Notes:
- this should stay separate from pure preference memory
- a user can like a place, dislike a place, or feel neutral, and still have a practical reason to go there
- this supports stories like expiring Chipotle money, limited-time credits, coupons, or a plan to take someone somewhere

---

## 9) user_place_locations

Optional user-specific overrides for a particular location.

Suggested fields:
- `id`
- `user_place_profile_id`
- `location_id`
- `personal_note`
- `preferred_location_rank`
- `location_specific_tip`
- `works_well_for_trip_home`
- `updated_at`

Notes:
- useful for things like: "UCI location is the best"
- this is a strong example of why place-level and user-level need separate layers

---

## 10) visits

User visit log.

Suggested fields:
- `id`
- `user_id`
- `place_id`
- `location_id`
- `visited_on`
- `meal_period`
- `rating`
- `total_spend`
- `party_size`
- `notes`
- `created_at`

Notes:
- current system already has a version of this
- should become explicitly user-owned

---

## 11) visit_items

Dish-level experience during a visit.

Suggested fields:
- `id`
- `visit_id`
- `dish_candidate_id` (nullable)
- `item_name_raw`
- `rating`
- `notes`

Notes:
- should support both raw item text and future canonical dish mapping

---

## 12) shared_dish_candidates

Shared/canonical dish layer, but confidence-scored.

Suggested fields:
- `id`
- `place_id`
- `canonical_dish_name`
- `dish_type`
- `description`
- `menu_section`
- `is_promoted`
- `confidence_score`
- `evidence_count`
- `first_seen_at`
- `last_seen_at`
- `promotion_state` (candidate, promoted, disputed, archived)
- `notes`

Notes:
- this is the key answer to the dish gray area
- a dish does not become shared just because one user typed it once

---

## 13) dish_evidence

Evidence supporting shared dish candidates.

Suggested fields:
- `id`
- `dish_candidate_id`
- `user_id` (nullable if external source)
- `visit_item_id` (nullable)
- `evidence_type` (user_mention, visit_item, manual_promotion, external_menu, imported)
- `sentiment` (positive, neutral, negative)
- `weight`
- `source_excerpt`
- `created_at`

Notes:
- this lets shared dish confidence be explainable, not magical
- important if the product ever surfaces shared dish recommendations broadly

---

## 14) user_dish_profiles

User-specific dish memory.

Suggested fields:
- `id`
- `user_id`
- `place_id`
- `location_id` (nullable)
- `dish_candidate_id` (nullable)
- `display_name`
- `status` (liked, favorite, disliked, curious, avoid)
- `recommendation_strength`
- `notes`
- `last_confirmed_at`
- `created_at`
- `updated_at`

Notes:
- this is where the user's own dish memory lives
- should always be available even if the dish never becomes shared/canonical

---

## 15) raw_mentions

Still useful as an ingestion layer.

Suggested fields:
- `id`
- `user_id`
- `group_name`
- `raw_text`
- `parsed_place_id`
- `parsed_dish_candidate_id`
- `confidence`
- `notes`
- `created_at`

Notes:
- preserve messy source material
- useful for auditability and later cleanup

---

## Recommended relationship model

### Place side
- `places` 1—many `place_locations`
- `places` 1—many `place_aliases`
- `place_locations` 1—many `place_hours`
- `places`/`place_locations` 1—many `place_source_refs`

### User side
- `users` 1—many `user_place_profiles`
- `users` 1—many `visits`
- `user_place_profiles` many—1 `places`
- `visits` many—1 `place_locations` (optional)

### Dish side
- `places` 1—many `shared_dish_candidates`
- `shared_dish_candidates` 1—many `dish_evidence`
- `users` 1—many `user_dish_profiles`
- `user_dish_profiles` optionally point to `shared_dish_candidates`
- `visit_items` optionally point to `shared_dish_candidates`

---

## How the dish confidence system should work

This is one of the most important product ideas.

### Default rule
A user's dish note is **personal by default**.
It should immediately be usable for that user.

### Shared promotion rule
A dish becomes a stronger shared candidate only when there is enough evidence.

Possible signals:
- multiple users mention the same dish at the same place
- multiple positive visit items point to the same dish
- explicit admin/builder promotion
- menu corroboration from an external source

### Suggested states
- `candidate`
- `promoted`
- `disputed`
- `archived`

### Suggested confidence behavior
- low confidence: visible privately, not broadly shared
- medium confidence: eligible to suggest as a tentative shared dish
- high confidence: safe to present as a strong dish candidate for that place

### UX implication
This could become a major feature:
- users often do not know what to order
- users often scan reviews or ask the server/waitress
- this system can become a personalized + confidence-aware ordering memory

This is potentially a very strong product surface, not a side note.

## Interview / guided cleanup mode

A future product mode should support guided follow-up questions that improve data quality over time.

Examples:
- “Was Angelo's on Chapman & Haster the right one?”
- “Do you remember what time it closes?”
- “Was Firehouse Italian a restaurant or a sandwich?”
- “Is this better for taking home or eating immediately?”
- “Is this a Saturday morning place for you?”

This mode should not be modeled as random chat only.
It likely wants explicit support for:
- low-confidence fields
- outstanding questions / data gaps
- maybe per-place or per-location cleanup prompts
- a resolved/unresolved state for important clarifications

The system should use this mode to improve memory quality without blocking in-the-moment usefulness.

---

## Query examples this schema should support

### Operational / canonical queries
- Which of my saved places are open after 11 PM?
- Which nearby favorites have drive-through?
- What are the hours confidence levels for these options?
- Which nearby places came from Google Maps `Want to go` imports?

### Personal memory queries
- Where should I eat tonight based on what I usually like?
- What did I like at Sizzler again?
- Which location did I prefer for In-N-Out?
- I’m in this area right now — did I already save anything nearby in Google Maps that I meant to try?
- I’m leaving work and heading home — what is a good dinner option that gets me closer to home and still travels well?
- Which places do I have a practical reason to use soon, like expiring credit, rewards, or gift cards?
- What place should I prioritize this week because something there expires soon?

### Dish recommendation queries
- What should I order at Porto's?
- Which places have dishes I've marked as favorites?
- If I'm at a place I haven't visited in a while, what did I like there before?
- What dishes are strong shared recommendations vs only my personal notes?

---

## Migration strategy recommendation

Do not rewrite everything at once.

### Phase 1
- keep current schema running
- add this design doc
- keep enriching existing data model

### Phase 2
- introduce new canonical `places` / `place_locations` / `user_place_profiles` tables
- migrate current `restaurants` into split layers

### Phase 3
- introduce `shared_dish_candidates`, `dish_evidence`, and `user_dish_profiles`
- migrate existing `saved_dishes` and visit items carefully

### Phase 4
- add auth/user model
- make MCP and HTTP API user-aware

---

## Product principle to preserve

Do not build Yelp.

Build:
- a personal restaurant memory system
- a portable AI-usable decision layer
- a shared place-facts cache where useful
- a confidence-aware ordering memory system

If the system gets much better at helping a user answer:

> "Where should I go, and what should I order?"

then the architecture is moving in the right direction.
