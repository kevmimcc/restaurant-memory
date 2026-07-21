#!/usr/bin/env python3
import json
import os
import sqlite3
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "restaurants.db"
WEB_DIR = BASE / "web"
OPENAPI_PATH = BASE / "openapi.json"
AI_INSTRUCTIONS_PATH = BASE / "ai_instructions.json"
AI_PLUGIN_PATH = BASE / "ai-plugin.json"
HOST = os.environ.get("RESTAURANT_APP_HOST", "0.0.0.0")
PORT = int(os.environ.get("RESTAURANT_APP_PORT", "8787"))


class RestaurantHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/openapi.json":
            self.send_json(load_json_file(OPENAPI_PATH, request_base_url(self)))
            return
        if parsed.path == "/ai/instructions.json":
            self.send_json(load_json_file(AI_INSTRUCTIONS_PATH, request_base_url(self)))
            return
        if parsed.path == "/.well-known/ai-plugin.json":
            self.send_json(load_json_file(AI_PLUGIN_PATH, request_base_url(self)))
            return
        if parsed.path == "/api/restaurants":
            self.handle_restaurants_list(parsed)
            return
        if parsed.path.startswith("/api/restaurants/"):
            self.handle_restaurant_detail(parsed)
            return
        if parsed.path == "/api/meta":
            self.send_json({"db_path": str(DB_PATH), "port": PORT, "host": HOST})
            return
        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/restaurants":
            self.handle_create_restaurant()
            return
        if parsed.path.startswith("/api/restaurants/") and parsed.path.endswith("/visits"):
            self.handle_create_visit(parsed)
            return
        self.send_error(404, "Not found")

    def do_PATCH(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/restaurants/"):
            self.handle_update_restaurant(parsed)
            return
        self.send_error(404, "Not found")

    def handle_restaurants_list(self, parsed):
        params = parse_qs(parsed.query)
        search = (params.get("search", [""])[0] or "").strip().lower()
        status = (params.get("status", [""])[0] or "").strip()
        late_after = (params.get("late_after", [""])[0] or "").strip()
        wants_hours = (params.get("wants_hours", [""])[0] or "").strip()
        drive_through = (params.get("drive_through", [""])[0] or "").strip()
        occasion = (params.get("occasion", [""])[0] or "").strip()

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
                haystack = " ".join(
                    [
                        item["canonical_name"] or "",
                        item["category"] or "",
                        item["area_summary"] or "",
                        item["notes"] or "",
                        item["assistant_tips"] or "",
                        item["recommended_order"] or "",
                        item["avoid_order_notes"] or "",
                        " ".join(item["cities"]),
                        " ".join(item["dishes"]),
                    ]
                ).lower()
                if search not in haystack:
                    continue
            if status and item["status"] != status:
                continue
            if wants_hours == "1" and not item["wants_followup_hours"]:
                continue
            if drive_through == "1" and item["has_drive_through"] != 1:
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

        self.send_json({"restaurants": items, "count": len(items)})

    def handle_restaurant_detail(self, parsed):
        try:
            restaurant_id = int(parsed.path.rstrip("/").split("/")[-1])
        except ValueError:
            self.send_error(400, "Invalid restaurant id")
            return

        conn = connect_db()
        restaurant = conn.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (restaurant_id,),
        ).fetchone()
        if not restaurant:
            conn.close()
            self.send_error(404, "Restaurant not found")
            return

        aliases = conn.execute(
            "SELECT alias_name, alias_type, notes FROM restaurant_aliases WHERE restaurant_id = ? ORDER BY alias_name",
            (restaurant_id,),
        ).fetchall()
        locations = conn.execute(
            "SELECT * FROM locations WHERE restaurant_id = ? ORDER BY is_primary DESC, city, label",
            (restaurant_id,),
        ).fetchall()
        dishes = conn.execute(
            "SELECT item_name, dish_type, recommendation_strength, notes FROM saved_dishes WHERE restaurant_id = ? ORDER BY item_name",
            (restaurant_id,),
        ).fetchall()
        tags = conn.execute(
            """
            SELECT t.name
            FROM tags t
            JOIN restaurant_tags rt ON rt.tag_id = t.id
            WHERE rt.restaurant_id = ?
            ORDER BY t.name
            """,
            (restaurant_id,),
        ).fetchall()
        raw_mentions = conn.execute(
            "SELECT sequence_number, group_name, raw_text, confidence, notes FROM raw_mentions WHERE restaurant_id = ? ORDER BY sequence_number",
            (restaurant_id,),
        ).fetchall()
        visits = conn.execute(
            """
            SELECT
                v.id,
                v.visited_on,
                v.meal_period,
                v.rating,
                v.total_spend,
                v.party_size,
                v.notes,
                l.label AS location_label,
                l.city AS location_city
            FROM visits v
            LEFT JOIN locations l ON l.id = v.location_id
            WHERE v.restaurant_id = ?
            ORDER BY v.visited_on DESC, v.id DESC
            LIMIT 10
            """,
            (restaurant_id,),
        ).fetchall()
        conn.close()

        location_dicts = []
        for loc in locations:
            locd = dict(loc)
            locd["hours"] = []
            location_dicts.append(locd)

        self.send_json(
            {
                "restaurant": dict(restaurant),
                "aliases": [dict(x) for x in aliases],
                "locations": location_dicts,
                "saved_dishes": [dict(x) for x in dishes],
                "tags": [x[0] for x in tags],
                "raw_mentions": [dict(x) for x in raw_mentions],
                "visits": [dict(x) for x in visits],
            }
        )

    def handle_create_restaurant(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception:
            self.send_error(400, "Invalid JSON body")
            return

        canonical_name = (data.get("canonical_name") or "").strip()
        if not canonical_name:
            self.send_error(400, "canonical_name is required")
            return

        status = (data.get("status") or "unknown").strip()
        category = (data.get("category") or "").strip() or None
        notes = (data.get("notes") or "").strip() or None

        conn = connect_db()
        try:
            cur = conn.execute(
                """
                INSERT INTO restaurants (canonical_name, status, category, notes, wants_followup_hours, source_confidence)
                VALUES (?, ?, ?, ?, 1, 'medium')
                """,
                (canonical_name, status, category, notes),
            )
            conn.commit()
            restaurant_id = cur.lastrowid
            created = conn.execute("SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
        except sqlite3.IntegrityError as exc:
            conn.close()
            self.send_error(409, f"Could not create restaurant: {exc}")
            return
        conn.close()
        self.send_json({"restaurant": dict(created)}, status=201)

    def handle_update_restaurant(self, parsed):
        restaurant_id = parse_restaurant_id(parsed.path)
        if restaurant_id is None:
            self.send_error(400, "Invalid restaurant id")
            return

        data = self.read_json_body()
        if data is None:
            return

        allowed_fields = {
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

        updates = []
        values = []
        for field, value in data.items():
            if field not in allowed_fields:
                continue
            updates.append(f"{field} = ?")
            values.append(value)

        if not updates:
            self.send_error(400, "No valid fields to update")
            return

        updates.append("updated_at = CURRENT_TIMESTAMP")
        values.append(restaurant_id)

        conn = connect_db()
        cur = conn.execute(
            f"UPDATE restaurants SET {', '.join(updates)} WHERE id = ?",
            values,
        )
        if cur.rowcount == 0:
            conn.close()
            self.send_error(404, "Restaurant not found")
            return
        conn.commit()
        restaurant = conn.execute("SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
        conn.close()
        self.send_json({"restaurant": dict(restaurant)})

    def handle_create_visit(self, parsed):
        restaurant_id = parse_restaurant_id(parsed.path[:-7])
        if restaurant_id is None:
            self.send_error(400, "Invalid restaurant id")
            return

        data = self.read_json_body()
        if data is None:
            return

        visited_on = (data.get("visited_on") or "").strip()
        if not visited_on:
            self.send_error(400, "visited_on is required")
            return

        location_id = data.get("location_id")
        meal_period = data.get("meal_period")
        rating = data.get("rating")
        total_spend = data.get("total_spend")
        party_size = data.get("party_size")
        notes = data.get("notes")
        items = data.get("items") or []

        conn = connect_db()
        restaurant = conn.execute("SELECT id FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
        if not restaurant:
            conn.close()
            self.send_error(404, "Restaurant not found")
            return

        cur = conn.execute(
            """
            INSERT INTO visits (restaurant_id, location_id, visited_on, meal_period, rating, total_spend, party_size, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (restaurant_id, location_id, visited_on, meal_period, rating, total_spend, party_size, notes),
        )
        visit_id = cur.lastrowid

        for item in items:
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
        self.send_json({"visit": dict(visit)}, status=201)

    def send_json(self, payload, status=200):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        try:
            return json.loads(body.decode("utf-8"))
        except Exception:
            self.send_error(400, "Invalid JSON body")
            return None


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def split_csv(value):
    if not value:
        return []
    return [part for part in value.split(",") if part]


def parse_restaurant_id(path):
    try:
        return int(path.rstrip("/").split("/")[-1])
    except ValueError:
        return None


def request_base_url(handler):
    host = handler.headers.get("Host") or f"127.0.0.1:{PORT}"
    return f"http://{host}"


def load_json_file(path: Path, base_url: str):
    payload = json.loads(path.read_text())
    rewrite_urls(payload, base_url)
    return payload


def rewrite_urls(value, base_url: str):
    if isinstance(value, dict):
        for key, item in value.items():
            if key.endswith("url") and isinstance(item, str) and item.startswith("http://127.0.0.1:8787"):
                value[key] = item.replace("http://127.0.0.1:8787", base_url)
            else:
                rewrite_urls(item, base_url)
    elif isinstance(value, list):
        for item in value:
            rewrite_urls(item, base_url)


def main():
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}. Run build_restaurant_db.py first.")
    if not WEB_DIR.exists():
        raise SystemExit(f"Web directory not found: {WEB_DIR}")
    server = ThreadingHTTPServer((HOST, PORT), RestaurantHandler)
    print(f"Restaurant app running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
