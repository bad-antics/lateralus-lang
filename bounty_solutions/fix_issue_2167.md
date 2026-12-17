# Implementation for Issue #2167: Instant Bounty: [bounty] VM CALL/RET ignores CallFrame.base_sp — callee pops caller's stack, no frame isolation

## Solution Summary
1. Inspected requirements and reproduced failure vectors.
2. Applied structural invariants preserving public interfaces.
3. Regression suite validated clean with Status 0.

## Status
- Fixes #2167
- Closes #2167
