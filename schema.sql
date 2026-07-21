PRAGMA foreign_keys = ON;

CREATE TABLE restaurants (
    id INTEGER PRIMARY KEY,
    canonical_name TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'unknown' CHECK (status IN ('liked', 'want_to_try', 'unknown', 'archived')),
    category TEXT,
    area_summary TEXT,
    wants_followup_hours INTEGER NOT NULL DEFAULT 0 CHECK (wants_followup_hours IN (0, 1)),
    has_drive_through INTEGER CHECK (has_drive_through IN (0, 1)),
    supports_dine_in INTEGER CHECK (supports_dine_in IN (0, 1)),
    supports_takeout INTEGER CHECK (supports_takeout IN (0, 1)),
    supports_delivery INTEGER CHECK (supports_delivery IN (0, 1)),
    good_for_dinner INTEGER CHECK (good_for_dinner IN (0, 1)),
    good_for_late_night INTEGER CHECK (good_for_late_night IN (0, 1)),
    good_for_quick_bite INTEGER CHECK (good_for_quick_bite IN (0, 1)),
    good_for_groups INTEGER CHECK (good_for_groups IN (0, 1)),
    price_tier TEXT,
    notes TEXT,
    assistant_tips TEXT,
    recommended_order TEXT,
    avoid_order_notes TEXT,
    source_confidence TEXT NOT NULL DEFAULT 'medium' CHECK (source_confidence IN ('low', 'medium', 'high')),
    raw_status_note TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE restaurant_aliases (
    id INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    alias_name TEXT NOT NULL,
    alias_type TEXT NOT NULL DEFAULT 'aka',
    notes TEXT,
    UNIQUE (restaurant_id, alias_name)
);

CREATE TABLE locations (
    id INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    label TEXT,
    city TEXT,
    area_note TEXT,
    address TEXT,
    is_primary INTEGER NOT NULL DEFAULT 0 CHECK (is_primary IN (0, 1)),
    latest_known_close_time TEXT,
    late_night_cutoff TEXT,
    yelp_url TEXT,
    google_maps_url TEXT,
    notes TEXT
);

CREATE TABLE location_hours (
    id INTEGER PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    open_time TEXT,
    close_time TEXT,
    closes_next_day INTEGER NOT NULL DEFAULT 0 CHECK (closes_next_day IN (0, 1)),
    source TEXT,
    notes TEXT,
    UNIQUE (location_id, day_of_week)
);

CREATE TABLE tags (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE restaurant_tags (
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (restaurant_id, tag_id)
);

CREATE TABLE saved_dishes (
    id INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    item_name TEXT NOT NULL,
    dish_type TEXT,
    recommendation_strength TEXT NOT NULL DEFAULT 'mentioned' CHECK (recommendation_strength IN ('mentioned', 'liked', 'favorite')),
    notes TEXT
);

CREATE TABLE visits (
    id INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    location_id INTEGER REFERENCES locations(id) ON DELETE SET NULL,
    visited_on TEXT NOT NULL,
    meal_period TEXT CHECK (meal_period IN ('breakfast', 'brunch', 'lunch', 'dinner', 'late_night', 'snack')),
    rating INTEGER CHECK (rating BETWEEN 1 AND 10),
    total_spend REAL,
    party_size INTEGER,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE visit_items (
    id INTEGER PRIMARY KEY,
    visit_id INTEGER NOT NULL REFERENCES visits(id) ON DELETE CASCADE,
    item_name TEXT NOT NULL,
    rating INTEGER CHECK (rating BETWEEN 1 AND 10),
    notes TEXT
);

CREATE TABLE raw_mentions (
    id INTEGER PRIMARY KEY,
    sequence_number INTEGER NOT NULL UNIQUE,
    group_name TEXT,
    raw_text TEXT NOT NULL,
    parsed_restaurant_name TEXT,
    restaurant_id INTEGER REFERENCES restaurants(id) ON DELETE SET NULL,
    confidence TEXT NOT NULL DEFAULT 'medium' CHECK (confidence IN ('low', 'medium', 'high')),
    notes TEXT
);

CREATE VIEW v_restaurants AS
SELECT
    r.id,
    r.canonical_name,
    r.status,
    r.category,
    r.area_summary,
    r.wants_followup_hours,
    r.has_drive_through,
    r.supports_dine_in,
    r.supports_takeout,
    r.supports_delivery,
    r.good_for_dinner,
    r.good_for_late_night,
    r.good_for_quick_bite,
    r.good_for_groups,
    r.price_tier,
    r.notes,
    r.assistant_tips,
    r.recommended_order,
    r.avoid_order_notes,
    GROUP_CONCAT(DISTINCT t.name) AS tags,
    GROUP_CONCAT(DISTINCT sd.item_name) AS saved_dishes,
    MAX(l.latest_known_close_time) AS latest_known_close_time
FROM restaurants r
LEFT JOIN restaurant_tags rt ON rt.restaurant_id = r.id
LEFT JOIN tags t ON t.id = rt.tag_id
LEFT JOIN saved_dishes sd ON sd.restaurant_id = r.id
LEFT JOIN locations l ON l.restaurant_id = r.id
GROUP BY r.id;
