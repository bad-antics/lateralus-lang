# Tutorial: Choosing a Scan Tier with `grugbot.scanner`

When building secure, production-grade pipelines in Lateralus, choosing the appropriate security and performance scan tier is critical. The `grugbot.scanner` module provides a flexible, tiered scanning architecture that lets you balance analysis thoroughness against build time.

In this tutorial, we will explore the available scan tiers in `grugbot.scanner`, understand how they work under the hood, and see how to integrate them idiomatically using Lateralus pipeline operators (`|>`).

---

## 1. Overview of Scan Tiers

`grugbot.scanner` defines three distinct scan tiers via the `ScanTier` enum:

1. **`ScanTier::Fast`**
   * **Target:** Pre-commit hooks, rapid local feedback loops, and continuous integration (CI) PR checks.
   * **Behavior:** Performs static checks, lightweight linting, and basic signature verification. Skips expensive taint analysis and deep symbolic execution.
   * **Performance:** Sub-second execution for medium-sized source trees.

2. **`ScanTier::Balanced`** (Default)
   * **Target:** Standard pull request pipelines and staging builds.
   * **Behavior:** Combines pattern matching, dependency vulnerability lookups, basic dataflow analysis, and structural sanity checks.
   * **Performance:** Typically completes in a few seconds; catches 90% of common security anti-patterns without developer friction.

3. **`ScanTier::Exhaustive`**
   * **Target:** Release candidates, production deployment pipelines, and high-assurance audited builds.
   * **Behavior:** Enables full inter-procedural taint analysis, complex region-safety verification checks, aggressive symbolic execution, and exhaustive dependency graph audits.
   * **Performance:** Can be resource-intensive and take minutes, but guarantees maximum security compliance.

---

## 2. Basic Usage in a Pipeline

Because Lateralus is pipeline-native, integrating `grugbot.scanner` into your project workflow is as simple as piping your source directory or AST into the scanner function.

Here is an example of running a **Balanced** scan on a project path:

```lateralus
use grugbot::scanner::{ScanConfig, ScanTier, run_scan};

fn main() -> Result<(), ScanError> {
    let config = ScanConfig::default()
        .tier(ScanTier::Balanced)
        .fail_on_severity(Severity::High);

    "./src"
        |> load_source_tree
        |> run_scan(config)
        |> handle_scan_results()
}
```

---

## 3. Step-by-Step Guide: Selecting the Right Tier

### Step 1: Configuring Fast Scans for Local Development
If you want to run quick sanity checks while iterating locally, configure the tier explicitly to `ScanTier::Fast`:

```lateralus
fn quick_check() {
    let fast_config = ScanConfig::new()
        .tier(ScanTier::Fast)
        .report_format(ReportFormat::Terminal);

    get_staged_files()
        |> run_scan(fast_config)
        |> assert!(|res| res.passed())
}
```

### Step 2: Enforcing Exhaustive Scans for Releases
When preparing a production release artifact, escalate the tier to `ScanTier::Exhaustive` and enforce strict zero-tolerance policies on warnings:

```lateralus
fn audit_release_candidate() -> Result<Report, AuditError> {
    let strict_config = ScanConfig::new()
        .tier(ScanTier::Exhaustive)
        .fail_on_severity(Severity::Low)
        .strict_regions(true);

    "./"
        |> load_workspace
        |?> run_scan(strict_config)
        |> generate_signed_audit_report()
}
```

---

## 4. Summary & Best Practices

* **Use `ScanTier::Fast`** in local git hooks and rapid feedback workflows to keep developer velocity high.
* **Use `ScanTier::Balanced`** for day-to-day CI checks and pull request validation.
* **Use `ScanTier::Exhaustive`** in scheduled nightly security pipelines and release tag builds.
* Leverage Lateralus's pipe operator (`|>`) to cleanly chain configuration, scanning, and error handling without cluttering your business logic.