"""
Stack-based Virtual Machine for BytecodeVM.

Executes bytecode instructions with support for:
- Stack-based arithmetic and logic
- Function calls with call frames
- Local and global variables
- Control flow (jumps, conditionals, loops)
- I/O operations
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
import sys

from bytecodevm.bytecode import Opcode, Instruction, decode_instruction, OPERAND_FORMATS, NO_OPERAND_OPCODES
from bytecodevm.vm.stack import Stack, CallFrame


class VMError(Exception):
    """Base exception for VM runtime errors."""
    pass


class StackUnderflowError(VMError):
    """Raised when stack operation requires more values than available."""
    pass


class DivisionByZeroError(VMError):
    """Raised when division by zero is attempted."""
    pass


class InvalidJumpError(VMError):
    """Raised when jump target is out of bounds."""
    pass


class CallStackOverflowError(VMError):
    """Raised when call stack exceeds maximum depth."""
    pass


class HaltException(Exception):
    """Internal exception to signal HALT instruction."""
    pass


@dataclass
class VM:
    """
    Stack-based Virtual Machine.
    
    Attributes:
        bytecode: List of Instruction objects to execute
        ip: Instruction pointer (index into bytecode)
        stack: Operand stack for computation
        call_stack: Stack of CallFrame objects for function calls
        globals: Global variable storage (list indexed by global index)
        functions: Mapping from function address to (name, num_locals, num_params)
        trace: Whether to print instruction trace during execution
        max_call_depth: Maximum allowed call stack depth
    """
    
    bytecode: List[Instruction]
    ip: int = 0
    stack: Stack = field(default_factory=lambda: Stack())
    call_stack: List[CallFrame] = field(default_factory=list)
    globals: List[float] = field(default_factory=list)
    functions: Dict[int, tuple] = field(default_factory=dict)  # addr -> (name, num_locals, num_params)
    trace: bool = False
    max_call_depth: int = 1024
    _running: bool = False
    
    def __post_init__(self):
        """Initialize the VM after construction."""
        self._running = False
    
    def run(self, trace: bool = False) -> None:
        """
        Execute the loaded bytecode until HALT or error.
        
        Args:
            trace: If True, print each instruction before execution
            
        Raises:
            VMError: On runtime errors (stack underflow, division by zero, etc.)
        """
        self.trace = trace
        self._running = True
        self.ip = 0
        
        try:
            while self._running and self.ip < len(self.bytecode):
                instruction = self.bytecode[self.ip]
                
                if self.trace:
                    self._print_trace(instruction)
                
                self._execute_instruction(instruction)
                
                # Only increment IP if not modified by jump/call/return
                if self._running:
                    self.ip += 1
                    
        except HaltException:
            pass
        except IndexError as e:
            raise VMError(f"Instruction pointer out of bounds: {e}")
    
    def _print_trace(self, instruction: Instruction) -> None:
        """Print instruction trace for debugging."""
        operand_str = ""
        if instruction.operand is not None:
            if instruction.opcode in (Opcode.PUSH,):
                operand_str = f" {instruction.operand}"
            elif instruction.opcode in (Opcode.JUMP, Opcode.JUMP_IF, Opcode.CALL):
                operand_str = f" {instruction.operand} (addr)"
            else:
                operand_str = f" {instruction.operand}"
        print(f"  [{self.ip:04d}] {instruction.opcode.name}{operand_str}  |  Stack: {self.stack.as_list()}")
    
    def _execute_instruction(self, instruction: Instruction) -> None:
        """
        Execute a single instruction.
        
        Args:
            instruction: The instruction to execute
            
        Raises:
            VMError: On runtime errors
        """
        opcode = instruction.opcode
        
        # Stack manipulation
        if opcode == Opcode.PUSH:
            self._push(instruction.operand)
        elif opcode == Opcode.POP:
            self._pop()
        
        # Arithmetic
        elif opcode == Opcode.ADD:
            self._binary_op(lambda a, b: a + b)
        elif opcode == Opcode.SUB:
            self._binary_op(lambda a, b: a - b)
        elif opcode == Opcode.MUL:
            self._binary_op(lambda a, b: a * b)
        elif opcode == Opcode.DIV:
            self._binary_op(lambda a, b: a / b if b != 0 else self._div_by_zero())
        
        # Comparison
        elif opcode == Opcode.EQ:
            self._binary_op(lambda a, b: 1.0 if a == b else 0.0)
        elif opcode == Opcode.NE:
            self._binary_op(lambda a, b: 1.0 if a != b else 0.0)
        elif opcode == Opcode.LT:
            self._binary_op(lambda a, b: 1.0 if a < b else 0.0)
        elif opcode == Opcode.LE:
            self._binary_op(lambda a, b: 1.0 if a <= b else 0.0)
        elif opcode == Opcode.GT:
            self._binary_op(lambda a, b: 1.0 if a > b else 0.0)
        elif opcode == Opcode.GE:
            self._binary_op(lambda a, b: 1.0 if a >= b else 0.0)
        
        # Control flow
        elif opcode == Opcode.JUMP:
            self._jump(instruction.operand)
        elif opcode == Opcode.JUMP_IF:
            self._jump_if(instruction.operand)
        elif opcode == Opcode.CALL:
            self._call(instruction.operand)
        elif opcode == Opcode.RETURN:
            self._return()
        elif opcode == Opcode.HALT:
            self._halt()
        
        # Variable access
        elif opcode == Opcode.LOAD:
            self._load_local(instruction.operand)
        elif opcode == Opcode.STORE:
            self._store_local(instruction.operand)
        elif opcode == Opcode.LOAD_GLOBAL:
            self._load_global(instruction.operand)
        elif opcode == Opcode.STORE_GLOBAL:
            self._store_global(instruction.operand)
        
        # I/O
        elif opcode == Opcode.PRINT:
            self._print()
        
        else:
            raise VMError(f"Unknown opcode: {opcode}")
    
    # Stack operations
    def _push(self, value: float) -> None:
        """Push a value onto the operand stack."""
        self.stack.push(value)
    
    def _pop(self) -> None:
        """Pop the top value from the operand stack."""
        if len(self.stack) == 0:
            raise StackUnderflowError("Cannot POP from empty stack")
        self.stack.pop()
    
    def _peek(self, offset: int = 0) -> float:
        """Peek at a value on the stack without removing it."""
        try:
            return self.stack.peek(offset)
        except IndexError as e:
            raise StackUnderflowError(str(e))
    
    # Arithmetic operations
    def _binary_op(self, op: Callable[[float, float], float]) -> None:
        """Apply a binary operation to the top two stack values."""
        if len(self.stack) < 2:
            raise StackUnderflowError(f"Binary operation requires 2 values, stack has {len(self.stack)}")
        b = self.stack.pop()
        a = self.stack.pop()
        result = op(a, b)
        self.stack.push(result)
    
    def _div_by_zero(self) -> float:
        """Handle division by zero."""
        raise DivisionByZeroError("Division by zero")
    
    # Control flow
    def _jump(self, address: int) -> None:
        """Unconditional jump to address."""
        if not 0 <= address < len(self.bytecode):
            raise InvalidJumpError(f"Jump target {address} out of bounds (bytecode length: {len(self.bytecode)})")
        self.ip = address - 1  # -1 because main loop will increment
    
    def _jump_if(self, address: int) -> None:
        """Conditional jump if top of stack is truthy (non-zero)."""
        if len(self.stack) == 0:
            raise StackUnderflowError("JUMP_IF requires a condition value on stack")
        condition = self.stack.pop()
        if condition != 0.0:
            if not 0 <= address < len(self.bytecode):
                raise InvalidJumpError(f"Jump target {address} out of bounds")
            self.ip = address - 1
    
    def _call(self, func_address: int) -> None:
        """Call a function at the given address."""
        if len(self.call_stack) >= self.max_call_depth:
            raise CallStackOverflowError(f"Call stack overflow (max depth: {self.max_call_depth})")
        
        if func_address not in self.functions:
            raise VMError(f"Function at address {func_address} not found")
        
        func_name, num_locals, num_params = self.functions[func_address]
        
        # Pop arguments from stack (in reverse order since they were pushed left-to-right)
        args = []
        for _ in range(num_params):
            if len(self.stack) == 0:
                raise StackUnderflowError(f"Not enough arguments for function {func_name}")
            args.append(self.stack.pop())
        args.reverse()  # Restore original order
        
        # Create new call frame
        frame = CallFrame(
            return_address=self.ip + 1,  # Next instruction after CALL
            local_base=len(self.stack),  # Locals start at current stack top
            stack_base=len(self.stack),  # Stack base for this frame
            num_locals=num_locals,
            num_params=num_params,
            function_name=func_name
        )
        
        # Push frame onto call stack
        self.call_stack.append(frame)
        
        # Allocate space for locals (initialized to 0)
        for _ in range(num_locals):
            self.stack.push(0.0)
        
        # Store arguments in local slots 0..num_params-1
        for i, arg in enumerate(args):
            self.stack._data[frame.local_base + i] = arg
        
        # Jump to function
        self.ip = func_address - 1  # -1 because main loop increments
    
    def _return(self) -> None:
        """Return from current function."""
        if not self.call_stack:
            raise VMError("RETURN with empty call stack")
        
        frame = self.call_stack.pop()
        
        # Get return value (top of stack)
        if len(self.stack) == 0:
            raise StackUnderflowError("No return value on stack")
        return_value = self.stack.pop()
        
        # Restore stack to frame's stack base (discard locals and args)
        while len(self.stack) > frame.stack_base:
            self.stack.pop()
        
        # Push return value
        self.stack.push(return_value)
        
        # Jump back to caller
        self.ip = frame.return_address - 1
    
    def _halt(self) -> None:
        """Halt VM execution."""
        self._running = False
        raise HaltException()
    
    # Variable access
    def _load_local(self, index: int) -> None:
        """Load a local variable onto the stack."""
        if not self.call_stack:
            raise VMError("LOAD_LOCAL with no active call frame")
        frame = self.call_stack[-1]
        if index < 0 or index >= frame.num_locals:
            raise VMError(f"Local variable index {index} out of bounds (0-{frame.num_locals-1})")
        value = self.stack._data[frame.local_base + index]
        self.stack.push(value)
    
    def _store_local(self, index: int) -> None:
        """Store top of stack into a local variable."""
        if not self.call_stack:
            raise VMError("STORE_LOCAL with no active call frame")
        frame = self.call_stack[-1]
        if index < 0 or index >= frame.num_locals:
            raise VMError(f"Local variable index {index} out of bounds (0-{frame.num_locals-1})")
        if len(self.stack) == 0:
            raise StackUnderflowError("STORE_LOCAL requires a value on stack")
        value = self.stack.pop()
        self.stack._data[frame.local_base + index] = value
    
    def _load_global(self, index: int) -> None:
        """Load a global variable onto the stack."""
        if index < 0 or index >= len(self.globals):
            raise VMError(f"Global variable index {index} out of bounds (0-{len(self.globals)-1})")
        self.stack.push(self.globals[index])
    
    def _store_global(self, index: int) -> None:
        """Store top of stack into a global variable."""
        if index < 0 or index >= len(self.globals):
            raise VMError(f"Global variable index {index} out of bounds (0-{len(self.globals)-1})")
        if len(self.stack) == 0:
            raise StackUnderflowError("STORE_GLOBAL requires a value on stack")
        value = self.stack.pop()
        self.globals[index] = value
    
    # I/O
    def _print(self) -> None:
        """Print top of stack to stdout."""
        if len(self.stack) == 0:
            raise StackUnderflowError("PRINT requires a value on stack")
        value = self.stack.pop()
        # Print as integer if it's a whole number, otherwise as float
        if value == int(value):
            print(int(value))
        else:
            print(value)
    
    # Utility methods
    def load_bytecode(self, bytecode: List[Instruction]) -> None:
        """Load new bytecode into the VM."""
        self.bytecode = bytecode
        self.ip = 0
        self.stack.clear()
        self.call_stack.clear()
    
    def reset(self) -> None:
        """Reset VM state."""
        self.ip = 0
        self.stack.clear()
        self.call_stack.clear()
        self.globals.clear()
        self._running = False
    
    def get_stack_snapshot(self) -> List[float]:
        """Get a copy of the current stack contents."""
        return self.stack.as_list()
    
    def get_call_stack_info(self) -> List[Dict[str, Any]]:
        """Get information about the current call stack."""
        return [
            {
                "function": frame.function_name,
                "return_address": frame.return_address,
                "num_locals": frame.num_locals,
                "num_params": frame.num_params
            }
            for frame in self.call_stack
        ]


def create_vm(bytecode: List[Instruction], globals_size: int = 0) -> VM:
    """
    Factory function to create a VM with initialized globals.
    
    Args:
        bytecode: List of instructions to execute
        globals_size: Number of global variables to allocate
        
    Returns:
        Configured VM instance
    """
    vm = VM(bytecode=bytecode)
    vm.globals = [0.0] * globals_size
    return vm