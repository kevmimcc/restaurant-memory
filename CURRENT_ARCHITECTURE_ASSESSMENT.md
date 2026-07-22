# Current Architecture Assessment

Purpose: capture where the restaurant-memory project stands right now, especially whether the current schema is good enough for meaningful trial use and what should be tightened before larger feature expansion.

This is a design-status document, not an implementation spec.

---

## Executive summary

The current schema is **good enough for trial usage** and is already proving useful for:
- personal restaurant recall
- conversational updates
- favorite dish memory
- basic web browsing and cleanup
- visit logging

Important product constraint:
- this app must remain **usable without an AI assistant attached**
- AI should be a powerful interface, not a requirement for core usefulness

However, it is **not yet the right long-term schema** for the broader product direction.

The biggest current issue is that the live schema still mixes together:
- canonical place facts
- personal user memory
- dish memory
- external-source/import concerns

That flatness is acceptable for an early prototype, but it will become painful if we expand too far before tightening the model.

Recommended stance:
- keep using the current system for trial data and real interaction
- do **not** assume the current schema is final
- before building major new features, lock the next schema direction around place/location separation, user-memory separation, and source/import modeling
- design every important workflow so it has both an AI-assisted path and a non-AI/manual path

---

## What the current schema already does well

## 1) It supports the core user experience now

The current model already supports the most important near-term interactions:
- save restaurants
- mark liked vs want-to-try
- remember dish notes
- store assistant tips
- log visits
- browse and search in a local UI
- update records conversationally through Alfred

That means the system is already good enough to learn from real use.

## 2) It is aligned with the AI-first usage model

The schema includes fields that are not just CRUD storage; they are directly useful for assistant reasoning:
- `recommended_order`
- `avoid_order_notes`
- `assistant_tips`
- `good_for_dinner`
- `good_for_late_night`
- `good_for_quick_bite`
- `good_for_groups`

This is important. These fields make the data useful in conversation right now.

## 3) It preserves ambiguity better than an over-normalized first pass

The current model allows:
- raw mentions
- uncertain identities
- partial location data
- loose dish memory

That is a strength for early ingestion. It avoids fake certainty.

## 4) It has enough structure to migrate forward

Even though the schema is flat, it is not a dead end.
There are already useful separations in embryo form:
- restaurants
- locations
- location_hours
- saved_dishes
- visits / visit_items
- raw_mentions

Those can be migrated into a stronger model later without throwing away the data.

---

## Where the current schema is weak

## 1) Restaurant identity and user relationship are mixed together

The current `restaurants` table combines:
- what the place is
- how Kevin feels about it
- what it is good for
- what to order
- whether it needs more research

That works for a single-user prototype, but it is conceptually mixing:
- shared place facts
- personal preference memory

This is the most important schema weakness.

## 2) Place vs location is not explicit enough yet

The current system has a `locations` table, which is good, but the overall model still feels restaurant-centric rather than place/location-centric.

Problems this creates:
- location-specific preferences are awkward
- external map imports are awkward
- proximity/nearby features are awkward
- operational data like drive-through and hours may belong more strongly to location than to restaurant

This matters a lot if Google Maps import or area awareness becomes important.

## 3) External source modeling is not mature yet

Right now the schema has room for Google/Yelp URLs, but not a strong model for:
- source type
- source identifier
- import provenance
- freshness
- sync/re-import behavior
- external list membership (example: `Google Maps -> Want to go`)

That means imported map data would currently feel bolted on rather than native.

## 4) Coordinates and proximity are not first-class yet

The current live schema does not yet treat coordinates as first-class operational data in the active app model.
That blocks higher-value future questions like:
- what is near me right now?
- which want-to-try places are nearby?
- what saved places are near this errand route?

Without strong location modeling, the future proximity feature will be fragile.

## 5) Dish memory is useful now, but still semantically flat

Current `saved_dishes` works for personal usage, which is good.
But it does not yet distinguish clearly between:
- Kevin's personal favorite order
- a dish that exists at the place
- a dish that might later become shared/canonical knowledge

This is fine for now, but it should not be treated as the final dish model.

## 6) Single-user assumptions are embedded everywhere

That is acceptable today, but it means future multi-user or bring-your-own-AI expansion will require explicit ownership tables and migration.

---

## What the Google Maps idea revealed

The Google Maps `Want to go` feature request is useful because it exposed exactly where the current schema bends.

That request needs the system to represent at least four different things cleanly:

1. A real place in the world
2. A specific location of that place
3. Kevin's personal relationship to that place (`want_to_try`, `liked`, etc.)
4. The fact that the place also came from an external saved-list source (`Google Maps / Want to go`)

The current schema can approximate this, but not elegantly.

That means the Google Maps idea is not just a feature request.
It is a schema test.
And it strongly suggests the next architecture should separate:
- canonical place/location facts
- personal memory/profile state
- external source/import metadata

### Additional schema lessons from a real dinner recommendation flow

The dinner trial surfaced a few more important modeling needs:

1. **Travel context matters**
   - It is not enough to know whether Kevin likes a place.
   - Recommendation quality changes based on where he is leaving from, where he is headed, and whether he wants to get closer to home first.

2. **Home/work anchors should not be hard-coded into restaurant records**
   - The system likely needs user context such as common anchors (`work`, `home`, maybe other frequent destinations), then compute proximity against place locations.
   - This argues again for first-class coordinates and location-aware queries.

3. **Take-home/travel-well is a useful personal attribute**
   - Some foods are great if eaten immediately, but worse for takeout and carrying home.
   - That judgment is personal and belongs more in user-memory/profile fields than in canonical place facts.

4. **A place can be close but still be a worse fit**
   - Example: a burger spot may be geographically closer than another option but still lose because it does not travel home as well.
   - This means recommendation logic will eventually need both geographic facts and experience-based personal traits.

5. **Location-level quality may matter**
   - Kevin already has examples like preferred locations (e.g. specific branch is best).
   - This reinforces the need for user-specific location notes/preferences in addition to place-level memory.

6. **Meal-moment intent is missing in the current schema**
   - Real usage includes context like `Saturday morning soon`, not just generic `dinner` or `quick bite`.
   - The current live schema has some occasion-style booleans, but it does not model breakfast/brunch intent or recurring meal-moment affinity very well.
   - Future schema should likely support richer personal contexts such as breakfast, brunch, late-night, take-home, date-night, group meal, and trip-home fit.

7. **Reason-to-go / obligation-to-use is a separate concept from liking a place**
   - Real usage can include practical constraints like expiring store credit, gift cards, coupons, loyalty rewards, work stipends, social obligations, or limited-time reasons to visit a place.
   - Example: Kevin has Chipotle money that expires at the end of the month and may require multiple visits to use.
   - This is not just restaurant preference data; it is a time-bound action/priority layer tied to a place.
   - Future schema should likely support place-linked reasons such as:
     - benefit to use
     - amount/value remaining
     - expiration date
     - estimated visits remaining
     - optional urgency / reminder state

8. **Recommendation refinement needs richer subjective dimensions**
   - A user may like a recommendation in principle but reject it for situational reasons like: `I want something nicer`, `I want casual`, `I want quick`, `I want healthier`, or `I want somewhere that feels more like a treat`.
   - This means recommendation quality is not just about matching cuisine or saved favorites.
   - The system likely needs better subjective dimensions such as:
     - niceness / specialness
     - casual vs occasion-worthy
     - cheap vs spendy
     - indulgent vs lighter
     - fast vs slower sit-down
   - Some of these may belong as soft personal judgments rather than hard canonical facts.

9. **Curated hit lists are another distinct concept**
   - A user may want a list of places to visit that comes from:
     - their own manual list
     - another user sharing a public list
     - another user sending a list privately
     - a simple text file import
   - This is related to `want_to_try`, but is not identical.
   - A hit list may preserve order, source, curator identity, and list-level meaning.
   - Future schema should likely support a list/collection model instead of flattening all imported places directly into generic restaurant status.

9b. **There are at least two different intensities of `want to go`**
   - One is casual/opportunistic: `if I'm nearby, I'd check it out`.
   - Another is strong/priority: `I really need to try that`.
   - Those should not be treated as the same level of intent.
   - This likely wants either:
     - a priority/strength field on want-to-go style relationships, or
     - separate list semantics such as casual saved vs must-try.
   - This matters for recommendation ranking and for how often the system should surface the place.

10. **Meal-history memory with photos is more important than formal dish completion**
   - A user may want to remember meals at a place over time with photos and notes, even without a clean canonical menu model.
   - Example: Kevin wants stronger memory for Cheesecake Factory meals and imagines logging meals with photos and notes tied to the chain or a location.
   - Important simplification: this does **not** need a formal progress/completion system in v1.
   - It also does not require perfect knowledge of every canonical dish.
   - A better v1 is:
     - log a visit
     - attach meal photo(s)
     - attach raw item names and notes
     - browse meal history later
   - This keeps the feature lightweight while still solving the actual memory problem.

11. **Planned visits / reservations are different from past visits**
   - Real usage includes upcoming restaurant plans, not just places already visited.
   - Example: Kevin has a Chubby Cattle reservation in Cerritos on Friday at 4pm.
   - This should not be forced into the same model as completed visit history.
   - Future schema likely needs a lightweight planned-visit or reservation concept with fields like:
     - place
     - location
     - date/time
     - notes
     - status (planned / completed / canceled)

---

## Recommended schema decisions to lock next

Before building too many more features, these are the highest-value design decisions to settle.

## 1) Make canonical place vs personal memory an explicit split

This is the top priority.

The long-term model should clearly separate:
- **place facts**
  - name
  - category
  - locations
  - hours
  - map links
  - coordinates
- **user memory**
  - liked / want_to_try / archived
  - notes
  - assistant tips
  - recommended order
  - avoid notes
  - subjective tags like good for dinner/groups/late night

If this is not split, the schema will keep getting muddier.

## 2) Treat locations as first-class

The system should assume many useful facts belong at location level:
- address
- latitude / longitude
- hours
- drive-through
- takeout / dine-in / delivery
- Google Maps URL
- location-specific personal notes

This is required for nearby awareness and map import sanity.

## 3) Add a real source/provenance model

The system should be able to represent facts like:
- imported from Google Maps
- imported from a `Want to go` saved list
- manually added by Kevin
- inferred from conversational cleanup
- externally refreshed from another source later

This likely wants either:
- a source reference table, or
- a normalized related source/import table per place or location

Either way, source needs to become a first-class concept.

## 4) Decide how external saved-list membership should work

This is one of the concrete decisions the Google Maps idea forces.

A place may need both:
- personal status: `want_to_try`
- external-list membership: `google_maps:want_to_go`

These are related, but not identical.

Recommendation:
- do **not** collapse those into one concept
- keep personal status and imported-list/source membership as separate fields/tables

That will age much better.

## 5) Preserve dish memory as personal-by-default

Current instinct is right:
- Kevin's dish memory should be immediately useful
- it should not automatically become universal truth

Recommendation:
- keep personal dish memory first-class
- defer shared/canonical dish promotion until there is explicit evidence modeling

## 6) Keep migration practical, not academic

The schema should improve without forcing a giant rewrite.

That means:
- trial use can continue now
- migration should be staged
- compatibility layers are acceptable
- real usage data should shape the next schema rather than freezing everything too early

---

## Is the current schema “good”?

Short answer:
- **Good enough for real trial usage:** yes
- **Good enough as the final schema:** no
- **Good enough to keep learning while we refine the next architecture:** absolutely

That is actually a healthy place to be.
The current version is proving the product shape.
The next job is to keep the useful behavior while making the underlying model more correct.

---

## Recommended near-term posture

## Keep doing now
- continue adding real restaurant and dish memories
- continue trialing conversational updates
- continue using the web UI for browse/cleanup
- continue noticing friction points from real usage

## Avoid for the moment
- building too many new features directly into the flat schema
- assuming current restaurant-level fields are the final home for everything
- overfitting the UI before the next schema direction is clearer

## Prioritize next
1. finalize next-gen schema direction
2. explicitly define place/location/user/source separation
3. decide how Google Maps imports should map into the model
4. then build the next meaningful feature set on top of that cleaner structure

---

## Additional product idea: interview mode

A future feature should offer an **interview mode** where the system proactively asks the user targeted questions to fill data gaps.

This is especially useful because many missing fields are annoying to collect in the moment, but easy to answer later at a desk.

Good uses for interview mode:
- confirm exact location/address for a place already in memory
- verify hours or whether hours are still current
- distinguish place vs dish confusion
- collect favorite orders
- collect avoid notes
- clarify preferred branch/location
- capture context like `good Saturday morning spot`, `travels well`, or `good on the way home`

Important UX principle:
- interview mode should be **optional and opportunistic**, not constantly interruptive
- it should feel like cleanup/helpful memory-building, not paperwork

This fits the broader product workflow well:
- **live mode**: help now with imperfect data
- **desk/interview mode**: improve the memory model later through guided questions

## Practical conclusion

Historically, schema mistakes do get expensive later.
That concern is valid.

The good news here is:
- the current schema is not bad
- it is already useful
- and it is still early enough to improve cleanly

The right move now is not to freeze the current model out of fear.
It is to use the prototype, learn from real behavior, and then deliberately tighten the schema around the places where the product ambition is now becoming clearer.

In this project, the clearest pressure points are:
- place vs location
- canonical facts vs personal memory
- external source/import modeling
- proximity readiness
- personal dish memory vs shared dish knowledge

Those are the schema seams most worth getting right next.
