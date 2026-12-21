from lateralus_lang.query_engine import Query


def test_like_distinguishes_falsy_values_from_missing_fields():
    rows = [{"v": 0}, {"v": False}, {"v": ""}, {"v": None}, {}]
    assert Query().from_(rows).where("v LIKE '0'").execute() == rows[:1]
    assert Query().from_(rows).where("v LIKE 'false'").execute() == rows[1:2]
    assert Query().from_(rows).where("v LIKE '%'").execute() == rows[:3]
