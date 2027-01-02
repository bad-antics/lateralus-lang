from lateralus_lang.query_engine import Query

rows = [{"id": "A", "score": 2}, {"id": "B", "score": 9}]

def top(*cols):
    return (Query().from_(rows).order_by_desc("score")
            .select(*cols).limit(1).execute())

print(top("id"))
print(top(lambda r: {"id": r["id"]}))
