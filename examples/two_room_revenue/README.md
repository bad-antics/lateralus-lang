# Booking revenue with two rooms

Two identical rooms share a list of appointment requests. Each accepted request earns its fee once and occupies one room from its start up to, but excluding, its end. A room can accept a new appointment at the exact end of the last one.

The input starts with a request count (0 to 1024), followed by that many triples of start, end and fee, in nondecreasing start order. Use whitespace-separated unsigned decimal integers up to one billion and a start strictly before the end. Both programs print the maximum total fee. For example, the best choice below earns 24 by accepting the second and third requests.

```text
3
1 3 8
1 3 9
1 3 15
```

## Run from the repository root

```sh
example=examples/two_room_revenue
python3 -m lateralus_lang c "$example/scheduler.ltl" -o /tmp/two_room_revenue.c
cc -std=gnu99 -O2 /tmp/two_room_revenue.c -o /tmp/two_room_revenue
printf '3\n1 3 8\n1 3 9\n1 3 15\n' | /tmp/two_room_revenue
python3 "$example/verify.py" /tmp/two_room_revenue --bench
```

## Recurrence

`best[i][j]`, with `i <= j`, is the largest fee still available when the earliest request each room could accept is respectively `i` and `j`. Index `n` means no request is left. Consider request `i`. Either decision consumes this request, even if both rooms were free, so the other room's next index becomes `max(j, i + 1)`.

- Skip the request and advance the first room to `i + 1`.
- Take the fee and advance the first room to the first request starting at or after this one's end. A binary search finds that index once for each request.

Sort the two indices to reuse the same state regardless of which room was first. Both successor indices exceed `i`, so processing rows in reverse order gives the result at `best[0][0]`. Time and space are quadratic in the number of requests. The 1024-request limit bounds the table size. Both versions use the same recurrence and 64-bit revenue is sufficient under these input limits.

## Verification and timing

The verifier enumerates subsets on small inputs and checks occupancy at every selected start time. It compares both CLIs against that oracle, including identical requests, touching endpoints, and totals above 32 bits. It also exercises malformed inputs. For timing, it generates a larger input once per size, alternates process order, discards one warm-up per program, checks every result and reports the median of seven wall-clock runs. Timings include process startup, input parsing and output. Compilation happens beforehand.
