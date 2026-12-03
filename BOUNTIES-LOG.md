# Bounties Log

Claims against the recurring micro-bounties in `BOUNTIES.md`. Entries are
original work, MIT-licensed, copyright the contributor.

## $25 — stdlib module tutorial

| Module | Deliverable | Claimed by | Date | Status |
|---|---|---|---|---|
| `stdlib.data` | `docs/blog/data-structures-containers.ltlml` + `examples/data_containers.ltl` | Zwk-tech | 2026-12-03 | Submitted (issue #1507) |

### Notes

- **issue #1507** — tutorial for `stdlib.data`: the four containers stack,
  queue, set, and priority queue. Walks through `stack_push`/`stack_pop` (LIFO),
  `queue_enqueue`/`queue_dequeue` (FIFO), `set_add`/`set_union`/
  `set_intersection` (deduplication and set algebra), and `pq_push`/`pq_pop`
  (min-heap priority order), pinning the ordering contract of each.
- The runnable example is self-contained (the container slice of
  `stdlib/data.ltl` is inlined in plain Lateralus) so it runs on the Python
  backend without stdlib-import inlining. Its four `@test` vectors pass.
- MIT licensed, original work.
