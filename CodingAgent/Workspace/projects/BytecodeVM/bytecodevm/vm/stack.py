"""
Stack data structure for the BytecodeVM.

Provides a type-agnostic stack implementation used by the virtual machine
for operand storage, call frames, and temporary values.
"""

from typing import Any, List, Optional


class Stack:
    """
    A simple dynamic stack implementation.
    
    Stores values of any type (typically float for numbers, int for addresses/indices).
    Used by the VM for the operand stack and call frame management.
    """
    
    def __init__(self, initial_capacity: int = 64):
        """
        Initialize an empty stack.
        
        Args:
            initial_capacity: Initial list capacity (avoids frequent resizing)
        """
        self._data: List[Any] = []
        # Python lists auto-resize, but we can pre-allocate if needed
        if initial_capacity > 0:
            self._data = [None] * initial_capacity
            self._data.clear()
    
    def push(self, value: Any) -> None:
        """
        Push a value onto the top of the stack.
        
        Args:
            value: The value to push (any type)
        """
        self._data.append(value)
    
    def pop(self) -> Any:
        """
        Pop and return the top value from the stack.
        
        Returns:
            The value that was at the top of the stack.
            
        Raises:
            IndexError: If the stack is empty.
        """
        if not self._data:
            raise IndexError("Stack underflow: cannot pop from empty stack")
        return self._data.pop()
    
    def peek(self, offset: int = 0) -> Any:
        """
        Return the value at the given offset from the top without removing it.
        
        Args:
            offset: 0 for top of stack, 1 for second from top, etc.
            
        Returns:
            The value at the specified offset from the top.
            
        Raises:
            IndexError: If the offset is out of bounds.
        """
        if offset < 0:
            raise IndexError("Stack peek offset cannot be negative")
        index = len(self._data) - 1 - offset
        if index < 0:
            raise IndexError(f"Stack peek offset {offset} out of bounds (stack size: {len(self._data)})")
        return self._data[index]
    
    def __len__(self) -> int:
        """Return the number of elements in the stack."""
        return len(self._data)
    
    def __bool__(self) -> bool:
        """Return True if the stack is not empty."""
        return bool(self._data)
    
    def clear(self) -> None:
        """Remove all elements from the stack."""
        self._data.clear()
    
    def as_list(self) -> List[Any]:
        """
        Return a copy of the stack contents as a list (bottom to top).
        
        Returns:
            List copy of stack contents.
        """
        return self._data.copy()
    
    def __repr__(self) -> str:
        return f"Stack({self._data})"


class CallFrame:
    """
    Represents a single function call frame on the VM's call stack.
    
    Each frame tracks:
    - return_address: Instruction pointer to resume at after function returns
    - local_base: Base index in the operand stack for this frame's local variables
    - stack_base: Base index in the operand stack for this frame (for cleanup)
    - function_name: Name of the function (for debugging/trace)
    """
    
    def __init__(
        self,
        return_address: int,
        local_base: int,
        stack_base: int,
        function_name: str = "<unknown>"
    ):
        """
        Initialize a call frame.
        
        Args:
            return_address: Bytecode offset to return to after function completes
            local_base: Stack index where this frame's locals start
            stack_base: Stack index where this frame's stack space starts
            function_name: Name of the function for debugging
        """
        self.return_address = return_address
        self.local_base = local_base
        self.stack_base = stack_base
        self.function_name = function_name
    
    def __repr__(self) -> str:
        return f"CallFrame(fn={self.function_name}, ret={self.return_address}, local_base={self.local_base}, stack_base={self.stack_base})"
