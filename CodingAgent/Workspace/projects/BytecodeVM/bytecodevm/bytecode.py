"""
Bytecode instruction definitions and constants for BytecodeVM.

Defines opcodes, instruction encoding/decoding, and operand types.
Single-byte opcodes with variable-length operands (int32 for addresses, float64 for numbers).
"""

from enum import IntEnum
from dataclasses import dataclass
from typing import List, Union, Optional, Tuple, Iterator
import struct


class Opcode(IntEnum):
    """Single-byte opcode values for all VM instructions."""
    # Stack manipulation
    PUSH = 0x01      # Push constant onto stack (operand: float64)
    POP = 0x02       # Pop top of stack (no operand)
    
    # Arithmetic (binary operations, pop two, push result)
    ADD = 0x10       # Add top two values
    SUB = 0x11       # Subtract: second - top
    MUL = 0x12       # Multiply top two values
    DIV = 0x13       # Divide: second / top
    
    # Comparison (pop two, push 1.0 for true, 0.0 for false)
    EQ = 0x20        # Equal
    NE = 0x21        # Not equal
    LT = 0x22        # Less than
    LE = 0x23        # Less than or equal
    GT = 0x24        # Greater than
    GE = 0x25        # Greater than or equal
    
    # Control flow
    JUMP = 0x30      # Unconditional jump (operand: int32 address)
    JUMP_IF = 0x31   # Jump if top of stack is truthy (operand: int32 address)
    CALL = 0x32      # Call function (operand: int32 function address)
    RETURN = 0x33    # Return from function (no operand)
    HALT = 0x34      # Halt execution (no operand)
    
    # Variable access
    LOAD = 0x40      # Load local variable (operand: int32 local index)
    STORE = 0x41     # Store local variable (operand: int32 local index)
    LOAD_GLOBAL = 0x42  # Load global variable (operand: int32 global index)
    STORE_GLOBAL = 0x43 # Store global variable (operand: int32 global index)
    
    # I/O
    PRINT = 0x50     # Print top of stack (no operand)


# Operand format strings for struct packing/unpacking
OPERAND_FORMATS = {
    Opcode.PUSH: 'd',           # float64 for constants
    Opcode.JUMP: 'i',           # int32 for addresses
    Opcode.JUMP_IF: 'i',
    Opcode.CALL: 'i',
    Opcode.LOAD: 'i',           # int32 for local variable index
    Opcode.STORE: 'i',
    Opcode.LOAD_GLOBAL: 'i',    # int32 for global variable index
    Opcode.STORE_GLOBAL: 'i',
}

# Instructions with no operands
NO_OPERAND_OPCODES = {
    Opcode.POP, Opcode.ADD, Opcode.SUB, Opcode.MUL, Opcode.DIV,
    Opcode.EQ, Opcode.NE, Opcode.LT, Opcode.LE, Opcode.GT, Opcode.GE,
    Opcode.RETURN, Opcode.HALT, Opcode.PRINT
}


@dataclass
class Instruction:
    """Represents a single bytecode instruction with optional operand."""
    opcode: Opcode
    operand: Optional[Union[float, int]] = None
    offset: int = 0  # Byte offset in bytecode stream
    
    def __post_init__(self):
        if self.operand is not None:
            if self.opcode in NO_OPERAND_OPCODES:
                raise ValueError(f"Opcode {self.opcode.name} does not take an operand")
            if self.opcode not in OPERAND_FORMATS:
                raise ValueError(f"Opcode {self.opcode.name} has no defined operand format")
        elif self.opcode not in NO_OPERAND_OPCODES:
            raise ValueError(f"Opcode {self.opcode.name} requires an operand")
    
    def size(self) -> int:
        """Return the byte size of this instruction when encoded."""
        if self.opcode in NO_OPERAND_OPCODES:
            return 1
        fmt = OPERAND_FORMATS[self.opcode]
        return 1 + struct.calcsize(fmt)
    
    def encode(self) -> bytes:
        """Encode instruction to bytes."""
        result = bytearray()
        result.append(self.opcode.value)
        if self.opcode not in NO_OPERAND_OPCODES:
            fmt = OPERAND_FORMATS[self.opcode]
            result.extend(struct.pack(f'<{fmt}', self.operand))
        return bytes(result)
    
    def __str__(self) -> str:
        if self.operand is not None:
            return f"{self.opcode.name} {self.operand}"
        return self.opcode.name


def decode_instruction(data: bytes, offset: int = 0) -> Tuple[Instruction, int]:
    """Decode a single instruction from bytes at offset.
    
    Returns:
        Tuple of (Instruction, next_offset)
    """
    if offset >= len(data):
        raise ValueError("Offset out of bounds")
    
    opcode_val = data[offset]
    try:
        opcode = Opcode(opcode_val)
    except ValueError:
        raise ValueError(f"Unknown opcode: 0x{opcode_val:02x}")
    
    next_offset = offset + 1
    operand = None
    
    if opcode not in NO_OPERAND_OPCODES:
        fmt = OPERAND_FORMATS[opcode]
        size = struct.calcsize(fmt)
        if next_offset + size > len(data):
            raise ValueError("Incomplete instruction operand")
        operand = struct.unpack(f'<{fmt}', data[next_offset:next_offset + size])[0]
        next_offset += size
    
    return Instruction(opcode=opcode, operand=operand, offset=offset), next_offset


def decode_bytecode(bytecode: bytes) -> List[Instruction]:
    """Decode entire bytecode stream into list of instructions."""
    instructions = []
    offset = 0
    while offset < len(bytecode):
        instr, offset = decode_instruction(bytecode, offset)
        instructions.append(instr)
    return instructions


def encode_instructions(instructions: List[Instruction]) -> bytes:
    """Encode list of instructions into bytecode bytes."""
    result = bytearray()
    for instr in instructions:
        result.extend(instr.encode())
    return bytes(result)


def disassemble(bytecode: bytes) -> str:
    """Return human-readable disassembly of bytecode."""
    instructions = decode_bytecode(bytecode)
    lines = []
    for instr in instructions:
        lines.append(f"{instr.offset:04x}  {instr}")
    return '\n'.join(lines)


class Bytecode:
    """Container for bytecode with metadata (functions, globals, etc.)."""
    def __init__(self):
        self.instructions: List[Instruction] = []
        self.functions: dict[str, int] = {}  # name -> entry offset
        self.globals: dict[str, int] = {}    # name -> global index
        self.global_count: int = 0
        self.entry_point: int = 0
    
    def add_instruction(self, opcode: Opcode, operand: Optional[Union[float, int]] = None) -> int:
        """Add instruction, return its offset."""
        offset = len(self.to_bytes())
        instr = Instruction(opcode=opcode, operand=operand, offset=offset)
        self.instructions.append(instr)
        return offset
    
    def patch_operand(self, offset: int, operand: Union[float, int]):
        """Patch operand of instruction at given offset."""
        for instr in self.instructions:
            if instr.offset == offset:
                instr.operand = operand
                return
        raise ValueError(f"No instruction at offset {offset}")
    
    def define_function(self, name: str, entry_offset: int):
        """Register function entry point."""
        self.functions[name] = entry_offset
    
    def define_global(self, name: str) -> int:
        """Register global variable, return its index."""
        if name not in self.globals:
            self.globals[name] = self.global_count
            self.global_count += 1
        return self.globals[name]
    
    def get_global_index(self, name: str) -> int:
        """Get global index by name."""
        if name not in self.globals:
            raise KeyError(f"Global '{name}' not defined")
        return self.globals[name]
    
    def to_bytes(self) -> bytes:
        """Serialize to bytes."""
        return encode_instructions(self.instructions)
    
    @classmethod
    def from_bytes(cls, bytecode: bytes) -> 'Bytecode':
        """Deserialize from bytes (minimal, no metadata)."""
        bc = cls()
        bc.instructions = decode_bytecode(bytecode)
        return bc
    
    def __str__(self) -> str:
        return disassemble(self.to_bytes())


# Convenience constants for common instruction patterns
class Instr:
    """Helper for building instruction sequences."""
    @staticmethod
    def push(value: float) -> Instruction:
        return Instruction(Opcode.PUSH, value)
    
    @staticmethod
    def pop() -> Instruction:
        return Instruction(Opcode.POP)
    
    @staticmethod
    def add() -> Instruction:
        return Instruction(Opcode.ADD)
    
    @staticmethod
    def sub() -> Instruction:
        return Instruction(Opcode.SUB)
    
    @staticmethod
    def mul() -> Instruction:
        return Instruction(Opcode.MUL)
    
    @staticmethod
    def div() -> Instruction:
        return Instruction(Opcode.DIV)
    
    @staticmethod
    def eq() -> Instruction:
        return Instruction(Opcode.EQ)
    
    @staticmethod
    def ne() -> Instruction:
        return Instruction(Opcode.NE)
    
    @staticmethod
    def lt() -> Instruction:
        return Instruction(Opcode.LT)
    
    @staticmethod
    def le() -> Instruction:
        return Instruction(Opcode.LE)
    
    @staticmethod
    def gt() -> Instruction:
        return Instruction(Opcode.GT)
    
    @staticmethod
    def ge() -> Instruction:
        return Instruction(Opcode.GE)
    
    @staticmethod
    def jump(addr: int) -> Instruction:
        return Instruction(Opcode.JUMP, addr)
    
    @staticmethod
    def jump_if(addr: int) -> Instruction:
        return Instruction(Opcode.JUMP_IF, addr)
    
    @staticmethod
    def call(addr: int) -> Instruction:
        return Instruction(Opcode.CALL, addr)
    
    @staticmethod
    def ret() -> Instruction:
        return Instruction(Opcode.RETURN)
    
    @staticmethod
    def halt() -> Instruction:
        return Instruction(Opcode.HALT)
    
    @staticmethod
    def load(index: int) -> Instruction:
        return Instruction(Opcode.LOAD, index)
    
    @staticmethod
    def store(index: int) -> Instruction:
        return Instruction(Opcode.STORE, index)
    
    @staticmethod
    def load_global(index: int) -> Instruction:
        return Instruction(Opcode.LOAD_GLOBAL, index)
    
    @staticmethod
    def store_global(index: int) -> Instruction:
        return Instruction(Opcode.STORE_GLOBAL, index)
    
    @staticmethod
    def print_() -> Instruction:
        return Instruction(Opcode.PRINT)
