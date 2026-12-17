"""
lateralus_lang/vm/vm.py  -  LATERALUS Virtual Machine
===========================================================================
Executes LTasm bytecode objects produced by the assembler.
===========================================================================
"""
from __future__ import annotations

import struct
import sys
import time
from typing import Any, List, Optional

from .assembler import Bytecode
from .opcodes import Op


class VMError(Exception):
    """Raised on runtime execution errors in the VM."""


class VM:
    """Lateralus Virtual Machine."""

    def __init__(self, bc: Bytecode, max_steps: int = 1_000_000):
        self.bc = bc
        self.code = bc.code
        self.string_table = bc.string_table
        self.data_segment = bc.data_segment

        self.pc = bc.entry_point
        self.stack: List[Any] = []
        self.registers: List[int] = [0] * 16
        self.max_steps = max_steps
        self.halted = False

    def _read_u8(self) -> int:
        if self.pc >= len(self.code):
            raise VMError(f"Unexpected end of code at pc={self.pc}")
        val = self.code[self.pc]
        self.pc += 1
        return val

    def _read_u16(self) -> int:
        if self.pc + 2 > len(self.code):
            raise VMError(f"Unexpected end of code at pc={self.pc}")
        val = struct.unpack_from(">H", self.code, self.pc)[0]
        self.pc += 2
        return val

    def _read_u32(self) -> int:
        if self.pc + 4 > len(self.code):
            raise VMError(f"Unexpected end of code at pc={self.pc}")
        val = struct.unpack_from(">I", self.code, self.pc)[0]
        self.pc += 4
        return val

    def _read_u64(self) -> int:
        if self.pc + 8 > len(self.code):
            raise VMError(f"Unexpected end of code at pc={self.pc}")
        val = struct.unpack_from(">Q", self.code, self.pc)[0]
        self.pc += 8
        return val

    def _read_f64(self) -> float:
        if self.pc + 8 > len(self.code):
            raise VMError(f"Unexpected end of code at pc={self.pc}")
        val = struct.unpack_from(">d", self.code, self.pc)[0]
        self.pc += 8
        return val

    def run(self) -> Any:
        steps = 0
        while not self.halted and steps < self.max_steps:
            if self.pc >= len(self.code):
                break
            opcode = self._read_u8()
            self._dispatch(opcode)
            steps += 1

        if steps >= self.max_steps and not self.halted:
            raise VMError(f"Execution exceeded max_steps limit ({self.max_steps})")

        return self.stack[-1] if self.stack else None

    def _dispatch(self, opcode: int) -> None:
        try:
            op = Op(opcode)
        except ValueError:
            raise VMError(f"Unknown opcode 0x{opcode:02X} at pc={self.pc - 1}")

        # --- Stack operations ---
        if op == Op.HALT:
            self.halted = True

        elif op == Op.PUSH_I:
            # 8-byte signed or unsigned int immediate
            val = self._read_u64()
            self.stack.append(val)

        elif op == Op.PUSH_F:
            val = self._read_f64()
            self.stack.append(val)

        elif op == Op.PUSH_STR:
            str_idx = self._read_u32()
            if str_idx >= len(self.string_table):
                raise VMError(f"String table index out of bounds: {str_idx}")
            self.stack.append(self.string_table[str_idx])

        elif op == Op.POP:
            if not self.stack:
                raise VMError("Stack underflow on POP")
            self.stack.pop()

        elif op == Op.DUP