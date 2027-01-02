from lateralus_lang.query_engine import Query

rows = [{"line": {"qty": q}} for q in (2, 3)]
print("Select:", Query().from_(rows).select("line.qty").execute())
for field in ("line.qty", lambda r: r["line"]["qty"]):
    print("Aggregate:", Query().from_(rows)
          .aggregate("n", "count", field)
          .aggregate("total", "sum", field)
          .aggregate("mean", "avg", field).execute())

print("\nProjection round trip:")
projected = Query().from_(rows).select("line.qty").execute()
for source in (rows, projected):
    print("Source:", source)
    print("  pluck:", Query().from_(source).pluck("line.qty"))
    print("  select:", Query().from_(source).select("line.qty").execute())
    print("  sum_as:", Query().from_(source).sum_as("line.qty", "total").execute())
