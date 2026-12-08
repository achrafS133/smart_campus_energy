import psycopg2

c = psycopg2.connect(host="localhost", port=5433, dbname="smartcampus", user="campus", password="campus")
cur = c.cursor()

print("--- avg/total kW + anomalies per building ---")
cur.execute(
    "SELECT b.building_name, ROUND(AVG(f.power_kw)::numeric,2) AS avg_kw, "
    "ROUND(SUM(f.power_kw)::numeric,0) AS total_kwh, "
    "SUM(CASE WHEN f.is_anomaly THEN 1 ELSE 0 END) AS anomalies "
    "FROM fact_readings f JOIN dim_building b USING(building_id) "
    "GROUP BY b.building_name ORDER BY avg_kw DESC"
)
for r in cur.fetchall():
    print("  ", r)

print("--- monthly avg kW (2016) ---")
cur.execute(
    "SELECT d.month_name, ROUND(AVG(f.power_kw)::numeric,2) "
    "FROM fact_readings f JOIN dim_date d USING(date_key) "
    "WHERE d.year=2016 GROUP BY d.month, d.month_name ORDER BY d.month"
)
for r in cur.fetchall():
    print("  ", r)

cur.execute("SELECT COUNT(*), MIN(event_ts), MAX(event_ts) FROM fact_readings")
print("rows / range:", cur.fetchone())
print("tables:")
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY 1")
print("  ", [r[0] for r in cur.fetchall()])
c.close()
