# Tutorial: Catching Overlapping Subtitle Cues with `stdlib.csv`

When working with subtitle timing sheets (such as WebVTT or SRT exports converted to tabular formats), automated pipelines often fail due to two common pitfalls:
1. **Quoted commas in dialogue**: Simple line-by-line string splitting (`line.split(',')`) breaks when dialogue contains commas or newlines wrapped in quotes.
2. **Hidden overlapping cues**: A short cue entirely nested within a longer preceding cue will be missed if your validation logic only compares each row against its immediate predecessor.

In this tutorial, we use Lateralus's standard library CSV module (`stdlib.csv.parse_dict`) to robustly parse a CSV file of subtitle cues sorted by start time, track the maximum end time seen so far, and flag any overlapping intervals while permitting adjacent cues that share exact endpoints.

---

## 1. The Subtitle Dataset (`subtitles.csv`)

Consider the following subtitle timing sheet where columns are defined as `id,start_ms,end_ms,text`. Notice the presence of quoted dialogue containing commas, as well as a nested cue (`sub_03`) that starts and ends within `sub_02`.

```csv
id,start_ms,end_ms,text
sub_01,1000,2500,"Hello, world!"
sub_02,2600,5000,"Welcome to the stream, everyone."
sub_03,3000,4000,"Wait, what was that?"
sub_04,5000,7500,"Let's continue."
sub_05,7600,9000,"End of transmission."
```

### Analysis of Expected Conflicts:
- **`sub_01` (1000–2500)** and **`sub_02` (2600–5000)**: No overlap (gap of 100ms).
- **`sub_02` (2600–5000)** and **`sub_03` (3000–4000)**: **Overlap!** `sub_03` starts before `sub_02` ends, and its end time (4000) is less than `sub_02`'s end time (5000). A simple previous-row check against `sub_02` might fail to catch that `sub_03` violates the timeline if compared incorrectly, but tracking the *maximum end time seen so far* guarantees detection.
- **`sub_04` (5000–7500)** and **`sub_02` (2600–5000)**: `sub_04` starts at `5000`, exactly when `sub_02` ends. This is allowed because contiguous cues meeting at an endpoint are valid.

---

## 2. Runnable Lateralus Implementation

Create a file named `check_subtitles.lat` with the following code. It imports `csv` from the standard library, parses the CSV respecting RFC 4180 quoted fields, converts timestamps to integers, and performs robust overlap detection.

```lateralus
use stdlib::csv
use stdlib::io

fn main() -> Result<(), String> {
    let raw_csv = io::read_file("subtitles.csv") |> try?
    
    // Parse CSV into a list of dictionaries using stdlib.csv.parse_dict
    let rows = csv::parse_dict(raw_csv) |> try?
    
    io::println("Checking subtitle cues for timing overlaps...")
    
    let mut max_end_ms = 0
    let mut active_id = ""
    let mut overlap_count = 0
    
    let mut i = 0
    while i < rows.length() {
        let row = rows[i]
        let current_id = row["id"]
        let start_ms = row["start_ms"].parse_int() |> try?
        let end_ms = row["end_ms"].parse_int() |> try?
        let text = row["text"]
        
        // Validation check:
        // If the current cue starts before the maximum end time of any previous cue,
        // we have an overlap (even if nested). Cues meeting at endpoints (start == max_end_ms) are allowed.
        if start_ms < max_end_ms {
            overlap_count = overlap_count + 1
            io::println("[CONFLICT] Cue '{current_id}' ({start_ms}ms–{end_ms}ms) overlaps with a preceding cue ending at {max_end_ms}ms! Text: \"{text}\"")
        } else {
            io::println("[OK] Cue '{current_id}' ({start_ms}ms–{end_ms}ms) is valid.")
        }
        
        // Track the maximum end time seen so far across all processed rows
        if end_ms > max_end_ms {
            max_end_ms = end_ms
            active_id = current_id
        }
        
        i = i + 1
    }
    
    if overlap_count > 0 {
        io::println("\nFound {overlap_count} overlapping subtitle cue(s).")
        return Error("Subtitle timing validation failed")
    } else {
        io::println("\nAll subtitle cues are valid and non-overlapping.")
        return Ok(())
    }
}
```

---

## 3. Why Tracking Maximum End Time Matters

If you only compare each cue against its immediate predecessor (`rows[i - 1]`), nested timing sheets can easily slip through. By maintaining `max_end_ms` across the entire sorted stream:

1. **Nesting Detection**: `sub_03` (3000–4000) is compared against `max_end_ms = 5000` (established by `sub_02`). Since `3000 < 5000`, the overlap is immediately caught.
2. **Endpoint Adjacency**: `sub_04` starts at `5000`, and `max_end_ms` is `5000`. Since `5000 < 5000` is false, meeting at the exact boundary is correctly permitted.
3. **Safe CSV Parsing**: `stdlib.csv.parse_dict` correctly handles commas and quotes inside dialogue fields like `"Welcome to the stream, everyone."` without corrupting column boundaries.