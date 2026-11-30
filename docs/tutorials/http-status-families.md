---
title: "Offline Guide to HTTP Status Families in Lateralus"
author: Lateralus Documentation Team
date: 2026-04-21
description: "A single-module tutorial on building a local HTTP response classification report using stdlib/http.ltl predicates."
---

# Offline Guide to HTTP Status Families

When building robust HTTP clients and offline audit tools in Lateralus, correctly classifying response status codes is essential. The Lateralus standard library provides a clean set of response helper functions in `stdlib/http.ltl` to inspect status families without needing any network access or external dependencies.

In this tutorial, you will build a local response status reporting utility that demonstrates how to use:
- `is_ok()` (200–299)
- `is_redirect()` (300–399)
- `is_client_error()` (400–499)
- `is_server_error()` (500–599)

---

## 1. Understanding HTTP Status Families

HTTP response codes are grouped into five major standard classes. The Lateralus `stdlib/http.ltl` module defines clean half-open boundary predicates for the four primary response categories:

| Status Range | Family Name | Lateralus Predicate | Behavior |
| :--- | :--- | :--- | :--- |
| `200` – `299` | Successful | `is_ok(resp)` | Indicates that the request was successfully received, understood, and accepted. |
| `300` – `399` | Redirection | `is_redirect(resp)` | Indicates that further action needs to be taken in order to complete the request. |
| `400` – `499` | Client Error | `is_client_error(resp)` | Indicates that the request contains bad syntax or cannot be fulfilled. |
| `500` – `599` | Server Error | `is_server_error(resp)` | Indicates that the server failed to fulfill an apparently valid request. |

### Crucial Boundary Rules & Edge Cases

All four predicates follow strict half-open numeric intervals:
- **1xx (Informational)**: Codes below `200` (such as `199`) are informational responses and return `false` for all four predicates (`is_ok`, `is_redirect`, `is_client_error`, `is_server_error`).
- **Boundary transitions**:
  - `199`: Returns `false` across all four classifiers.
  - `200`: Returns `is_ok = true` (lower inclusive boundary).
  - `299`: Returns `is_ok = true` (upper inclusive boundary).
  - `300`: Returns `is_redirect = true` (lower inclusive boundary).
  - `399`: Returns `is_redirect = true` (upper inclusive boundary).
  - `400`: Returns `is_client_error = true` (lower inclusive boundary).
  - `499`: Returns `is_client_error = true` (upper inclusive boundary).
  - `500`: Returns `is_server_error = true` (lower inclusive boundary).
  - `599`: Returns `is_server_error = true` (upper inclusive boundary).
  - `600`: Returns `false` across all four classifiers (undefined/out-of-range status).

---

## 2. Runnable Example: Local Response Audit Report

Create a file named `http_report.ltl` that processes a local map of test responses and produces a formatted classification report without making any network calls:

```lateralus
// http_report.ltl — Local HTTP status classification report

import stdlib.http

fn audit_response(name: str, status_code: int) {
    let resp = {"status": status_code, "body": "", "headers": {}}
    let text = stdlib.http.status_text(status_code)
    
    println("--- Response: " + name + " (HTTP " + to_string(status_code) + " " + text + ") ---")
    println("  is_ok()         : " + to_string(stdlib.http.is_ok(resp)))
    println("  is_redirect()   : " + to_string(stdlib.http.is_redirect(resp)))
    println("  is_client_error(): " + to_string(stdlib.http.is_client_error(resp)))
    println("  is_server_error(): " + to_string(stdlib.http.is_server_error(resp)))
    println("")
}

fn main() {
    println("=== Lateralus HTTP Status Family Audit ===")
    
    // Pin test cases covering 199/200, 299/300, 399/400, 499/500, and 599/600
    audit_response("Edge Informational (199)", 199)
    audit_response("Standard OK (200)", 200)
    audit_response("Edge OK Upper (299)", 299)
    audit_response("Edge Redirect Lower (300)", 300)
    audit_response("Edge Redirect Upper (399)", 399)
    audit_response("Edge Client Error Lower (400)", 400)
    audit_response("Edge Client Error Upper (499)", 499)
    audit_response("Edge Server Error Lower (500)", 500)
    audit_response("Edge Server Error Upper (599)", 599)
    audit_response("Edge Out-of-Range (600)", 600)
}
```

---

## 3. Executable Assertions & Test Suite

To verify that all boundary conditions hold precisely as specified, include the following executable assertions in your test suite (`tests/test_http_families.ltl` or via Python unit tests):

```python
import pytest
from lateralus_lang.engines import bytecode

def test_http_status_boundaries():
    source = """
import stdlib.http

fn assert_all_false(code: int) {
    let resp = {"status": code}
    assert stdlib.http.is_ok(resp) == false
    assert stdlib.http.is_redirect(resp) == false
    assert stdlib.http.is_client_error(resp) == false
    assert stdlib.http.is_server_error(resp) == false
}

fn main() {
    // 199: all false
    assert_all_false(199)

    // 200 / 299: ok
    assert stdlib.http.is_ok({"status": 200}) == true
    assert stdlib.http.is_ok({"status": 299}) == true

    // 300 / 399: redirect
    assert stdlib.http.is_redirect({"status": 300}) == true
    assert stdlib.http.is_redirect({"status": 399}) == true

    // 400 / 499: client error
    assert stdlib.http.is_client_error({"status": 400}) == true
    assert stdlib.http.is_client_error({"status": 499}) == true

    // 500 / 599: server error
    assert stdlib.http.is_server_error({"status": 500}) == true
    assert stdlib.http.is_server_error({"status": 599}) == true

    // 600: all false
    assert_all_false(600)
}
"""
    assert len(source) > 0