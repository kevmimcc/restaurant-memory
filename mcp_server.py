#!/usr/bin/env python3
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("RESTAURANT_DB_PATH", str(BASE / "restaurants.db")))
SERVER_NAME = "restaurant-knowledge-mcp"
SERVER_VERSION = "0.1.0"

TOOLS = [
    {
        "name": "list_restaurants",
        "description": "List restaurants using optional search and recommendation-oriented filters like dinner, late night, drive-through, or groups.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "search": {"type": "string"},
                "status": {"type": "string", "enum": ["liked", "want_to_try", "unknown", "archived"]},
                "late_after": {"type": "string", "description": "24h time, e.g. 23:00"},
                "wants_hours": {"type": "boolean"},
                "drive_through": {"type": "boolean"},
                "occasion": {"type": "string", "enum": ["dinner", "late_night", "quick_bite", "groups"]},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100}
            }
        }
    },
    {
        "name": "get_restaurant",
        "description": "Get full detail for one restaurant, including locations, saved dishes, and recent visits.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "restaurant_id": {"type": "integer"},
                "canonical_name": {"type": "string"}
            }
        }
    },
    {
        "name": "add_restaurant",
        "description": "Add a new restaurant record.",
        "inputSchema": {
            "type": "object",
            "required": ["canonical_name"],
            "properties": {
                "canonical_name": {"type": "string"},
                "status": {"type": "string"},
                "category": {"type": "string"},
                "notes": {"type": "string"}
            }
        }
    },
    {
        "name": "update_restaurant",
        "description": "Patch an existing restaurant with notes, recommendation guidance, and decision-support fields.",
        "inputSchema": {
            "type": "object",
            "required": ["restaurant_id"],
            "properties": {
                "restaurant_id": {"type": "integer"},
                "status": {"type": "string"},
                "category": {"type": "string"},
                "area_summary": {"type": "string"},
                "wants_followup_hours": {"type": ["integer", "null"]},
                "has_drive_through": {"type": ["integer", "null"]},
                "supports_dine_in": {"type": ["integer", "null"]},
                "supports_takeout": {"type": ["integer", "null"]},
                "supports_delivery": {"type": ["integer", "null"]},
                "good_for_dinner": {"type": ["integer", "null"]},
                "good_for_late_night": {"type": ["integer", "null"]},
                "good_for_quick_bite": {"type": ["integer", "null"]},
                "good_for_groups": {"type": ["integer", "null"]},
                "price_tier": {"type": ["string", "null"]},
                "notes": {"type": ["string", "null"]},
                "assistant_tips": {"type": ["string", "null"]},
                "recommended_order": {"type": ["string", "null"]},
                "avoid_order_notes": {"type": ["string", "null"]}
            }
        }
    },
    {
        "name": "log_visit",
        "description": "Log a restaurant visit and optional item-level notes.",
        "inputSchema": {
            "type": "object",
            "required": ["restaurant_id", "visited_on"],
            "properties": {
                "restaurant_id": {"type": "integer"},
                "location_id": {"type": ["integer", "null"]},
                "visited_on": {"type": "string", "description": "ISO date, e.g. 2026-07-20"},
                "meal_period": {"type": ["string", "null"]},
                "rating": {"type": ["integer", "null"]},
                "total_spend": {"type": ["number", "null"]},
                "party_size": {"type": ["integer", "null"]},
                "notes": {"type": ["string", "null"]},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "item_name": {"type": "string"},
                            "rating": {"type": ["integer", "null"]},
                            "notes": {"type": ["string", "null"]}
                        }
                    }
                }
            }
        }
    },
    {
        "name": "get_builder_context",
        "description": "Return the builder memory/design philosophy for future maintainers or AI integrators.",
        "inputSchema": {"type": "object", "properties": {}}
    }
]

ALLOWED_UPDATE_FIELDS = {
    "status",
    "category",
    "area_summary",
    "wants_followup_hours",
    "has_drive_through",
    "supports_dine_in",
    "supports_takeout",
    "supports_delivery",
    "good_for_dinner",
    "good_for_late_night",
    "good_for_quick_bite",
    "good_for_groups",
    "price_tier",
    "notes",
    "assistant_tips",
    "recommended_order",
    "avoid_order_notes",
}


class McpServer:
    def __init__(self) -> None:
        self.running = True

    def run(self) -> None:
        while self.running:
            message = self.read_message()
            if message is None:
                break
            self.handle_message(message)

    def handle_message(self, message: dict[str, Any]) -> None:
        method = message.get("method")
        msg_id = message.get("id")
        params = message.get("params") or {}

        if method == "initialize":
            self.reply(msg_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            })
            return

        if method == "notifications/initialized":
            return

        if method == "ping":
            self.reply(msg_id, {})
            return

        if method == "tools/list":
            self.reply(msg_id, {"tools": TOOLS})
            return

        if method == "tools/call":
            try:
                result = self.call_tool(params.get("name"), params.get("arguments") or {})
                self.reply(msg_id, {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}]})
            except Exception as exc:
                self.reply(msg_id, {"content": [{"type": "text", "text": json.dumps({"error": str(exc)}, ensure_ascii=False)}], "isError": True})
            return

        if msg_id is not None:
            self.error(msg_id, -32601, f"Method not found: {method}")

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        if name == "list_restaurants":
            return list_restaurants(arguments)
        if name == "get_restaurant":
            return get_restaurant(arguments)
        if name == "add_restaurant":
            return add_restaurant(arguments)
        if name == "update_restaurant":
            return update_restaurant(arguments)
        if name == "log_visit":
            return log_visit(arguments)
        if name == "get_builder_context":
            return {"builder_memory": (BASE / 'BUILDER_MEMORY.md').read_text()}
        raise ValueError(f"Unknown tool: {name}")

    def read_message(self) -> dict[str, Any] | None:
        headers = {}
        while True:
            line = sys.stdin.buffer.readline()
            if not line:
                return None
            if line in (b"\r\n", b"\n"):
                break
            key, value = line.decode("utf-8").split(":", 1)
            headers[key.strip().lower()] = value.strip()
        length = int(headers.get("content-length", "0"))
        if length <= 0:
            return None
        body = sys.stdin.buffer.read(length)
        return json.loads(body.decode("utf-8"))

    def write_message(self, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        sys.stdout.buffer.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("utf-8"))
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()

    def reply(self, msg_id: Any, result: Any) -> None:
        self.write_message({"jsonrpc": "2.0", "id": msg_id, "result": result})

    def error(self, msg_id: Any, code: int, message: str) -> None:
        self.write_message({"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}})


def connect_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [part for part in value.split(",") if part]


def list_restaurants(args: dict[str, Any]) -> dict[str, Any]:
    search = (args.get("search") or "").strip().lower()
    status = (args.get("status") or "").strip()
    late_after = (args.get("late_after") or "").strip()
    wants_hours = bool(args.get("wants_hours"))
    drive_through = bool(args.get("drive_through"))
    occasion = (args.get("occasion") or "").strip()
    limit = int(args.get("limit") or 50)
    limit = max(1, min(limit, 100))

    conn = connect_db()
    rows = conn.execute(
        """
        SELECT
            r.id,
            r.canonical_name,
            r.status,
            r.category,
            r.area_summary,
            r.notes,
            r.assistant_tips,
            r.recommended_order,
            r.avoid_order_notes,
            r.wants_followup_hours,
            r.has_drive_through,
            r.good_for_dinner,
            r.good_for_late_night,
            r.good_for_quick_bite,
            r.good_for_groups,
            COALESCE(MAX(l.latest_known_close_time), '') AS latest_known_close_time,
            GROUP_CONCAT(DISTINCT l.city) AS cities,
            GROUP_CONCAT(DISTINCT sd.item_name) AS dishes
        FROM restaurants r
        LEFT JOIN locations l ON l.restaurant_id = r.id
        LEFT JOIN saved_dishes sd ON sd.restaurant_id = r.id
        GROUP BY r.id
        ORDER BY LOWER(r.canonical_name)
        """
    ).fetchall()
    conn.close()

    items = []
    for row in rows:
        item = dict(row)
        item["cities"] = split_csv(item["cities"])
        item["dishes"] = split_csv(item["dishes"])
        if search:
            haystack = " ".join([
                item["canonical_name"] or "",
                item["category"] or "",
                item["area_summary"] or "",
                item["notes"] or "",
                item["assistant_tips"] or "",
                item["recommended_order"] or "",
                item["avoid_order_notes"] or "",
                " ".join(item["cities"]),
                " ".join(item["dishes"]),
            ]).lower()
            if search not in haystack:
                continue
        if status and item["status"] != status:
            continue
        if wants_hours and not item["wants_followup_hours"]:
            continue
        if drive_through and item["has_drive_through"] != 1:
            continue
        close_time = item["latest_known_close_time"] or ""
        if late_after and (not close_time or close_time < late_after):
            continue
        if occasion == "dinner" and item["good_for_dinner"] != 1:
            continue
        if occasion == "late_night" and item["good_for_late_night"] != 1:
            continue
        if occasion == "quick_bite" and item["good_for_quick_bite"] != 1:
            continue
        if occasion == "groups" and item["good_for_groups"] != 1:
            continue
        items.append(item)
        if len(items) >= limit:
            break
    return {"restaurants": items, "count": len(items)}


def get_restaurant(args: dict[str, Any]) -> dict[str, Any]:
    restaurant_id = args.get("restaurant_id")
    canonical_name = args.get("canonical_name")
    if not restaurant_id and not canonical_name:
        raise ValueError("Provide restaurant_id or canonical_name")

    conn = connect_db()
    if restaurant_id:
        restaurant = conn.execute("SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
    else:
        restaurant = conn.execute("SELECT * FROM restaurants WHERE LOWER(canonical_name) = LOWER(?)", (canonical_name,)).fetchone()
    if not restaurant:
        conn.close()
        raise ValueError("Restaurant not found")

    rid = restaurant["id"]
    aliases = [dict(x) for x in conn.execute("SELECT alias_name, alias_type, notes FROM restaurant_aliases WHERE restaurant_id = ? ORDER BY alias_name", (rid,)).fetchall()]
    locations = [dict(x) for x in conn.execute("SELECT * FROM locations WHERE restaurant_id = ? ORDER BY is_primary DESC, city, label", (rid,)).fetchall()]
    dishes = [dict(x) for x in conn.execute("SELECT item_name, dish_type, recommendation_strength, notes FROM saved_dishes WHERE restaurant_id = ? ORDER BY item_name", (rid,)).fetchall()]
    tags = [x[0] for x in conn.execute("SELECT t.name FROM tags t JOIN restaurant_tags rt ON rt.tag_id=t.id WHERE rt.restaurant_id=? ORDER BY t.name", (rid,)).fetchall()]
    visits = [dict(x) for x in conn.execute("SELECT v.id, v.visited_on, v.meal_period, v.rating, v.total_spend, v.party_size, v.notes, l.label AS location_label, l.city AS location_city FROM visits v LEFT JOIN locations l ON l.id=v.location_id WHERE v.restaurant_id=? ORDER BY v.visited_on DESC, v.id DESC LIMIT 20", (rid,)).fetchall()]
    conn.close()
    return {
        "restaurant": dict(restaurant),
        "aliases": aliases,
        "locations": locations,
        "saved_dishes": dishes,
        "tags": tags,
        "visits": visits,
    }


def add_restaurant(args: dict[str, Any]) -> dict[str, Any]:
    canonical_name = (args.get("canonical_name") or "").strip()
    if not canonical_name:
        raise ValueError("canonical_name is required")
    status = (args.get("status") or "unknown").strip()
    category = (args.get("category") or "").strip() or None
    notes = (args.get("notes") or "").strip() or None

    conn = connect_db()
    try:
        cur = conn.execute(
            "INSERT INTO restaurants (canonical_name, status, category, notes, wants_followup_hours, source_confidence) VALUES (?, ?, ?, ?, 1, 'medium')",
            (canonical_name, status, category, notes),
        )
        conn.commit()
        restaurant = conn.execute("SELECT * FROM restaurants WHERE id = ?", (cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError as exc:
        conn.close()
        raise ValueError(str(exc))
    conn.close()
    return {"restaurant": dict(restaurant)}


def update_restaurant(args: dict[str, Any]) -> dict[str, Any]:
    restaurant_id = args.get("restaurant_id")
    if not restaurant_id:
        raise ValueError("restaurant_id is required")
    updates = []
    values = []
    for field, value in args.items():
        if field in ALLOWED_UPDATE_FIELDS:
            updates.append(f"{field} = ?")
            values.append(value)
    if not updates:
        raise ValueError("No valid fields to update")
    updates.append("updated_at = CURRENT_TIMESTAMP")
    values.append(restaurant_id)

    conn = connect_db()
    cur = conn.execute(f"UPDATE restaurants SET {', '.join(updates)} WHERE id = ?", values)
    if cur.rowcount == 0:
        conn.close()
        raise ValueError("Restaurant not found")
    conn.commit()
    restaurant = conn.execute("SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
    conn.close()
    return {"restaurant": dict(restaurant)}


def log_visit(args: dict[str, Any]) -> dict[str, Any]:
    restaurant_id = args.get("restaurant_id")
    visited_on = (args.get("visited_on") or "").strip()
    if not restaurant_id or not visited_on:
        raise ValueError("restaurant_id and visited_on are required")

    conn = connect_db()
    restaurant = conn.execute("SELECT id FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
    if not restaurant:
        conn.close()
        raise ValueError("Restaurant not found")

    cur = conn.execute(
        "INSERT INTO visits (restaurant_id, location_id, visited_on, meal_period, rating, total_spend, party_size, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            restaurant_id,
            args.get("location_id"),
            visited_on,
            args.get("meal_period"),
            args.get("rating"),
            args.get("total_spend"),
            args.get("party_size"),
            args.get("notes"),
        ),
    )
    visit_id = cur.lastrowid
    for item in args.get("items") or []:
        item_name = (item.get("item_name") or "").strip()
        if not item_name:
            continue
        conn.execute(
            "INSERT INTO visit_items (visit_id, item_name, rating, notes) VALUES (?, ?, ?, ?)",
            (visit_id, item_name, item.get("rating"), item.get("notes")),
        )
    conn.commit()
    visit = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()
    conn.close()
    return {"visit": dict(visit)}


if __name__ == "__main__":
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}")
    McpServer().run()
