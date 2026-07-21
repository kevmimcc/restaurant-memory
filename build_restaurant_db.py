#!/usr/bin/env python3
import json
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "restaurants.db"
SEED_PATH = BASE / "seed_restaurants.json"
SCHEMA_PATH = BASE / "schema.sql"


def main() -> None:
    schema = SCHEMA_PATH.read_text()
    seed = json.loads(SEED_PATH.read_text())

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(schema)

    restaurant_id_by_key = {}

    for restaurant in seed["restaurants"]:
        has_any_hour_data = any(
            loc.get("latest_known_close_time") or loc.get("hours")
            for loc in restaurant.get("locations", [])
        )
        wants_followup_hours = restaurant.get("wants_followup_hours")
        if wants_followup_hours is None:
            wants_followup_hours = not has_any_hour_data

        cur = conn.execute(
            """
            INSERT INTO restaurants (
                canonical_name,
                status,
                category,
                area_summary,
                wants_followup_hours,
                has_drive_through,
                supports_dine_in,
                supports_takeout,
                supports_delivery,
                good_for_dinner,
                good_for_late_night,
                good_for_quick_bite,
                good_for_groups,
                price_tier,
                notes,
                assistant_tips,
                recommended_order,
                avoid_order_notes,
                source_confidence,
                raw_status_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                restaurant["canonical_name"],
                restaurant.get("status", "unknown"),
                restaurant.get("category"),
                restaurant.get("area_summary"),
                1 if wants_followup_hours else 0,
                restaurant.get("has_drive_through"),
                restaurant.get("supports_dine_in"),
                restaurant.get("supports_takeout"),
                restaurant.get("supports_delivery"),
                restaurant.get("good_for_dinner"),
                restaurant.get("good_for_late_night"),
                restaurant.get("good_for_quick_bite"),
                restaurant.get("good_for_groups"),
                restaurant.get("price_tier"),
                restaurant.get("notes"),
                restaurant.get("assistant_tips"),
                restaurant.get("recommended_order"),
                restaurant.get("avoid_order_notes"),
                restaurant.get("source_confidence", "medium"),
                restaurant.get("raw_status_note"),
            ),
        )
        restaurant_id = cur.lastrowid
        restaurant_id_by_key[restaurant["key"]] = restaurant_id

        for alias in restaurant.get("aliases", []):
            conn.execute(
                "INSERT INTO restaurant_aliases (restaurant_id, alias_name, alias_type, notes) VALUES (?, ?, ?, ?)",
                (restaurant_id, alias["name"], alias.get("type", "aka"), alias.get("notes")),
            )

        for tag in restaurant.get("tags", []):
            tag_id = get_or_create_tag(conn, tag)
            conn.execute(
                "INSERT OR IGNORE INTO restaurant_tags (restaurant_id, tag_id) VALUES (?, ?)",
                (restaurant_id, tag_id),
            )

        for loc in restaurant.get("locations", []):
            cur = conn.execute(
                """
                INSERT INTO locations (
                    restaurant_id,
                    label,
                    city,
                    area_note,
                    address,
                    is_primary,
                    latest_known_close_time,
                    late_night_cutoff,
                    yelp_url,
                    google_maps_url,
                    notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    restaurant_id,
                    loc.get("label"),
                    loc.get("city"),
                    loc.get("area_note"),
                    loc.get("address"),
                    1 if loc.get("is_primary", False) else 0,
                    loc.get("latest_known_close_time"),
                    loc.get("late_night_cutoff"),
                    loc.get("yelp_url"),
                    loc.get("google_maps_url"),
                    loc.get("notes"),
                ),
            )
            location_id = cur.lastrowid

            for hour in loc.get("hours", []):
                conn.execute(
                    """
                    INSERT INTO location_hours (
                        location_id,
                        day_of_week,
                        open_time,
                        close_time,
                        closes_next_day,
                        source,
                        notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        location_id,
                        hour["day_of_week"],
                        hour.get("open_time"),
                        hour.get("close_time"),
                        1 if hour.get("closes_next_day", False) else 0,
                        hour.get("source"),
                        hour.get("notes"),
                    ),
                )

        for dish in restaurant.get("saved_dishes", []):
            conn.execute(
                """
                INSERT INTO saved_dishes (
                    restaurant_id,
                    item_name,
                    dish_type,
                    recommendation_strength,
                    notes
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    restaurant_id,
                    dish["item_name"],
                    dish.get("dish_type"),
                    dish.get("recommendation_strength", "mentioned"),
                    dish.get("notes"),
                ),
            )

        location_id_by_label = {}
        for row in conn.execute(
            "SELECT id, label, city FROM locations WHERE restaurant_id = ?",
            (restaurant_id,),
        ):
            if row[1]:
                location_id_by_label[row[1]] = row[0]
            if row[2]:
                location_id_by_label[row[2]] = row[0]

        for visit in restaurant.get("visits", []):
            cur = conn.execute(
                """
                INSERT INTO visits (
                    restaurant_id,
                    location_id,
                    visited_on,
                    meal_period,
                    rating,
                    total_spend,
                    party_size,
                    notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    restaurant_id,
                    location_id_by_label.get(visit.get("location")),
                    visit["visited_on"],
                    visit.get("meal_period"),
                    visit.get("rating"),
                    visit.get("total_spend"),
                    visit.get("party_size"),
                    visit.get("notes"),
                ),
            )
            visit_id = cur.lastrowid

            for item in visit.get("items", []):
                conn.execute(
                    "INSERT INTO visit_items (visit_id, item_name, rating, notes) VALUES (?, ?, ?, ?)",
                    (
                        visit_id,
                        item["item_name"],
                        item.get("rating"),
                        item.get("notes"),
                    ),
                )

    for idx, mention in enumerate(seed["raw_mentions"], start=1):
        restaurant_id = restaurant_id_by_key.get(mention.get("restaurant_key"))
        conn.execute(
            """
            INSERT INTO raw_mentions (
                sequence_number,
                group_name,
                raw_text,
                parsed_restaurant_name,
                restaurant_id,
                confidence,
                notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                idx,
                mention.get("group_name"),
                mention["raw_text"],
                mention.get("parsed_restaurant_name"),
                restaurant_id,
                mention.get("confidence", "medium"),
                mention.get("notes"),
            ),
        )

    conn.commit()

    restaurant_count = conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
    location_count = conn.execute("SELECT COUNT(*) FROM locations").fetchone()[0]
    dish_count = conn.execute("SELECT COUNT(*) FROM saved_dishes").fetchone()[0]
    raw_count = conn.execute("SELECT COUNT(*) FROM raw_mentions").fetchone()[0]

    print(f"Created {DB_PATH}")
    print(f"restaurants={restaurant_count} locations={location_count} saved_dishes={dish_count} raw_mentions={raw_count}")

    conn.close()


def get_or_create_tag(conn: sqlite3.Connection, name: str) -> int:
    existing = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
    if existing:
        return existing[0]
    cur = conn.execute("INSERT INTO tags (name) VALUES (?)", (name,))
    return cur.lastrowid


if __name__ == "__main__":
    main()
