# Core Entity Types

Purpose: distill recent real-world trial usage into the minimum important entity types the restaurant-memory schema likely needs.

This is not the final schema. It is a way to clarify what kinds of things the system is actually trying to remember.

---

## Why this exists

Recent trial usage surfaced that the product is not just about restaurants.
It is about several different layers of memory and decision support that need to stay separate enough to avoid becoming muddy.

Examples that drove this:
- Angelo's at Chapman & Haster
- favorite dish: Carne Asada Fries
- take-home vs eat-now judgment
- Nate's Korner as a Saturday morning breakfast burrito craving
- Google Maps `Want to go` imports
- Chipotle credit that expires and may take multiple visits to use
- preferred Chipotle location on Euclid

---

## Proposed core entity types

## 1) Place

What it is:
- the canonical restaurant/place identity

Examples:
- Angelo's
- Chipotle
- Nate's Korner
- Firehouse Subs

Likely contains:
- canonical name
- broad category / cuisine
- aliases
- maybe brand grouping

What it should not contain by default:
- Kevin's feelings about it
- personal urgency to visit
- subjective ordering advice

---

## 2) Place Location

What it is:
- a specific branch or physical location of a place

Examples:
- Angelo's near Chapman & Haster
- preferred Chipotle on Euclid
- UCI In-N-Out location

Likely contains:
- address
- city
- area summary
- coordinates
- map links
- hours
- operational facts like drive-through / dine-in / takeout / delivery
- source / verification info for these facts

Why it matters:
- route-aware recommendations
- nearby awareness
- preferred branch tracking
- exact hours and map data

---

## 3) User Place Profile

What it is:
- Kevin's personal relationship to a place

Examples:
- liked
- want to try
- archived
- good for dinner
- good for groups
- good take-home option

Likely contains:
- status
- notes
- assistant tips
- recommended order summary
- avoid order summary
- dinner / breakfast / late-night / quick-bite / group fit
- take-home / travels-well style judgments
- personal priority or ranking later
- optional intent strength for saved-but-unvisited places (`casual`, `priority`, `must_try`)

Why it matters:
- this is the core memory layer for recommendations
- this is where personal taste lives

---

## 4) User Place Location Preference

What it is:
- Kevin's personal relationship to a specific location

Examples:
- preferred Chipotle on Euclid
- UCI In-N-Out is the best one
- this branch works well on the way home

Likely contains:
- preferred location rank
- branch-specific notes
- branch-specific quality judgments
- route-home usefulness
- take-home suitability for that location if it differs

Why it matters:
- place-level memory alone is too coarse for real-world decisions

---

## 5) User Dish Profile

What it is:
- Kevin's memory of a dish/order at a place

Examples:
- Angelo's Carne Asada Fries
- Firehouse Italian at Firehouse Subs
- Nate's Korner Breakfast Burrito

Likely contains:
- display name
- place reference
- optional location reference
- status like liked / favorite / avoid / curious
- recommendation strength
- notes
- maybe last confirmed date

Why it matters:
- this is one of the highest-value product surfaces
- it answers “what should I order?”

---

## 6) Visit

What it is:
- a specific time Kevin went to a place

Examples:
- a past Sizzler visit
- a future Chipotle visit using expiring credit

Likely contains:
- date
- place
- location
- meal period
- rating
- spend
- notes

Why it matters:
- preserves real history
- supports stronger memory than static notes alone

---

## 7) Visit Item

What it is:
- what Kevin actually ordered during a visit

Examples:
- Classic Trio steak
- Carne Asada Fries
- Breakfast Burrito

Likely contains:
- raw item name
- linked dish profile if known
- rating
- notes
- optional meal photo reference(s)

Why it matters:
- this is evidence for dish memory
- later it can support confidence-aware dish promotion if desired
- photos make meal memory much stronger than text alone

---

## 7b) Meal Memory Artifact (lightweight)

What it is:
- extra memory attached to a visit item or visit, especially photos and freeform notes

Examples:
- Cheesecake Factory meal photo
- quick note about what was ordered and how it was

Likely contains:
- visit id or visit item id
- photo reference(s)
- raw item name(s)
- notes
- optional rating

Why it matters:
- this solves the real problem of weak meal memory without needing a perfect dish catalog
- it works even when canonical dish names are unknown or messy

---

## 7c) Planned Visit / Reservation

What it is:
- an upcoming meal plan tied to a place or location

Examples:
- Chubby Cattle in Cerritos on Friday at 4pm

Likely contains:
- place id
- location id
- scheduled time
- notes
- status (planned / completed / canceled)

Why it matters:
- upcoming plans are different from completed visit history
- useful for reminders, planning, and later converting into a real visit log

---

## 8) External Source Reference

What it is:
- provenance for place/location facts and imports

Examples:
- Google Maps search link
- imported from Google Maps `Want to go`
- manually added from conversation

Likely contains:
- source type
- source identifier
- source URL
- confidence / verification level
- last checked time
- refresh-after time

Why it matters:
- supports “use now, clean later”
- separates guessed facts from verified ones

---

## 9) External List Membership

What it is:
- a record that a place belongs to some external saved list or imported collection

Examples:
- Google Maps `Want to go`
- maybe future lists from elsewhere

Likely contains:
- source reference
- list name
- imported at
- still active / removed state

Why it matters:
- this is not the same thing as personal restaurant status
- `want_to_try` and `saved in Google Maps` are related but different

---

## 10) Curated List / Hit List

What it is:
- a user-owned or shared collection of places with some list-level meaning

Examples:
- Kevin's own hit list
- a public list another user shared
- a private DM list from a friend
- a plain text import of places to try

Likely contains:
- list title
- owner / curator
- visibility
- source type
- notes / theme
- imported_at

Why it matters:
- this is not the same as a single place status
- lists can carry meaning, ordering, and social context

---

## 11) List Membership

What it is:
- the relationship between a place and a curated list

Examples:
- Angelo's on Kevin's hit list
- a taco spot on a friend's Anaheim recommendations list

Likely contains:
- list id
- place id
- optional rank/order
- notes
- added_at
- active/removed state

Why it matters:
- allows multiple overlapping lists without muddying core place memory

---

## 12) Place Reason / Incentive / Obligation

What it is:
- a time-bound or practical reason Kevin may want or need to go to a place

Examples:
- Chipotle money expires at the end of the month
- may take 4 visits to use it up
- gift card
- promo / coupon
- social obligation
- specific craving

Likely contains:
- reason type
- title / note
- expiration date
- value remaining
- estimated visits remaining
- urgency
- status

Why it matters:
- this is different from liking a place
- it can drive recommendations and reminders even when preference is not the only factor

---

## 13) Outstanding Question / Cleanup Prompt

What it is:
- a structured data gap the system may want to resolve later

Examples:
- What time does Angelo's close?
- Confirm exact address for Chapman & Haster location
- Does this place travel well?
- Is this a Saturday morning place?

Likely contains:
- related place or location
- question type
- prompt text
- confidence / importance
- open / resolved / snoozed state

Why it matters:
- powers interview mode
- supports desk-time cleanup without interrupting live use

---

## 14) User Context Anchor

What it is:
- a reusable place in Kevin's life used for reasoning

Examples:
- work
- home

Likely contains:
- label
- address or coordinates
- optional schedule/context

Why it matters:
- needed for route-aware and “closer to home first” recommendations
- should not be hard-coded into restaurant records

---

## Strongest emerging schema shape

If simplified, the system looks like this:

### Canonical world layer
- Place
- Place Location
- External Source Reference
- External List Membership

### Personal memory layer
- User Place Profile
- User Place Location Preference
- User Dish Profile
- Visit
- Visit Item
- Meal Memory Artifact
- Curated List / Hit List
- List Membership
- Place Reason / Incentive / Obligation

### Maintenance / intelligence layer
- Outstanding Question / Cleanup Prompt
- User Context Anchor

That feels much closer to the real product than a single flat restaurant table.

---

## Practical takeaway

If the next schema direction preserves these entity distinctions, the product should be able to handle:
- restaurant memory
- order memory
- location specificity
- Google Maps companion usage
- route-home recommendations
- take-home judgments
- Saturday-morning style context
- expiring-credit / reason-to-go workflows
- interview-mode cleanup

That is the shape the recent user stories are pointing toward.
