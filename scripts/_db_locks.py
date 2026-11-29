import os
import psycopg
from dotenv import load_dotenv

load_dotenv(".env")
conn = psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=20)
print("connected")
rows = conn.execute(
    "select locktype, relation::regclass, mode, granted, pid "
    "from pg_locks where not granted"
).fetchall()
print("blocked locks:", rows)
rows = conn.execute(
    "select pid, state, wait_event_type, wait_event, now()-query_start, left(query,80) "
    "from pg_stat_activity where datname='neondb' and pid <> pg_backend_pid()"
).fetchall()
print("activity:", rows)
conn.close()
