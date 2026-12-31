# UUIDs in Lateralus

`stdlib/uuid.tl` generates and inspects UUIDs: `uuid4()` for random v4 IDs,
`nil_uuid()` for the all-zero sentinel, `is_valid`/`version` for inspection,
and `compact`/`expand` for dash handling. The compiler ships `uuid4` and
`uuid_ns` as built-in shims.

## The fixed vector

`uuid_ns` derives a stable name-based UUID — same input, same output, every
time, which makes it pinnable:

```lateralus
assert uuid_ns("bounty") == "4d5b951a-ba9e-5712-9969-51e0cec8f97e"
assert len(uuid4()) == 36          //8-4-4-4-12
assert uuid4() != uuid4()          // random each call
```

The name-based vector is pinned in `tests/stdlib_uuid_tutorial.ltl`;
`nil_uuid()` = `"00000000-0000-0000-0000-000000000000"`.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_uuid_tutorial.ltl
python -m lateralus_lang run examples/uuid_tutorial.ltl
```
