import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import numpy as np

# Test calculator core
from src.core.calculator import Calculator, CalculatorError

print("Testing Calculator Core...")
calc = Calculator()

# Test basic arithmetic
assert calc.evaluate("2 + 3") == 5
assert calc.evaluate("10 - 4") == 6
assert calc.evaluate("3 * 4") == 12
assert calc.evaluate("15 / 3") == 5
assert calc.evaluate("2 ** 3") == 8
assert calc.evaluate("10 % 3") == 1

# Test functions
assert abs(calc.evaluate("sin(pi/2)") - 1.0) < 1e-10
assert abs(calc.evaluate("cos(0)") - 1.0) < 1e-10
assert abs(calc.evaluate("sqrt(16)") - 4.0) < 1e-10
assert abs(calc.evaluate("log(e)") - 1.0) < 1e-10
assert abs(calc.evaluate("log10(100)") - 2.0) < 1e-10
assert abs(calc.evaluate("exp(1)") - 2.718281828459045) < 1e-10

# Test constants
assert abs(calc.evaluate("pi") - 3.141592653589793) < 1e-10
assert abs(calc.evaluate("e") - 2.718281828459045) < 1e-10

# Test complex expressions
assert abs(calc.evaluate("2 * sin(pi/2) + 3") - 5.0) < 1e-10
assert abs(calc.evaluate("(2 + 3) * 4") - 20.0) < 1e-10

# Test error handling
try:
    calc.evaluate("1 / 0")
    assert False, "Should have raised error"
except CalculatorError:
    pass

try:
    calc.evaluate("invalid")
    assert False, "Should have raised error"
except CalculatorError:
    pass

print("Calculator Core: ALL TESTS PASSED")

# Test graph engine
from src.core.graph_engine import GraphEngine, GraphError, PlotData

print("\nTesting Graph Engine...")
graph = GraphEngine()

# Test function parsing
func = graph.parse_function("sin(x)")
x_vals = np.array([0, np.pi/2, np.pi])
y_vals = func(x_vals)
assert abs(y_vals[0] - 0) < 1e-10
assert abs(y_vals[1] - 1) < 1e-10
assert abs(y_vals[2] - 0) < 1e-10

# Test plot data generation
plot_data = graph.generate_plot_data("x**2", -5, 5, 100)
assert len(plot_data.x) == 100
assert len(plot_data.y) == 100
assert plot_data.x_range == (-5, 5)
assert plot_data.function_str == "x**2"

# Test complex function
plot_data2 = graph.generate_plot_data("sin(x) * exp(-x/10)", -20, 20, 500)
assert len(plot_data2.x) == 500
assert np.all(np.isfinite(plot_data2.y[plot_data2.valid_mask]))

# Test roots finding
roots = graph.find_roots(-10, 10)
# sin(x) has roots at multiples of pi
assert len(roots) > 0

# Test extrema finding
extrema = graph.find_extrema(-10, 10)
assert len(extrema) > 0

print("Graph Engine: ALL TESTS PASSED")

# Test imports work
print("\nTesting UI Imports...")
from src.ui.styles import COLORS, FONTS, DIMS, apply_theme, create_styled_button
from src.ui.calculator_tab import CalculatorTab
from src.ui.graph_tab import GraphTab

print("UI Imports: SUCCESS")

print("\n" + "="*50)
print("ALL TESTS PASSED - Project is ready to run!")
print("="*50)
print("\nRun with: python src/main.py")