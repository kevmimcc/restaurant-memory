# MCP Integration and Bring-Your-Own-AI Workflow

This project now has two integration surfaces:

1. **HTTP JSON API**
   - best for web/mobile apps and custom integrations
2. **MCP server (`mcp_server.py`)**
   - best for AI assistants and coding tools that support Model Context Protocol

---

## Why MCP matters here

If the product promise is:

> "Have your own AI of choice use this restaurant memory"

then MCP is one of the strongest modern standards to support that promise.

MCP makes it possible for an AI client to treat this backend as a **tool source** rather than just a website.

That means the AI can do things like:
- search restaurants
- fetch recommendation notes
- update guidance
- log visits
- retrieve builder context

without custom one-off prompt glue.

---

## What is implemented

### MCP server
- file: `mcp_server.py`
- transport: **stdio**
- dependency profile: no external package required
- storage: directly reads/writes `restaurants.db`

### MCP tools exposed
- `list_restaurants`
- `get_restaurant`
- `add_restaurant`
- `update_restaurant`
- `log_visit`
- `get_builder_context`

This is intentionally a thin wrapper around the current restaurant knowledge model.

---

## Current product story

A clean way to explain this to future users:

### Short version

**Bring your own AI.**
Use Claude, Cursor, or another MCP-capable assistant to search, update, and learn from your personal restaurant memory.

### Longer version

This system keeps your restaurant preferences, favorite dishes, visit history, and recommendation notes in one place.
Then your preferred AI assistant can use that memory to answer questions like:
- Where should I eat tonight?
- What’s still open late?
- What’s good for groups?
- What should I order there again?
- What should I avoid?

The key idea is that **the memory belongs to the user**, not to any single assistant vendor.

That is strategically important.

Also important: this product should not try to replicate Yelp.
Shared place facts are useful, but they are support infrastructure for the memory system, not the main product.

---

## User workflow: how someone adds their AI

There are really 3 modes.

### Mode 1: AI assistant with MCP support

Best example workflow:
1. User installs or already uses an MCP-capable AI client
2. User adds this project as an MCP server
3. The AI now sees restaurant tools directly
4. The user talks naturally to their AI

Example outcomes:
- "Find me quick drive-through dinner options"
- "Log that I went to Sizzler and the steak was great"
- "What do I already know about HiroNori?"

### Mode 2: AI assistant with OpenAPI / action support

Some tools and ecosystems work better with OpenAPI than MCP.
For those:
1. point the assistant/tool to `openapi.json`
2. let it call the HTTP API
3. optionally also provide `ai/instructions.json`

This is useful when the AI platform supports API actions but not MCP.

### Mode 3: no AI at all

The user can still:
- browse the web app
- later use an iOS app
- interact with the same backend directly

This is important because the system should not collapse if the AI layer changes.

---

## Popular AI client examples

These examples are directional and should be re-checked against each product's latest config format.

### 1) Claude Desktop / Claude-style MCP clients

These are the cleanest fit for local MCP servers.
Typical idea:
- configure an MCP server entry
- command points to `python3`
- args point to `mcp_server.py`

Conceptual example:

```json
{
  "mcpServers": {
    "restaurant-knowledge": {
      "command": "python3",
      "args": ["/absolute/path/to/projects/restaurant-database/mcp_server.py"]
    }
  }
}
```

User experience:
- Claude can call restaurant tools directly
- good fit for personal AI assistant workflows

### 2) Cursor

Cursor has growing MCP/tool integration patterns and is a plausible fit for builder-oriented workflows.
This is useful if a user wants their coding assistant to also interact with personal data tools.

Likely workflow:
- register the MCP server in Cursor's tool/server config
- let Cursor query and update the restaurant memory

Good fit for:
- technical users
- users already living in Cursor

### 3) Other MCP-capable assistants

Any AI client that can attach stdio MCP servers is a potential fit.
That is the whole point of using a standard layer.

### 4) OpenAI-style action/API clients

Some AI products may not support local MCP directly but may support:
- API actions
- custom tools
- OpenAPI imports

In those cases, use:
- `openapi.json`
- `ai/instructions.json`
- LAN/local URL if appropriate

---

## What “bring your own AI” should mean in product language

Good framing:
- **Your restaurant memory, your AI choice**
- **Use your favorite assistant with your own food memory**
- **One restaurant brain, many interfaces**
- **Works with AI chat, web, and future mobile apps**

The strongest value proposition is not just "AI-enabled restaurant tracker."
It is:

> A portable restaurant memory layer that your preferred AI can actually use.

That is a better story.

---

## Suggested onboarding story for users

### Basic onboarding
1. Start the backend
2. Import or build your restaurant list
3. Connect your AI of choice
4. Ask natural questions
5. Let your AI keep the memory updated over time

### Example user promise
- "Tell your assistant what you liked, what was disappointing, where you went, and what stays open late. Next time, it remembers."

That is much more compelling than a static app pitch.

---

## Current limitations

### 1) Local-first
Current setup is local/LAN oriented.
That is good for prototyping and privacy, but not yet a polished hosted product.

### 2) No auth yet
There is no real authentication/authorization model yet.
That must be solved before serious multi-user or internet-facing deployment.

### 3) Single-user assumptions
The current schema is effectively Kevin-centered.
A real product version will need user/account ownership and probably per-user AI connections.

### 3.5) Shared place facts vs personal memory are not fully split yet
The current architecture direction is clear, but the explicit schema split still needs to happen.

Long-term likely layers:
- canonical/shared place facts
- personal place memory
- personal dish memory
- confidence-scored shared dish knowledge

### 4) MCP implementation is minimal
The current MCP server is intentionally lightweight:
- stdio transport
- tools only
- no external SDK
- no advanced resource/prompt layers yet

This is good enough to prove the interface pattern, but not the final version.

---

## Recommended next evolution

### Near term
- keep the MCP tool list small and high-value
- improve recommendation fields
- add richer edit/log flows
- test with real MCP-capable clients

### Medium term
- add auth
- add user/account model
- add hosted deployment story
- decide whether MCP should read directly from DB or call the HTTP API

### Long term
- support multiple user-selected AI clients cleanly
- support mobile app + AI side by side
- make the memory portable between interfaces without lock-in

---

## Practical builder guidance

If another builder is deciding whether to add something to the MCP layer, ask:

- Does this help an AI answer restaurant questions better?
- Does this help an AI keep the restaurant memory up to date?
- Does this preserve user ownership of the memory?
- Does this avoid locking the project to one assistant vendor?

If yes, it is probably aligned.
