"""
Shared UI Styles and Constants

Centralized styling for consistent appearance across tabs.
"""

import tkinter as tk
from tkinter import ttk


# Color palette
COLORS = {
    # Main colors
    'bg_primary': '#1e1e2e',        # Dark background
    'bg_secondary': '#252536',      # Slightly lighter
    'bg_tertiary': '#2d2d44',       # Input backgrounds
    'bg_hover': '#3a3a5c',          # Hover states
    'bg_active': '#4a4a7c',         # Active/pressed states
    
    # Accent colors
    'accent_blue': '#5c8aff',       # Primary accent
    'accent_green': '#5cff8a',      # Success/positive
    'accent_orange': '#ffaa5c',     # Warning
    'accent_red': '#ff5c5c',        # Error/danger
    'accent_purple': '#aa5cff',     # Secondary accent
    
    # Text colors
    'text_primary': '#ffffff',      # Main text
    'text_secondary': '#b0b0c8',    # Secondary text
    'text_muted': '#707090',        # Muted/disabled text
    'text_on_accent': '#ffffff',    # Text on accent backgrounds
    
    # Border colors
    'border_subtle': '#3a3a5c',
    'border_focus': '#5c8aff',
    
    # Calculator button colors
    'btn_number_bg': '#2d2d44',
    'btn_number_hover': '#3a3a5c',
    'btn_number_active': '#4a4a7c',
    'btn_operator_bg': '#3a3a5c',
    'btn_operator_hover': '#4a4a7c',
    'btn_operator_active': '#5a5a8c',
    'btn_function_bg': '#252536',
    'btn_function_hover': '#3a3a5c',
    'btn_function_active': '#4a4a7c',
    'btn_special_bg': '#5c8aff',    # =, Enter
    'btn_special_hover': '#7aa8ff',
    'btn_special_active': '#4a78e8',
    'btn_danger_bg': '#cc4444',     # Clear, Delete
    'btn_danger_hover': '#dd5555',
    'btn_danger_active': '#bb3333',
    
    # Graph colors
    'graph_bg': '#1a1a2e',
    'graph_grid': '#3a3a5c',
    'graph_axis': '#5c8aff',
    'graph_line_1': '#5cff8a',
    'graph_line_2': '#ffaa5c',
    'graph_line_3': '#ff5c5c',
    'graph_line_4': '#aa5cff',
    'graph_line_5': '#5cffff',
    'graph_highlight': '#ffff5c',
}

# Fonts
FONTS = {
    'display_large': ('Segoe UI', 28, 'normal'),
    'display_medium': ('Segoe UI', 20, 'normal'),
    'display_small': ('Segoe UI', 14, 'normal'),
    'button_large': ('Segoe UI', 14, 'bold'),
    'button_medium': ('Segoe UI', 12, 'normal'),
    'button_small': ('Segoe UI', 10, 'normal'),
    'label': ('Segoe UI', 11, 'normal'),
    'label_bold': ('Segoe UI', 11, 'bold'),
    'monospace': ('Consolas', 12, 'normal'),
    'monospace_small': ('Consolas', 10, 'normal'),
    'history': ('Segoe UI', 10, 'normal'),
}

# Dimensions
DIMS = {
    'btn_width': 5,
    'btn_height': 2,
    'btn_padx': 4,
    'btn_pady': 4,
    'display_height': 60,
    'history_width': 200,
    'graph_toolbar_height': 30,
    'input_height': 35,
    'tab_padding': 8,
}

# Button layout for calculator
CALC_BUTTON_LAYOUT = [
    # Row 0: Special functions
    [('C', 'danger'), ('⌫', 'danger'), ('(', 'function'), (')', 'function'), ('^', 'operator')],
    # Row 1: Functions
    [('sin', 'function'), ('cos', 'function'), ('tan', 'function'), ('π', 'function'), ('e', 'function')],
    # Row 2: Functions
    [('asin', 'function'), ('acos', 'function'), ('atan', 'function'), ('log', 'function'), ('ln', 'function')],
    # Row 3: Functions
    [('sinh', 'function'), ('cosh', 'function'), ('tanh', 'function'), ('√', 'function'), ('x²', 'function')],
    # Row 4: Numbers and operators
    [('7', 'number'), ('8', 'number'), ('9', 'number'), ('/', 'operator'), ('DEL', 'danger')],
    # Row 5
    [('4', 'number'), ('5', 'number'), ('6', 'number'), ('*', 'operator'), ('%', 'operator')],
    # Row 6
    [('1', 'number'), ('2', 'number'), ('3', 'number'), ('-', 'operator'), ('ans', 'function')],
    # Row 7
    [('0', 'number'), ('.', 'number'), ('±', 'function'), ('+', 'operator'), ('=', 'special')],
]

# Button style mapping
BUTTON_STYLES = {
    'number': {
        'bg': COLORS['btn_number_bg'],
        'activebackground': COLORS['btn_number_active'],
        'fg': COLORS['text_primary'],
        'font': FONTS['button_medium'],
    },
    'operator': {
        'bg': COLORS['btn_operator_bg'],
        'activebackground': COLORS['btn_operator_active'],
        'fg': COLORS['text_primary'],
        'font': FONTS['button_large'],
    },
    'function': {
        'bg': COLORS['btn_function_bg'],
        'activebackground': COLORS['btn_function_active'],
        'fg': COLORS['accent_blue'],
        'font': FONTS['button_small'],
    },
    'special': {
        'bg': COLORS['btn_special_bg'],
        'activebackground': COLORS['btn_special_active'],
        'fg': COLORS['text_on_accent'],
        'font': FONTS['button_large'],
    },
    'danger': {
        'bg': COLORS['btn_danger_bg'],
        'activebackground': COLORS['btn_danger_active'],
        'fg': COLORS['text_on_accent'],
        'font': FONTS['button_medium'],
    },
}

# Button text replacements for display
BUTTON_DISPLAY_MAP = {
    'π': 'pi',
    'e': 'e',
    '√': 'sqrt(',
    'x²': '**2',
    '^': '**',
    '±': '*-1',
    'ans': 'ans',
    'DEL': 'backspace',
    'C': 'clear',
    '⌫': 'backspace',
    'sin': 'sin(',
    'cos': 'cos(',
    'tan': 'tan(',
    'asin': 'asin(',
    'acos': 'acos(',
    'atan': 'atan(',
    'sinh': 'sinh(',
    'cosh': 'cosh(',
    'tanh': 'tanh(',
    'log': 'log(',
    'ln': 'log(',
}


def apply_theme(root: tk.Tk):
    """Apply global theme to tkinter root."""
    root.configure(bg=COLORS['bg_primary'])
    
    # Configure ttk styles
    style = ttk.Style()
    style.theme_use('clam')
    
    # Notebook (tabs)
    style.configure('TNotebook', background=COLORS['bg_primary'], borderwidth=0)
    style.configure('TNotebook.Tab', 
                    background=COLORS['bg_secondary'],
                    foreground=COLORS['text_secondary'],
                    padding=[16, 8],
                    font=FONTS['label_bold'],
                    borderwidth=0)
    style.map('TNotebook.Tab',
              background=[('selected', COLORS['bg_tertiary']), ('active', COLORS['bg_hover'])],
              foreground=[('selected', COLORS['accent_blue']), ('active', COLORS['text_primary'])])
    
    # Entry
    style.configure('TEntry',
                    fieldbackground=COLORS['bg_tertiary'],
                    foreground=COLORS['text_primary'],
                    bordercolor=COLORS['border_subtle'],
                    lightcolor=COLORS['border_subtle'],
                    darkcolor=COLORS['border_subtle'],
                    insertcolor=COLORS['accent_blue'],
                    font=FONTS['monospace'])
    style.map('TEntry',
              bordercolor=[('focus', COLORS['border_focus'])])
    
    # Button
    style.configure('TButton',
                    background=COLORS['bg_secondary'],
                    foreground=COLORS['text_primary'],
                    borderwidth=0,
                    focuscolor='none',
                    font=FONTS['button_medium'],
                    padding=8)
    style.map('TButton',
              background=[('active', COLORS['bg_hover']), ('pressed', COLORS['bg_active'])],
              foreground=[('active', COLORS['text_primary'])])
    
    # Label
    style.configure('TLabel',
                    background=COLORS['bg_primary'],
                    foreground=COLORS['text_primary'],
                    font=FONTS['label'])
    
    # Frame
    style.configure('TFrame', background=COLORS['bg_primary'])
    style.configure('Card.TFrame', background=COLORS['bg_secondary'], borderwidth=1, relief='solid')
    
    # Scrollbar
    style.configure('Vertical.TScrollbar',
                    background=COLORS['bg_tertiary'],
                    troughcolor=COLORS['bg_primary'],
                    bordercolor=COLORS['bg_primary'],
                    arrowcolor=COLORS['text_secondary'],
                    gripcount=0)
    style.map('Vertical.TScrollbar',
              background=[('active', COLORS['bg_hover'])])


def create_styled_button(parent, text, style_type='number', command=None, **kwargs):
    """Create a consistently styled button."""
    style = BUTTON_STYLES.get(style_type, BUTTON_STYLES['number'])
    
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=style['bg'],
        fg=style['fg'],
        activebackground=style['activebackground'],
        activeforeground=style['fg'],
        font=style['font'],
        borderwidth=0,
        cursor='hand2',
        **kwargs
    )
    
    # Hover effects
    def on_enter(e):
        btn.configure(bg=style['activebackground'])
    def on_leave(e):
        btn.configure(bg=style['bg'])
    
    btn.bind('<Enter>', on_enter)
    btn.bind('<Leave>', on_leave)
    
    return btn


def create_tooltip(widget, text):
    """Create a simple tooltip for a widget."""
    tooltip = None
    
    def show_tooltip(event):
        nonlocal tooltip
        x, y, _, _ = widget.bbox("insert") if hasattr(widget, 'bbox') else (0, 0, 0, 0)
        x += widget.winfo_rootx() + 25
        y += widget.winfo_rooty() + 25
        
        tooltip = tk.Toplevel(widget)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(tooltip, text=text, 
                         bg=COLORS['bg_tertiary'], fg=COLORS['text_primary'],
                         font=FONTS['label'], padx=8, pady=4,
                         borderwidth=1, relief='solid')
        label.pack()
    
    def hide_tooltip(event):
        nonlocal tooltip
        if tooltip:
            tooltip.destroy()
            tooltip = None
    
    widget.bind('<Enter>', show_tooltip)
    widget.bind('<Leave>', hide_tooltip)