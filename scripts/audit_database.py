import sqlite3

conn = sqlite3.connect('backend/network_monitoring.db')
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print(f"Total tables: {len(tables)}")
for t in tables:
    c.execute(f"SELECT COUNT(*) FROM [{t}]")
    count = c.fetchone()[0]
    print(f"  {t}: {count} rows")
