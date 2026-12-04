# RFC 6238 TOTP and RFC 4226 HOTP: Time-Based One-Time Passwords in Lateralus

## 1. Introduction

Two-factor authentication (2FA) via time-based one-time passwords (TOTP) is the
second most widely deployed second factor after SMS — and for good reason: it
requires no network round-trip, no SMS gateway, and no per-login server state.
Google Authenticator, Authy, 1Password, and every major password manager
implement the same two RFCs:

- **RFC 4226** — *HOTP: An HMAC-Based One-Time Password Algorithm* (the
  counter-based primitive)
- **RFC 6238** — *TOTP: Time-Based One-Time Passwords* (HOTP keyed by time)

Lateralus ships both in `stdlib/totp.ltl`, alongside `otpauth://` provisioning
URI generation and constant-time verification with clock-drift tolerance.

---

## 2. How HOTP Works (RFC 4226)

HOTP turns a shared secret and a moving counter into a short numeric code:

$$\text{HOTP}(K, C) = \text{Truncate}\big(\text{HMAC}(K, C)\big) \bmod 10^{\text{digits}}$$

The pipeline has four stages:

1. **Counter encoding** — the 64-bit counter $C$ is serialized big-endian into
   an 8-byte message.
2. **HMAC** — `HMAC(secret, counter_bytes)` produces a digest (SHA-1 by
   default; SHA-256 and SHA-512 are also permitted).
3. **Dynamic truncation** — the last nibble of the digest selects a 4-byte
   window; its high bit is masked off, yielding a 31-bit integer. This is what
   makes the output uniformly distributed regardless of digest length.
4. **Decimal reduction** — the 31-bit value modulo $10^{\text{digits}}$ is
   zero-padded to `digits` characters (6 or 8 are conventional).

Because the counter only moves when the user explicitly asks for a new code,
HOTP alone is vulnerable to replay — which is exactly the gap TOTP closes.

---

## 3. How TOTP Works (RFC 6238)

TOTP is HOTP with the counter derived from wall-clock time:

$$C = \left\lfloor \frac{T - T_0}{X} \right\rfloor$$

where $T$ is the current Unix time, $T_0$ is the Unix epoch (0), and $X$ is the
timestep — **30 seconds** in every mainstream deployment.

Consequences worth internalizing:

- **No server state.** Both sides compute the same counter independently.
- **Codes expire automatically.** A code is valid only while
  $\lfloor T/X \rfloor$ lands on the issuing counter.
- **Clock skew is real.** Phones drift, NTP fails, users travel across time
  zones. Verification therefore accepts a window of `±drift` steps — almost
  always `drift = 1`, i.e. ±30 s of tolerance.

### Security notes

- The shared secret **is** the second factor. It must never be transmitted
  after provisioning; `random_secret()` produces a fresh 160-bit (20-byte)
  secret per enrollment.
- Verification must use a **constant-time comparison** — `stdlib/totp.ltl`
  routes through `crypto.ct_eq` for exactly this reason. A naive `==` on
  codes leaks timing information an attacker can exploit to recover a valid
  code one digit at a time.
- TOTP is phishable (a proxy can relay the code in real time). It raises the
  bar against credential stuffing and passive theft; it is not a substitute
  for WebAuthn/FIDO2 where available.

---

## 4. The `stdlib/totp.ltl` API

| Function | Signature | Description |
| :--- | :--- | :--- |
| `hotp` | `(secret: list, counter: int, digits: int, algo: str) -> str` | RFC 4226 HOTP; `algo` ∈ `"sha1"`, `"sha256"`, `"sha512"`. |
| `totp` | `(secret: list, at: int, step_s: int, digits: int, algo: str) -> str` | RFC 6238 TOTP; `at < 0` uses current time. |
| `verify` | `(secret, code, at, step_s, digits, drift, algo) -> bool` | Constant-time check across `±drift` steps. |
| `otpauth_uri` | `(account, secret, issuer, digits, step_s, algo) -> str` | `otpauth://totp/` provisioning URI for QR enrollment. |
| `random_secret` | `() -> list` | Fresh 160-bit secret (20 bytes). |

Secrets are raw byte lists — in practice produced by `bytes_of("...")` for
ASCII test secrets or `random_secret()` / base32 decode in production.

---

## 5. Pinned Test Vectors

The test suite `tests/stdlib_totp_tutorial.ltl` pins vectors straight from
the RFCs, so any regression in truncation, endianness, or zero-padding is
caught immediately.

### RFC 4226 Appendix D — HOTP, SHA-1, 6 digits

Secret: ASCII `"12345678901234567890"`

| Counter | Code |
| :--- | :--- |
| 0 | `755224` |
| 1 | `287082` |
| 2 | `359152` |
| 5 | `254676` |
| 9 | `520489` |

### RFC 6238 Appendix B — TOTP, 8 digits, 30 s step

| Unix time T | counter | SHA-1 | SHA-256 | SHA-512 |
| :--- | :--- | :--- | :--- | :--- |
| 59 | 1 | `94287082` | `46119246` | `90693936` |
| 1111111109 | 37037036 | `07081804` | `68084774` | `25091201` |
| 1111111111 | 37037037 | `14050471` | `67062674` | `99943326` |
| 1234567890 | 41152263 | `89005924` | `91819424` | `93441116` |
| 2000000000 | 66666666 | `69279037` | `90698825` | `38618901` |
| 20000000000 | 666666666 | `65353130` | `77737706` | `47863826` |

Note the different secrets per algorithm in RFC 6238: SHA-1 uses the 20-byte
ASCII secret above, SHA-256 uses `"12345678901234567890123456789012"` (32
bytes), and SHA-512 uses the 64-byte variant. The test file encodes all three.

---

## 6. Running the Example

`examples/totp_tutorial.ltl` walks the full lifecycle: pinned HOTP vectors,
a TOTP code at a known instant, drift-tolerant verification (accept within
±1 step, reject a forged code), provisioning URI generation, and fresh
secret generation:

```shell
$ python -m lateralus_lang check examples/totp_tutorial.ltl
✓ examples/totp_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_totp_tutorial.ltl
✓ tests/stdlib_totp_tutorial.ltl: OK
```

---

## 7. Going Further

- Pair `totp_verify` with a replay cache (remember the last accepted counter
  per account) if you issue codes faster than one per timestep.
- For higher-assurance flows prefer `stdlib/webauthn.ltl` — phishing-resistant
  by construction.
- Rate-limit verification attempts; TOTP's 10⁶–10⁸ code space is small enough
  that unthrottled guessing is a real threat.
