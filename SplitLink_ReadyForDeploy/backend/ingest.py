import csv, sqlite3, os, datetime, json
DB = os.environ.get('CLICK_DB','clicks_deploy.db')

def ingest_csv(path):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    with open(path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sale_id = row.get('order_id') or f"gen-{row.get('asin')}-{row.get('order_date')}"
            asin = row.get('asin')
            commission = float(row.get('commission',0) or 0)
            sale_time = row.get('order_date') or row.get('sale_time')
            tracking_id = row.get('tracking_id') or row.get('tag')
            raw = json.dumps(row)
            cur.execute('INSERT OR IGNORE INTO affiliate_sales (sale_id,marketplace,asin,commission,sale_time,tracking_id,raw_data) VALUES (?,?,?,?,?,?,?)',
                        (sale_id, 'simulated', asin, commission, sale_time, tracking_id, raw))
    conn.commit()
    conn.close()

def match_sales(window_hours=72):
    import datetime, sqlite3
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    rows = cur.execute("SELECT * FROM affiliate_sales WHERE matched=0").fetchall()
    for sale in rows:
        asin = sale['asin']
        sale_time = datetime.datetime.fromisoformat(sale['sale_time'])
        if sale['tracking_id']:
            r = cur.execute("SELECT user_id FROM users WHERE vip_tracking_id = ?", (sale['tracking_id'],)).fetchone()
            if r:
                user_id = r[0]
                cur.execute("INSERT INTO user_earnings (sale_id,user_id,assigned_commission,confidence,matched_click_id,assigned_at,status) VALUES (?,?,?,?,?,?,?)",
                            (sale['sale_id'], user_id, sale['commission']*2/3, 1.0, None, datetime.datetime.utcnow().isoformat(), 'confirmed'))
                cur.execute("UPDATE affiliate_sales SET matched=1 WHERE sale_id=?", (sale['sale_id'],))
                conn.commit()
                continue
        start = (sale_time - datetime.timedelta(hours=window_hours)).isoformat()
        end = sale_time.isoformat()
        candidates = cur.execute("SELECT * FROM clicks WHERE product_asin=? AND timestamp BETWEEN ? AND ? ORDER BY timestamp DESC", (asin, start, end)).fetchall()
        if not candidates:
            continue
        best = candidates[0]
        user_id = best[1]
        click_id = best[0]
        confidence = 0.8
        cur.execute("INSERT INTO user_earnings (sale_id,user_id,assigned_commission,confidence,matched_click_id,assigned_at,status) VALUES (?,?,?,?,?,?,?)",
                    (sale['sale_id'], user_id, sale['commission']*2/3, confidence, click_id, datetime.datetime.utcnow().isoformat(), 'estimated'))
        cur.execute("UPDATE affiliate_sales SET matched=1 WHERE sale_id=?", (sale['sale_id'],))
        conn.commit()
    conn.close()

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: python ingest.py sales.csv')
        sys.exit(1)
    ingest_csv(sys.argv[1])
    match_sales()
    print('Ingested and matched sales (best-effort).')
