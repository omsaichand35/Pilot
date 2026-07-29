# SciGraphCalc

A scientific calculator with interactive graphing capabilities built with Python tkinter and matplotlib.

## Features

- **Scientific Calculator**: Basic arithmetic, trigonometric, logarithmic, exponential functions, constants (π, e)
- **Interactive Graphing**: Plot mathematical functions with zoom, pan, and real-time updates
- **Keyboard Support**: Full keyboard input for calculator and graph function entry
- **History**: Calculation history with click-to-reuse
- **Multi-tab Interface**: Separate tabs for calculator and graphing

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python src/main.py
```

## Controls

### Calculator Tab
- Click buttons or use keyboard for input
- `Enter` / `=` to evaluate
- `Escape` / `C` to clear
- `Backspace` to delete last character
- Click history items to reuse

### Graph Tab
- Enter function in `y = ` field (e.g., `sin(x)`, `x**2`, `exp(-x)*cos(x)`)
- Press `Enter` or click "Plot" to graph
- Mouse wheel: zoom in/out
- Left drag: pan
- Right drag: zoom rectangle
- Toolbar: home, back, forward, pan, zoom, save