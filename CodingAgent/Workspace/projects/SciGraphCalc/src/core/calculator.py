"""
Scientific Calculator Core Engine

Handles expression evaluation with math functions, constants, and error handling.
"""

import math
import re
from typing import Union, List, Tuple


class CalculatorError(Exception):
    """Custom exception for calculator errors."""
    pass


class Calculator:
    """Scientific calculator expression evaluator."""
    
    # Supported constants
    CONSTANTS = {
        'pi': math.pi,
        'π': math.pi,
        'e': math.e,
        'tau': math.tau,
        'τ': math.tau,
    }
    
    # Supported functions (single argument)
    FUNCTIONS_1ARG = {
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'asin': math.asin,
        'acos': math.acos,
        'atan': math.atan,
        'sinh': math.sinh,
        'cosh': math.cosh,
        'tanh': math.tanh,
        'asinh': math.asinh,
        'acosh': math.acosh,
        'atanh': math.atanh,
        'log': math.log,      # natural log
        'ln': math.log,       # alias for natural log
        'log10': math.log10,  # base 10
        'log2': math.log2,    # base 2
        'exp': math.exp,
        'sqrt': math.sqrt,
        'cbrt': lambda x: x ** (1/3) if x >= 0 else -((-x) ** (1/3)),
        'abs': abs,
        'floor': math.floor,
        'ceil': math.ceil,
        'round': round,
        'deg': math.degrees,
        'rad': math.radians,
        'factorial': math.factorial,
        '!': math.factorial,
    }
    
    # Supported functions (two arguments)
    FUNCTIONS_2ARG = {
        'pow': pow,
        'log': math.log,  # log(x, base)
        'mod': lambda x, y: x % y,
        'gcd': math.gcd,
        'lcm': math.lcm,
        'comb': math.comb,
        'perm': math.perm,
    }
    
    # Operators with precedence (higher number = higher precedence)
    OPERATORS = {
        '+': (1, lambda a, b: a + b),
        '-': (1, lambda a, b: a - b),
        '*': (2, lambda a, b: a * b),
        '/': (2, lambda a, b: a / b),
        '//': (2, lambda a, b: a // b),
        '%': (2, lambda a, b: a % b),
        '^': (3, lambda a, b: a ** b),
        '**': (3, lambda a, b: a ** b),
    }
    
    def __init__(self):
        self.history: List[Tuple[str, Union[float, str]]] = []
        self._last_result = 0.0
    
    @property
    def last_result(self) -> float:
        return self._last_result
    
    def evaluate(self, expression: str) -> float:
        """
        Evaluate a mathematical expression string.
        
        Args:
            expression: Mathematical expression (e.g., "2 + 3 * sin(pi/2)")
            
        Returns:
            Evaluated result as float
            
        Raises:
            CalculatorError: If expression is invalid or evaluation fails
        """
        if not expression or not expression.strip():
            raise CalculatorError("Empty expression")
        
        expr = expression.strip()
        
        # Handle special commands
        if expr.lower() in ('ans', 'last'):
            return self._last_result
        
        try:
            # Tokenize and parse
            tokens = self._tokenize(expr)
            result = self._parse_expression(tokens)
            
            # Store in history
            self.history.append((expr, result))
            self._last_result = result
            
            return result
            
        except CalculatorError:
            raise
        except ZeroDivisionError:
            raise CalculatorError("Division by zero")
        except OverflowError:
            raise CalculatorError("Result too large")
        except ValueError as e:
            raise CalculatorError(f"Invalid value: {str(e)}")
        except Exception as e:
            raise CalculatorError(f"Evaluation error: {str(e)}")
    
    def _tokenize(self, expression: str) -> List[str]:
        """Convert expression string into tokens."""
        # Replace constants
        for const, value in self.CONSTANTS.items():
            expression = expression.replace(const, str(value))
        
        # Handle implicit multiplication: 2(3) -> 2*(3), 2pi -> 2*pi, etc.
        expression = re.sub(r'(\d)(\()', r'\1*\2', expression)
        expression = re.sub(r'(\))(\d)', r'\1*\2', expression)
        expression = re.sub(r'(\))(\()', r'\1*\2', expression)
        expression = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expression)
        
        # Token pattern: numbers, operators, parentheses, function names, commas
        token_pattern = r'''
            (?P<number>\d+\.?\d*|\.\d+) |
            (?P<operator>\*\*|//|[+\-*/%^()]) |
            (?P<function>[a-zA-Z_][a-zA-Z0-9_]*) |
            (?P<comma>,) |
            (?P<whitespace>\s+)
        '''
        
        tokens = []
        for match in re.finditer(token_pattern, expression, re.VERBOSE):
            kind = match.lastgroup
            value = match.group()
            if kind != 'whitespace':
                tokens.append(value)
        
        return tokens
    
    def _parse_expression(self, tokens: List[str]) -> float:
        """Parse tokens using shunting-yard algorithm."""
        if not tokens:
            raise CalculatorError("Empty expression")
        
        # Convert to RPN (Reverse Polish Notation)
        output_queue = []
        operator_stack = []
        
        i = 0
        while i < len(tokens):
            token = tokens[i]
            
            # Number
            if self._is_number(token):
                output_queue.append(float(token))
            
            # Function name (check if followed by '(')
            elif token in self.FUNCTIONS_1ARG or token in self.FUNCTIONS_2ARG:
                # Look ahead for '('
                if i + 1 < len(tokens) and tokens[i + 1] == '(':
                    operator_stack.append(token)
                else:
                    raise CalculatorError(f"Function '{token}' requires parentheses")
            
            # Constant (already replaced, but handle just in case)
            elif token in self.CONSTANTS:
                output_queue.append(self.CONSTANTS[token])
            
            # Comma (function argument separator)
            elif token == ',':
                while operator_stack and operator_stack[-1] != '(':
                    output_queue.append(operator_stack.pop())
                if not operator_stack:
                    raise CalculatorError("Misplaced comma")
            
            # Left parenthesis
            elif token == '(':
                operator_stack.append(token)
            
            # Right parenthesis
            elif token == ')':
                while operator_stack and operator_stack[-1] != '(':
                    output_queue.append(operator_stack.pop())
                if not operator_stack:
                    raise CalculatorError("Mismatched parentheses")
                operator_stack.pop()  # Remove '('
                
                # If function on stack, apply it
                if operator_stack and operator_stack[-1] in self.FUNCTIONS_1ARG:
                    func_name = operator_stack.pop()
                    output_queue.append(('func1', func_name))
                elif operator_stack and operator_stack[-1] in self.FUNCTIONS_2ARG:
                    func_name = operator_stack.pop()
                    output_queue.append(('func2', func_name))
            
            # Operator
            elif token in self.OPERATORS:
                # Handle unary minus
                if token == '-' and (i == 0 or tokens[i-1] in '(,+-*/%^'):
                    # Unary minus: push 0 then binary minus
                    output_queue.append(0.0)
                
                prec, _ = self.OPERATORS[token]
                while (operator_stack and operator_stack[-1] in self.OPERATORS and
                       self.OPERATORS[operator_stack[-1]][0] >= prec):
                    output_queue.append(operator_stack.pop())
                operator_stack.append(token)
            
            else:
                raise CalculatorError(f"Unknown token: {token}")
            
            i += 1
        
        # Pop remaining operators
        while operator_stack:
            op = operator_stack.pop()
            if op in '()':
                raise CalculatorError("Mismatched parentheses")
            output_queue.append(op)
        
        # Evaluate RPN
        return self._evaluate_rpn(output_queue)
    
    def _evaluate_rpn(self, rpn: List) -> float:
        """Evaluate Reverse Polish Notation expression."""
        stack = []
        
        for token in rpn:
            if isinstance(token, (int, float)):
                stack.append(float(token))
            elif isinstance(token, tuple) and token[0] == 'func1':
                if not stack:
                    raise CalculatorError("Insufficient arguments for function")
                arg = stack.pop()
                func_name = token[1]
                try:
                    result = self.FUNCTIONS_1ARG[func_name](arg)
                    stack.append(result)
                except Exception as e:
                    raise CalculatorError(f"Function '{func_name}' error: {str(e)}")
            elif isinstance(token, tuple) and token[0] == 'func2':
                if len(stack) < 2:
                    raise CalculatorError("Insufficient arguments for function")
                arg2 = stack.pop()
                arg1 = stack.pop()
                func_name = token[1]
                try:
                    result = self.FUNCTIONS_2ARG[func_name](arg1, arg2)
                    stack.append(result)
                except Exception as e:
                    raise CalculatorError(f"Function '{func_name}' error: {str(e)}")
            elif token in self.OPERATORS:
                if len(stack) < 2:
                    raise CalculatorError("Insufficient operands for operator")
                b = stack.pop()
                a = stack.pop()
                _, op_func = self.OPERATORS[token]
                try:
                    result = op_func(a, b)
                    stack.append(result)
                except ZeroDivisionError:
                    raise CalculatorError("Division by zero")
                except Exception as e:
                    raise CalculatorError(f"Operator '{token}' error: {str(e)}")
            else:
                raise CalculatorError(f"Unknown RPN token: {token}")
        
        if len(stack) != 1:
            raise CalculatorError("Invalid expression")
        
        return stack[0]
    
    def _is_number(self, token: str) -> bool:
        """Check if token is a number."""
        try:
            float(token)
            return True
        except ValueError:
            return False
    
    def get_history(self) -> List[Tuple[str, Union[float, str]]]:
        """Get calculation history."""
        return self.history.copy()
    
    def clear_history(self):
        """Clear calculation history."""
        self.history.clear()
    
    def format_result(self, value: float) -> str:
        """Format result for display."""
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "∞" if value > 0 else "-∞"
        # Use scientific notation for very large/small numbers
        if abs(value) >= 1e10 or (abs(value) < 1e-4 and value != 0):
            return f"{value:.6e}"
        # Round to avoid floating point artifacts
        rounded = round(value, 10)
        if rounded == int(rounded):
            return str(int(rounded))
        return str(rounded)


# Convenience function for simple evaluation
def evaluate(expression: str) -> float:
    """Evaluate a single expression."""
    calc = Calculator()
    return calc.evaluate(expression)