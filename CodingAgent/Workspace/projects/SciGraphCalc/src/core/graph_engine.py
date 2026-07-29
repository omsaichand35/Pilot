"""
Graph Computation Engine

Handles function parsing, data generation for plotting, and domain/range management.
"""

import numpy as np
import math
import re
from typing import Tuple, List, Optional, Callable
from dataclasses import dataclass


@dataclass
class PlotData:
    """Container for plot data."""
    x: np.ndarray
    y: np.ndarray
    valid_mask: np.ndarray
    function_str: str
    x_range: Tuple[float, float]
    y_range: Tuple[float, float]


class GraphError(Exception):
    """Custom exception for graph errors."""
    pass


class GraphEngine:
    """Graph computation engine for mathematical functions."""
    
    # Supported functions for graphing (numpy-compatible)
    FUNCTIONS = {
        'sin': np.sin,
        'cos': np.cos,
        'tan': np.tan,
        'arcsin': np.arcsin,
        'arccos': np.arccos,
        'arctan': np.arctan,
        'asin': np.arcsin,
        'acos': np.arccos,
        'atan': np.arctan,
        'sinh': np.sinh,
        'cosh': np.cosh,
        'tanh': np.tanh,
        'asinh': np.arcsinh,
        'acosh': np.arccosh,
        'atanh': np.arctanh,
        'log': np.log,
        'ln': np.log,
        'log10': np.log10,
        'log2': np.log2,
        'exp': np.exp,
        'sqrt': np.sqrt,
        'cbrt': np.cbrt,
        'abs': np.abs,
        'floor': np.floor,
        'ceil': np.ceil,
        'round': np.round,
        'deg': np.degrees,
        'rad': np.radians,
        'sign': np.sign,
        'heaviside': lambda x: np.heaviside(x, 0.5),
    }
    
    # Constants
    CONSTANTS = {
        'pi': np.pi,
        'π': np.pi,
        'e': np.e,
        'tau': 2 * np.pi,
        'τ': 2 * np.pi,
        'inf': np.inf,
        'infinity': np.inf,
    }
    
    def __init__(self, default_points: int = 1000):
        self.default_points = default_points
        self._compiled_func: Optional[Callable] = None
        self._function_str = ""
    
    def parse_function(self, func_str: str) -> Callable[[np.ndarray], np.ndarray]:
        """
        Parse a function string and return a callable that evaluates it.
        
        Args:
            func_str: Function expression in terms of x (e.g., "sin(x) + x**2")
            
        Returns:
            Callable that takes numpy array x and returns y values
            
        Raises:
            GraphError: If function cannot be parsed
        """
        if not func_str or not func_str.strip():
            raise GraphError("Empty function")
        
        self._function_str = func_str.strip()
        
        # Prepare the expression for safe evaluation
        expr = self._prepare_expression(self._function_str)
        
        # Create safe namespace
        namespace = {
            **self.FUNCTIONS,
            **self.CONSTANTS,
            'x': None,  # Will be set during evaluation
        }
        
        # Compile the expression
        try:
            code = compile(expr, '<string>', 'eval')
        except SyntaxError as e:
            raise GraphError(f"Syntax error in function: {str(e)}")
        
        def evaluator(x_vals: np.ndarray) -> np.ndarray:
            namespace['x'] = x_vals
            try:
                result = eval(code, {"__builtins__": {}}, namespace)
                # Ensure result is array
                if np.isscalar(result):
                    result = np.full_like(x_vals, result)
                return np.asarray(result, dtype=float)
            except Exception as e:
                raise GraphError(f"Evaluation error: {str(e)}")
        
        self._compiled_func = evaluator
        return evaluator
    
    def _prepare_expression(self, expr: str) -> str:
        """Prepare expression for safe numpy evaluation."""
        # Replace constants
        for const, value in self.CONSTANTS.items():
            expr = expr.replace(const, str(value))
        
        # Handle implicit multiplication
        expr = re.sub(r'(\d)(\()', r'\1*\2', expr)
        expr = re.sub(r'(\))(\d)', r'\1*\2', expr)
        expr = re.sub(r'(\))(\()', r'\1*\2', expr)
        expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)
        expr = re.sub(r'(x)(\()', r'\1*\2', expr)
        expr = re.sub(r'(\))([a-zA-Z])', r'\1*\2', expr)
        
        # Replace ^ with ** for power
        expr = expr.replace('^', '**')
        
        return expr
    
    def generate_plot_data(
        self,
        func_str: str,
        x_min: float = -10,
        x_max: float = 10,
        num_points: Optional[int] = None
    ) -> PlotData:
        """
        Generate plot data for a function over a range.
        
        Args:
            func_str: Function expression in terms of x
            x_min: Minimum x value
            x_max: Maximum x value
            num_points: Number of points to generate (default: self.default_points)
            
        Returns:
            PlotData object with x, y arrays and metadata
        """
        if num_points is None:
            num_points = self.default_points
        
        # Parse function
        evaluator = self.parse_function(func_str)
        
        # Generate x values
        x = np.linspace(x_min, x_max, num_points)
        
        # Evaluate function
        try:
            y = evaluator(x)
        except GraphError:
            raise
        except Exception as e:
            raise GraphError(f"Function evaluation failed: {str(e)}")
        
        # Handle invalid values (NaN, inf)
        valid_mask = np.isfinite(y)
        y_clean = np.where(valid_mask, y, np.nan)
        
        # Calculate y range from valid values
        if np.any(valid_mask):
            y_valid = y[valid_mask]
            y_min = float(np.min(y_valid))
            y_max = float(np.max(y_valid))
        else:
            y_min, y_max = -1, 1
        
        return PlotData(
            x=x,
            y=y_clean,
            valid_mask=valid_mask,
            function_str=func_str,
            x_range=(x_min, x_max),
            y_range=(y_min, y_max)
        )
    
    def evaluate_at(self, x_val: float) -> float:
        """Evaluate the current function at a specific x value."""
        if self._compiled_func is None:
            raise GraphError("No function parsed")
        result = self._compiled_func(np.array([x_val]))
        return float(result[0])
    
    def find_roots(self, x_min: float, x_max: float, num_points: int = 10000) -> List[float]:
        """Find approximate roots (zero crossings) in the given range."""
        if self._compiled_func is None:
            raise GraphError("No function parsed")
        
        x = np.linspace(x_min, x_max, num_points)
        y = self._compiled_func(x)
        
        # Find sign changes
        roots = []
        for i in range(len(x) - 1):
            if np.isfinite(y[i]) and np.isfinite(y[i+1]):
                if y[i] == 0:
                    roots.append(float(x[i]))
                elif y[i] * y[i+1] < 0:
                    # Linear interpolation for better approximation
                    x_root = x[i] - y[i] * (x[i+1] - x[i]) / (y[i+1] - y[i])
                    roots.append(float(x_root))
        
        return roots
    
    def find_extrema(self, x_min: float, x_max: float, num_points: int = 10000) -> List[Tuple[float, float, str]]:
        """Find approximate local extrema (min/max) in the given range."""
        if self._compiled_func is None:
            raise GraphError("No function parsed")
        
        x = np.linspace(x_min, x_max, num_points)
        y = self._compiled_func(x)
        
        extrema = []
        for i in range(1, len(x) - 1):
            if np.isfinite(y[i-1]) and np.isfinite(y[i]) and np.isfinite(y[i+1]):
                if y[i] > y[i-1] and y[i] > y[i+1]:
                    extrema.append((float(x[i]), float(y[i]), 'max'))
                elif y[i] < y[i-1] and y[i] < y[i+1]:
                    extrema.append((float(x[i]), float(y[i]), 'min'))
        
        return extrema
    
    @property
    def current_function(self) -> str:
        """Get the currently parsed function string."""
        return self._function_str


# Convenience function
def plot_function(func_str: str, x_min: float = -10, x_max: float = 10) -> PlotData:
    """Quick function to generate plot data."""
    engine = GraphEngine()
    return engine.generate_plot_data(func_str, x_min, x_max)