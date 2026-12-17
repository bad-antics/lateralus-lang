"""
lateralus_lang/vm/vm.py  -  LATERALUS Virtual Machine Execution Engine
===========================================================================
Executes LTasm bytecode.
===========================================================================
"""
from __future__ import annotations

import struct
import math
from typing import List, Optional, Union

from .assembler import Bytecode
from .opcodes import Op, OPCODE_META

# -----------------------------------------------------------------------------
# VM Error
# -----------------------------------------------------------------------------

class VMError(Exception):
    """Raised on runtime execution errors (division by zero, segfault, etc.)."""


# -----------------------------------------------------------------------------
# Helper decoders
# -----------------------------------------------------------------------------

def _read_u8(code: bytes | bytearray, pc: int) -> tuple[int, int]:
    if pc >= len(code):
        raise VMError(f"Unexpected end of bytecode at PC {pc}")
    return code[pc], pc + 1


def _read_u32(code: bytes | bytearray, pc: int) -> tuple[int, int]:
    if pc + 4 > len(code):
        raise VMError(f"Unexpected end of bytecode at PC {pc}")
    val = struct.unpack_from(">I", code, pc)[0]
    return val, pc + 4


def _read_u64(code: bytes | bytearray, pc: int) -> tuple[int, int]:
    if pc + 8 > len(code):
        raise VMError(f"Unexpected end of bytecode at PC {pc}")
    val = struct.unpack_from(">Q", code, pc)[0]
    return val, pc + 8


def _u64_to_float(bits: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", bits))[0]


def _float_to_u64(f: float) -> int:
    return struct.unpack("<Q", struct.pack("<d", f))[0]


# -----------------------------------------------------------------------------
# Virtual Machine
# -----------------------------------------------------------------------------

class VM:
    """Lateralus Virtual Machine."""

    def __init__(self, bytecode: Bytecode):
        self.code = bytecode.code
        self.string_table = bytecode.string_table
        self.data_segment = bytecode.data_segment
        
        # Registers: r0 - r15 (64-bit integer/float values)
        self.regs: List[int] = [0] * 16
        
        # Flags
        self.flag_zero: bool = False
        self.flag_sign: bool = False
        self.flag_overflow: bool = False
        self.flag_carry: bool = False

        # Program Counter and Stack Pointer
        self.pc: int = bytecode.entry_point
        self.sp: int = 0x10000  # Initial stack pointer (grows down, or heap style)
        
        # Memory (byte addressable)
        self.memory = bytearray(0x20000)

        # Call stack for calls/returns
        self.call_stack: List[int] = []

        # Execution stats
        self.instructions_executed: int = 0
        self.halted: bool = False

    def run(self, max_steps: Optional[int] = None) -> None:
        """Execute bytecode until HALT or max_steps reached."""
        steps = 0
        while not self.halted:
            if max_steps is not None and steps >= max_steps:
                break
            self.step()
            steps += 1

    def step(self) -> None:
        """Fetch, decode, and execute a single instruction."""
        if self.halted:
            raise VMError("Attempted to step halted VM")

        if self.pc >= len(self.code):
            raise VMError(f"PC out of bounds: {self.pc}")

        opcode_byte, self.pc = _read_u8(self.code, self.pc)
        try:
            op = Op(opcode_byte)
        except ValueError:
            raise VMError(f"Invalid opcode byte: 0x{opcode_byte:02X} at PC {self.pc - 1}")

        self.instructions_executed += 1
        self._execute_op(op)

    def _set_nz_flags(self, val: int) -> None:
        # Assuming 64-bit signed/unsigned interpretation
        # For flags, let's treat as signed 64-bit for sign flag
        signed_val = struct.unpack(">q", struct.pack(">Q", val & 0xFFFF_FFFF_FFFF_FFFF))[0]
        self.flag_zero = (val == 0)
        self.flag_sign = (signed_val < 0)

    def _execute_op(self, op: Op) -> None:
        # Dispatch table or match-case for instructions
        if op == Op.HALT:
            self.halted = True

        elif op == Op.NOP:
            pass

        elif op == Op.MOV_REG:
            dst, self.pc = _read_u8(self.code, self.pc)
            src, self.pc = _read_u8(self.code, self.pc)
            self.regs[dst] = self.regs[src]

        elif op == Op.MOV_IMM:
            dst, self.pc = _read_u8(self.code, self.pc)
            val, self.pc = _read_u64(self.code, self.pc)
            self.regs[dst] = val

        elif op == Op.PUSH_REG:
            reg, self.pc = _read_u8(self.code, self.pc)
            val = self.regs[reg]
            self.sp -= 8
            struct.pack_into(">Q", self.memory, self.sp, val)

        elif op == Op.POP_REG:
            reg, self.pc = _read_u8(self.code, self.pc)
            val = struct.unpack_from(">Q", self.memory, self.sp)[0]
            self.sp += 8
            self.regs[reg] = val

        elif op == Op.PUSH_IMM:
            val, self.pc = _read_u64(self.code, self.pc)
            self.sp -= 8
            struct.pack_into(">Q", self.memory, self.sp, val)

        elif op == Op.ADD:
            dst, self.pc = _read_u8(self.code, self.pc)
            src1, self.pc = _read_u8(self.code, self.pc)
            src2, self.pc = _read_u8(self.code, self.pc)
            res = (self.regs[src1] + self.regs[src2]) & 0xFFFF_FFFF_FFFF_FFFF
            self.regs[dst] = res
            self._set_nz_flags(res)

        elif op == Op.SUB:
            dst, self.pc = _read_u8(self.code, self.pc)
            src1, self.pc = _read_u8(self.code, self.pc)
            src2, self.pc = _read_u8(self.code, self.pc)
            res = (self.regs[src1] - self.regs[src2]) & 0xFFFF_FFFF_FFFF_FFFF
            self.regs[dst] = res
            self._set_nz_flags(res)

        elif op == Op.MUL:
            dst, self.pc = _read_u8(self.code, self.pc)
            src1, self.pc = _read_u8(self.code, self.pc)
            src2, self.pc = _read_u8(self.code, self.pc)
            res = (self.regs[src1] * self.regs[src2]) & 0xFFFF_FFFF_FFFF_FFFF
            self.regs[dst] = res
            self._set_nz_flags(res)

        elif op == Op.DIV:
            dst, self.pc = _read_u8(self.code, self.pc)
            src1, self.pc = _read_u8(self.code, self.pc)
            src2, self.pc = _read_u8(self.code, self.pc)
            divisor = self.regs[src2]
            if divisor == 0:
                raise VMError("Division by zero")
            # unsigned division or signed? Let's treat as unsigned/signed consistent with language spec, default unsigned for u64 unless signed op
            res = (self.regs[src1] // divisor) & 0xFFFF_FFFF_FFFF_FFFF
            self.regs[dst] = res
            self._set_nz_flags(res)

        elif op == Op.JMP:
            target, self.pc = _read_u32(self.code, self.pc)
            self.pc = target

        elif op == Op.JZ:
            target, self.pc = _read_u32(self.code, self.pc)
            if self.flag_zero:
                self.pc = target

        elif op == Op.JNZ:
            target, self.pc = _read_u32(self.code, self.pc)
            if not self.flag_zero:
                self.pc = target

        elif op == Op.CALL:
            target, self.pc = _read_u32(self.code, self.pc)
            self.call_stack.append(self.pc)
            self.pc = target

        elif op == Op.RET:
            if not self.call_stack:
                raise VMError("Call stack underflow on RET")
            self.pc = self.call_stack.pop()

        elif op == Op.PRINT_REG:
            reg, self.pc = _read_u8(self.code, self.pc)
            print(self.regs[reg])

        elif op == Op.PRINT_CHAR:
            reg, self.pc = _read_u8(self.code, self.pc)
            print(chr(self.regs[reg] & 0xFF), end="")

        else:
            raise VMError(f"Unimplemented opcode: {op}")