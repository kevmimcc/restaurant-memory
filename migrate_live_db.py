#!/usr/bin/env python3
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "restaurants.db"

NEW_COLUMNS = [
    ("area_summary", "TEXT"),
    ("has_drive_through", "INTEGER CHECK (has_drive_through IN (0, 1))"),
    ("supports_dine_in", "INTEGER CHECK (supports_dine_in IN (0, 1))"),
    ("supports_takeout", "INTEGER CHECK (supports_takeout IN (0, 1))"),
    ("supports_delivery", "INTEGER CHECK (supports_delivery IN (0, 1))"),
    ("good_for_dinner", "INTEGER CHECK (good_for_dinner IN (0, 1))"),
    ("good_for_late_night", "INTEGER CHECK (good_for_late_night IN (0, 1))"),
    ("good_for_quick_bite", "INTEGER CHECK (good_for_quick_bite IN (0, 1))"),
    ("good_for_groups", "INTEGER CHECK (good_for_groups IN (0, 1))"),
    ("assistant_tips", "TEXT"),
    ("recommended_order", "TEXT"),
    ("avoid_order_notes", "TEXT"),
]


def column_names(conn):
    return {row[1] for row in conn.execute("PRAGMA table_info(restaurants)")}


def ensure_columns(conn):
    existing = column_names(conn)
    for name, ddl in NEW_COLUMNS:
        if name not in existing:
            conn.execute(f"ALTER TABLE restaurants ADD COLUMN {name} {ddl}")


def ensure_sizzler_bellflower(conn):
    restaurant = conn.execute(
        "SELECT id, notes, assistant_tips, recommended_order FROM restaurants WHERE canonical_name = 'Sizzler'"
    ).fetchone()
    if not restaurant:
        return
    restaurant_id = restaurant[0]

    location = conn.execute(
        "SELECT id FROM locations WHERE restaurant_id = ? AND city = 'Bellflower'",
        (restaurant_id,),
    ).fetchone()
    if location:
        location_id = location[0]
    else:
        cur = conn.execute(
            """
            INSERT INTO locations (restaurant_id, label, city, notes)
            VALUES (?, ?, ?, ?)
            """,
            (
                restaurant_id,
                "Bellflower",
                "Bellflower",
                "Added from Kevin follow-up note; exact address still needed.",
            ),
        )
        location_id = cur.lastrowid

    conn.execute(
        """
        UPDATE restaurants
        SET
            status = COALESCE(status, 'unknown'),
            category = COALESCE(category, 'steakhouse-chain'),
            supports_dine_in = COALESCE(supports_dine_in, 1),
            good_for_dinner = COALESCE(good_for_dinner, 1),
            good_for_groups = COALESCE(good_for_groups, 1),
            assistant_tips = ?,
            recommended_order = ?
        WHERE id = ?
        """,
        (
            merge_text(
                restaurant[2],
                "At least one recent Bellflower visit was a pleasant surprise: the steak in the Classic Trio was unexpectedly strong.",
            ),
            merge_text(
                restaurant[3],
                "If you end up at Sizzler again, try the steak that comes with the Classic Trio.",
            ),
            restaurant_id,
        ),
    )

    dish = conn.execute(
        "SELECT id, notes FROM saved_dishes WHERE restaurant_id = ? AND item_name = ?",
        (restaurant_id, "Steak (Classic Trio)"),
    ).fetchone()
    if dish:
        conn.execute(
            "UPDATE saved_dishes SET recommendation_strength = 'liked', notes = ? WHERE id = ?",
            (
                merge_text(dish[1], "Surprisingly great on a recent Bellflower visit; worth reordering."),
                dish[0],
            ),
        )
    else:
        conn.execute(
            """
            INSERT INTO saved_dishes (restaurant_id, item_name, dish_type, recommendation_strength, notes)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                restaurant_id,
                "Steak (Classic Trio)",
                "entree",
                "liked",
                "Surprisingly great on a recent Bellflower visit; worth reordering.",
            ),
        )

    existing_visit = conn.execute(
        """
        SELECT id FROM visits
        WHERE restaurant_id = ? AND location_id = ? AND visited_on = ? AND notes LIKE ?
        """,
        (restaurant_id, location_id, "2026-07-20", "%Classic Trio%"),
    ).fetchone()
    if not existing_visit:
        cur = conn.execute(
            """
            INSERT INTO visits (restaurant_id, location_id, visited_on, meal_period, rating, notes, party_size)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                restaurant_id,
                location_id,
                "2026-07-20",
                "dinner",
                8,
                "Logged after the fact; exact date may be approximate. Bellflower Sizzler visit: the steak that came with the Classic Trio was surprisingly great and worth trying again.",
                None,
            ),
        )
        visit_id = cur.lastrowid
        conn.execute(
            "INSERT INTO visit_items (visit_id, item_name, rating, notes) VALUES (?, ?, ?, ?)",
            (
                visit_id,
                "Steak (Classic Trio)",
                8,
                "Surprisingly great. Recommend to future self.",
            ),
        )


def seed_decision_helpers(conn):
    profiles = {
        "Raising Cane's": dict(has_drive_through=1, supports_takeout=1, good_for_quick_bite=1),
        "Chick-fil-A": dict(has_drive_through=1, supports_takeout=1, good_for_quick_bite=1),
        "In-N-Out Burger": dict(has_drive_through=1, supports_takeout=1, good_for_quick_bite=1),
        "Arby's": dict(has_drive_through=1, supports_takeout=1, good_for_quick_bite=1),
        "Popeyes": dict(has_drive_through=1, supports_takeout=1, good_for_quick_bite=1),
        "Farmer Boys": dict(has_drive_through=1, supports_takeout=1, good_for_quick_bite=1),
        "The Cheesecake Factory": dict(supports_dine_in=1, good_for_dinner=1, good_for_groups=1),
        "Fogo de Chão": dict(supports_dine_in=1, good_for_dinner=1, good_for_groups=1),
        "The Ranch": dict(supports_dine_in=1, good_for_dinner=1, good_for_groups=1),
        "Texas Roadhouse": dict(supports_dine_in=1, good_for_dinner=1, good_for_groups=1),
        "Sizzler": dict(supports_dine_in=1, good_for_dinner=1, good_for_groups=1),
    }
    for name, fields in profiles.items():
        assignments = ", ".join(f"{k} = COALESCE({k}, ?)" for k in fields)
        conn.execute(
            f"UPDATE restaurants SET {assignments} WHERE canonical_name = ?",
            (*fields.values(), name),
        )


def merge_text(existing, new_text):
    if not existing:
        return new_text
    if new_text in existing:
        return existing
    return f"{existing}\n\n{new_text}"


def main():
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    ensure_columns(conn)
    seed_decision_helpers(conn)
    ensure_sizzler_bellflower(conn)
    conn.commit()

    sizzler = conn.execute(
        "SELECT id, canonical_name, recommended_order, assistant_tips FROM restaurants WHERE canonical_name = 'Sizzler'"
    ).fetchone()
    print("Migration complete.")
    print("Sizzler:", sizzler)
    conn.close()


if __name__ == "__main__":
    main()
