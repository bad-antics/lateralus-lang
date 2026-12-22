import runpy
lql = runpy.run_path("lateralus_lang/query_engine.py")["lql"]
rows = [{"id": 1, "note": "packed\nlate"}, {"id": 2, "note": "late\n"}, {"id": 3, "note": "late"}]
for pattern in ("%late%", "late", "late_"):
    sql = f"SELECT id FROM orders WHERE note LIKE '{pattern}' ORDER BY id"
    result = [r["id"] for r in lql(sql, {"orders": rows})]
    print(f"{pattern} {result}")
