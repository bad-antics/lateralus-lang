"""
lateralus_lang/codegen/wasm_binary.py
LATERALUS WasmModule → .wasm binary encoder

Encodes the structural subset produced by codegen/wasm.py into a valid
WebAssembly binary module so the playground can call

    WebAssembly.instantiate(bytes, hostImports)

directly — no wat2wasm step, no server round-trip.

Supported: type/import/function/memory/global/export/code/data sections,
the numeric instruction subset emitted by WasmCompiler (const, local/global
get/set/tee, call, i32/i64/f64 arithmetic & comparison, convert, return),
plus string constants as active data segments (i32 pointer convention).

v1.0
"""

from __future__ import annotations

import struct
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from .wasm import WasmModule, WasmFunction

# ── LEB128 ──────────────────────────────────────────────────────────────────


def uleb128(n: int) -> bytes:
    """Unsigned LEB128."""
    if n < 0:
        raise ValueError("uleb128 of negative")
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def sleb128(n: int) -> bytes:
    """Signed LEB128."""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if (n == 0 and not (b & 0x40)) or (n == -1 and (b & 0x40)):
            out.append(b)
            return bytes(out)
        out.append(b | 0x80)


def wasm_name(s: str) -> bytes:
    data = s.encode("utf-8")
    return uleb128(len(data)) + data


def section(sec_id: int, payload: bytes) -> bytes:
    return bytes([sec_id]) + uleb128(len(payload)) + payload


def vec(items: list[bytes]) -> bytes:
    return uleb128(len(items)) + b"".join(items)


# ── value types ─────────────────────────────────────────────────────────────

VALTYPE = {
    "i32": 0x7F,
    "i64": 0x7E,
    "f32": 0x7D,
    "f64": 0x7C,
}


def _valtype(t: str) -> bytes:
    if t not in VALTYPE:
        raise ValueError(f"unsupported wasm value type {t!r}")
    return bytes([VALTYPE[t]])


# ── opcodes (numeric subset) ────────────────────────────────────────────────

OPCODES: dict[str, int] = {
    # control
    "unreachable": 0x00,
    "nop": 0x01,
    "return": 0x0F,
    "drop": 0x1A,
    # locals / globals
    # (local.get/set/tee, global.get/set handled by prefix + index)
    # i32 comparisons
    "i32.eqz": 0x45,
    "i32.eq": 0x46,
    "i32.ne": 0x47,
    "i32.lt_s": 0x48,
    "i32.lt_u": 0x49,
    "i32.gt_s": 0x4A,
    "i32.gt_u": 0x4B,
    "i32.le_s": 0x4C,
    "i32.le_u": 0x4D,
    "i32.ge_s": 0x4E,
    "i32.ge_u": 0x4F,
    # i64 comparisons
    "i64.eqz": 0x50,
    "i64.eq": 0x51,
    "i64.ne": 0x52,
    "i64.lt_s": 0x53,
    "i64.lt_u": 0x54,
    "i64.gt_s": 0x55,
    "i64.gt_u": 0x56,
    "i64.le_s": 0x57,
    "i64.le_u": 0x58,
    "i64.ge_s": 0x59,
    "i64.ge_u": 0x5A,
    # f64 comparisons
    "f64.eq": 0x61,
    "f64.ne": 0x62,
    "f64.lt": 0x63,
    "f64.gt": 0x64,
    "f64.le": 0x65,
    "f64.ge": 0x66,
    # i32 arithmetic
    "i32.add": 0x6A,
    "i32.sub": 0x6B,
    "i32.mul": 0x6C,
    "i32.div_s": 0x6D,
    "i32.div_u": 0x6E,
    "i32.rem_s": 0x6F,
    "i32.rem_u": 0x70,
    "i32.and": 0x71,
    "i32.or": 0x72,
    "i32.xor": 0x73,
    "i32.shl": 0x74,
    "i32.shr_s": 0x75,
    "i32.shr_u": 0x76,
    # i64 arithmetic
    "i64.clz": 0x79,
    "i64.ctz": 0x7A,
    "i64.popcnt": 0x7B,
    "i64.add": 0x7C,
    "i64.sub": 0x7D,
    "i64.mul": 0x7E,
    "i64.div_s": 0x7F,
    "i64.div_u": 0x80,
    "i64.rem_s": 0x81,
    "i64.rem_u": 0x82,
    "i64.and": 0x83,
    "i64.or": 0x84,
    "i64.xor": 0x85,
    "i64.shl": 0x86,
    "i64.shr_s": 0x87,
    "i64.shr_u": 0x88,
    # f64 arithmetic
    "f64.abs": 0x99,
    "f64.neg": 0x9A,
    "f64.ceil": 0x9B,
    "f64.floor": 0x9C,
    "f64.trunc": 0x9D,
    "f64.nearest": 0x9E,
    "f64.sqrt": 0x9F,
    "f64.add": 0xA0,
    "f64.sub": 0xA1,
    "f64.mul": 0xA2,
    "f64.div": 0xA3,
    "f64.min": 0xA4,
    "f64.max": 0xA5,
    "f64.copysign": 0xA6,
    # conversions
    "i32.wrap_i64": 0xA7,
    "i64.extend_i32_s": 0xAC,
    "i64.extend_i32_u": 0xAD,
    "f64.convert_i32_s": 0xB7,
    "f64.convert_i32_u": 0xB8,
    "f64.convert_i64_s": 0xB9,
    "f64.convert_i64_u": 0xBA,
    "i32.trunc_f64_s": 0xAA,
    "i64.trunc_f64_s": 0xB0,
    "i64.trunc_f64_u": 0xB1,
}

# memory load/store with default align/offset immediates
_MEMARG = {
    "i32.load":    (0x28, 2), "i64.load":    (0x29, 3),
    "f32.load":    (0x2A, 2), "f64.load":    (0x2B, 3),
    "i32.store":   (0x36, 2), "i64.store":   (0x37, 3),
    "f32.store":   (0x38, 2), "f64.store":   (0x39, 3),
    "i32.store8":  (0x3A, 0), "i32.store16": (0x3B, 1),
    "i64.store8":  (0x3C, 0), "i64.store16": (0x3D, 1),
    "i64.store32": (0x3E, 2),
}

_LOCAL_GET, _LOCAL_SET, _LOCAL_TEE = 0x20, 0x21, 0x22
_GLOBAL_GET, _GLOBAL_SET = 0x23, 0x24
_CALL = 0x10
_I32_CONST, _I64_CONST, _F32_CONST, _F64_CONST = 0x41, 0x42, 0x43, 0x44


def _index_after(prefix: str, instr: str, op: str) -> int:
    rest = instr[len(prefix):].strip()
    if rest.startswith("$"):
        rest = rest[1:]
    if not rest.isdigit():
        raise ValueError(f"bad index in {op} instruction: {instr!r}")
    return int(rest)


def encode_instructions(
    body: list[str],
    local_index: dict[str, int],
    func_index: dict[str, int],
    global_index: dict[str, int],
) -> bytes:
    """Encode a flat list of WAT instruction strings to wasm bytes."""
    out = bytearray()
    for raw in body:
        instr = raw.strip()
        if not instr or instr.startswith(";;"):
            continue

        if instr.startswith("i32.const "):
            out.append(_I32_CONST)
            out += sleb128(int(float(instr.split()[1])))
        elif instr.startswith("i64.const "):
            out.append(_I64_CONST)
            out += sleb128(int(float(instr.split()[1])))
        elif instr.startswith("f32.const "):
            out.append(_F32_CONST)
            out += struct.pack("<f", float(instr.split()[1]))
        elif instr.startswith("f64.const "):
            out.append(_F64_CONST)
            out += struct.pack("<d", float(instr.split()[1]))
        elif instr.startswith("local.get "):
            out.append(_LOCAL_GET)
            out += uleb128(_local_idx(instr, local_index))
        elif instr.startswith("local.set "):
            out.append(_LOCAL_SET)
            out += uleb128(_local_idx(instr, local_index))
        elif instr.startswith("local.tee "):
            out.append(_LOCAL_TEE)
            out += uleb128(_local_idx(instr, local_index))
        elif instr.startswith("global.get "):
            out.append(_GLOBAL_GET)
            out += uleb128(_named_idx(instr, "global.get", global_index))
        elif instr.startswith("global.set "):
            out.append(_GLOBAL_SET)
            out += uleb128(_named_idx(instr, "global.set", global_index))
        elif instr.startswith("call "):
            out.append(_CALL)
            out += uleb128(_named_idx(instr, "call", func_index))
        elif instr in _MEMARG:
            opcode, align = _MEMARG[instr]
            out.append(opcode)
            out += uleb128(align)   # align
            out += uleb128(0)       # offset
        elif instr in OPCODES:
            out.append(OPCODES[instr])
        else:
            raise ValueError(f"unsupported wasm instruction: {instr!r}")
    return bytes(out)


def _local_idx(instr: str, local_index: dict[str, int]) -> int:
    name = instr.split(None, 1)[1].strip()
    if name.startswith("$"):
        name = name[1:]
    if name not in local_index:
        raise ValueError(f"unknown local {name!r} in {instr!r}")
    return local_index[name]


def _named_idx(instr: str, kind: str, index: dict[str, int]) -> int:
    name = instr.split(None, 1)[1].strip()
    if name.startswith("$"):
        name = name[1:]
    if name not in index:
        raise ValueError(f"unknown {kind} target {name!r}")
    return index[name]


# ── module encoder ──────────────────────────────────────────────────────────


def encode_module(mod: "WasmModule") -> bytes:
    """Encode a WasmModule into .wasm binary bytes."""
    funcs: list["WasmFunction"] = mod._functions
    imports = [f for f in funcs if f.imported]
    defined = [f for f in funcs if not f.imported]

    # Function index space: imports first, in list order (imports were
    # insert(0)'d so they already sit at the front of mod._functions).
    func_index = {f.name: i for i, f in enumerate(funcs)}
    global_index = {g.name: i for i, g in enumerate(mod._globals)}

    # ── Type section: unique functors, first-seen order ──
    type_ids: dict[tuple, int] = {}
    type_list: list[tuple] = []

    def type_of(fn) -> tuple:
        key = (tuple(t for _, t in fn.params), fn.result_type or "")
        if key not in type_ids:
            type_ids[key] = len(type_list)
            type_list.append(key)
        return key

    for fn in imports + defined:
        type_of(fn)

    type_payload = bytearray(uleb128(len(type_list)))
    for params, result in type_list:
        type_payload.append(0x60)
        type_payload += vec([_valtype(t) for t in params])
        type_payload += vec([_valtype(result)] if result else [])
    out = bytearray(b"\x00asm\x01\x00\x00\x00")
    out += section(1, bytes(type_payload))

    # ── Import section ──
    if imports:
        entries = []
        for fn in imports:
            entries.append(
                wasm_name(fn.import_module)
                + wasm_name(fn.import_name)
                + b"\x00"
                + uleb128(type_ids[type_of(fn)])
            )
        out += section(2, vec(entries))

    # ── Function section ──
    if defined:
        out += section(3, vec([uleb128(type_ids[type_of(f)]) for f in defined]))

    # ── Memory section ── (vec of limits: count + limits)
    if mod._memory is not None:
        mem = mod._memory
        if mem.max_pages is not None:
            limits = b"\x01" + uleb128(mem.min_pages) + uleb128(mem.max_pages)
        else:
            limits = b"\x00" + uleb128(mem.min_pages)
        payload = uleb128(1) + limits  # one memory
        out += section(5, payload)

    # ── Global section ──
    if mod._globals:
        entries = []
        for g in mod._globals:
            mut = b"\x01" if g.mutable else b"\x00"
            init = g.init_value
            if g.wasm_type == "f64":
                init_expr = bytes([_F64_CONST]) + struct.pack("<d", float(init))
            elif g.wasm_type == "f32":
                init_expr = bytes([_F32_CONST]) + struct.pack("<f", float(init))
            elif g.wasm_type == "i32":
                init_expr = bytes([_I32_CONST]) + sleb128(int(init))
            else:
                init_expr = bytes([_I64_CONST]) + sleb128(int(init))
            entries.append(_valtype(g.wasm_type) + mut + init_expr + b"\x0b")
        out += section(6, vec(entries))

    # ── Export section ──
    exports: list[bytes] = []
    for i, fn in enumerate(defined):
        if fn.exported:
            # export index space counts imports too
            idx = func_index[fn.name]
            exports.append(wasm_name(fn.name) + b"\x00" + uleb128(idx))
    if mod._memory is not None and mod._memory.exported:
        exports.append(wasm_name("memory") + b"\x02" + uleb128(0))
    if exports:
        out += section(7, vec(exports))

    # ── Code section ──
    if defined:
        bodies: list[bytes] = []
        for fn in defined:
            # local index space: params then locals
            local_index: dict[str, int] = {}
            for i, (pname, _) in enumerate(fn.params):
                local_index[pname] = i
            for i, loc in enumerate(fn.locals):
                local_index[loc.name] = len(fn.params) + i

            # group consecutive locals of same type into runs
            local_runs: list[tuple[int, int]] = []  # (count, typeidx)
            for loc in fn.locals:
                vt = VALTYPE[loc.wasm_type]
                if local_runs and local_runs[-1][1] == vt:
                    local_runs[-1] = (local_runs[-1][0] + 1, vt)
                else:
                    local_runs.append((1, vt))

            code = bytearray()
            code += vec([uleb128(c) + bytes([t]) for c, t in local_runs])
            code += encode_instructions(fn.body, local_index, func_index, global_index)
            code += b"\x0b"  # end
            bodies.append(uleb128(len(code)) + bytes(code))
        out += section(10, vec(bodies))

    # ── Data section (string constants → i32 pointers) ──
    if mod._data_segments:
        entries = []
        for offset, data in mod._data_segments:
            # active segment, memidx 0: 0x00, offset expr, bytes
            offset_expr = bytes([_I32_CONST]) + sleb128(offset) + b"\x0b"
            entries.append(b"\x00" + offset_expr + uleb128(len(data)) + data)
        out += section(11, vec(entries))

    return bytes(out)


def save_wasm(mod: "WasmModule", path: str) -> int:
    """Encode and write a .wasm file; returns byte length."""
    data = encode_module(mod)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


__all__ = ["encode_module", "save_wasm", "uleb128", "sleb128", "OPCODES"]
