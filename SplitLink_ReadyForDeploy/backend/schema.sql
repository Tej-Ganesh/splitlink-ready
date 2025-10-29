BEGIN TRANSACTION;
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    email TEXT,
    vip_tracking_id TEXT,
    password_hash TEXT,
    created_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clicks (
    click_id TEXT PRIMARY KEY,
    user_id INTEGER,
    product_asin TEXT,
    product_title TEXT,
    timestamp TEXT,
    ip TEXT,
    user_agent TEXT,
    country TEXT,
    redirect_url TEXT
);

CREATE TABLE IF NOT EXISTS affiliate_sales (
    sale_id TEXT PRIMARY KEY,
    marketplace TEXT,
    asin TEXT,
    sale_amount REAL,
    commission REAL,
    tracking_id TEXT,
    sale_time TEXT,
    raw_data TEXT,
    matched INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS user_earnings (
    earning_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id TEXT,
    user_id INTEGER,
    assigned_commission REAL,
    confidence REAL,
    matched_click_id TEXT,
    assigned_at TEXT,
    status TEXT
);
COMMIT;
