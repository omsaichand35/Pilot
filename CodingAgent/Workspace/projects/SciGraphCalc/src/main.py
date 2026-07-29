"""
SciGraphCalc - Main Application Entry Point

Scientific calculator with interactive graphing capabilities.
"""

import tkinter as tk
from tkinter import ttk
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from src.ui.styles import apply_theme, COLORS, FONTS
from src.ui.calculator_tab import CalculatorTab
from src.ui.graph_tab import GraphTab


class SciGraphCalc(tk.Tk):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        self.title("SciGraphCalc")
        self.geometry("1000x750")
        self.minsize(800, 600)
        
        # Apply theme
        apply_theme(self)
        
        # Set window icon (if available)
        self._set_icon()
        
        # Build UI
        self._build_ui()
        
        # Center window
        self._center_window()
        
        # Bind global shortcuts
        self._bind_shortcuts()
    
    def _set_icon(self):
        """Set window icon."""
        try:
            # Create a simple icon programmatically
            pass
        except Exception:
            pass
    
    def _build_ui(self):
        """Build the main UI with notebook tabs."""
        # Configure grid
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        
        # Create notebook (tabbed interface)
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=0, column=0, sticky='nsew', padx=4, pady=4)
        
        # Create tabs
        self.calculator_tab = CalculatorTab(self.notebook)
        self.graph_tab = GraphTab(self.notebook)
        
        # Add tabs to notebook
        self.notebook.add(self.calculator_tab, text="  Calculator  ")
        self.notebook.add(self.graph_tab, text="  Graph  ")
        
        # Bind tab change event
        self.notebook.bind('<<NotebookTabChanged>>', self._on_tab_change)
        
        # Create menu bar
        self._create_menu()
        
        # Status bar
        self._create_status_bar()
    
    def _create_menu(self):
        """Create application menu bar."""
        menubar = tk.Menu(self, bg=COLORS['bg_secondary'], fg=COLORS['text_primary'],
                          activebackground=COLORS['accent_blue'], activeforeground=COLORS['text_on_accent'],
                          borderwidth=0, font=FONTS['label'])
        self.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0, bg=COLORS['bg_secondary'], fg=COLORS['text_primary'],
                            activebackground=COLORS['accent_blue'], activeforeground=COLORS['text_on_accent'],
                            borderwidth=0, font=FONTS['label'])
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New", accelerator="Ctrl+N", command=self._new_session)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", accelerator="Ctrl+Q", command=self.quit)
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0, bg=COLORS['bg_secondary'], fg=COLORS['text_primary'],
                            activebackground=COLORS['accent_blue'], activeforeground=COLORS['text_on_accent'],
                            borderwidth=0, font=FONTS['label'])
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Copy Result", accelerator="Ctrl+C", command=self._copy_result)
        edit_menu.add_command(label="Paste", accelerator="Ctrl+V", command=self._paste)
        edit_menu.add_separator()
        edit_menu.add_command(label="Clear Calculator", command=self._clear_calculator)
        edit_menu.add_command(label="Clear Graph", command=self._clear_graph)
        edit_menu.add_command(label="Clear All", command=self._clear_all)
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0, bg=COLORS['bg_secondary'], fg=COLORS['text_primary'],
                            activebackground=COLORS['accent_blue'], activeforeground=COLORS['text_on_accent'],
                            borderwidth=0, font=FONTS['label'])
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Calculator", accelerator="Ctrl+1", command=lambda: self._switch_tab(0))
        view_menu.add_command(label="Graph", accelerator="Ctrl+2", command=lambda: self._switch_tab(1))
        view_menu.add_separator()
        view_menu.add_command(label="Toggle History", accelerator="Ctrl+H", command=self._toggle_history)
        
        # Functions menu
        func_menu = tk.Menu(menubar, tearoff=0, bg=COLORS['bg_secondary'], fg=COLORS['text_primary'],
                            activebackground=COLORS['accent_blue'], activeforeground=COLORS['text_on_accent'],
                            borderwidth=0, font=FONTS['label'])
        menubar.add_cascade(label="Functions", menu=func_menu)
        
        # Common functions submenu
        common_funcs = [
            ("sin(x)", "sin(x)"),
            ("cos(x)", "cos(x)"),
            ("tan(x)", "tan(x)"),
            ("x²", "x**2"),
            ("√x", "sqrt(x)"),
            ("eˣ", "exp(x)"),
            ("ln(x)", "log(x)"),
            ("log₁₀(x)", "log10(x)"),
            ("|x|", "abs(x)"),
        ]
        for label, func in common_funcs:
            func_menu.add_command(label=label, command=lambda f=func: self._insert_function(f))
        
        func_menu.add_separator()
        func_menu.add_command(label="Send to Graph", command=self._send_to_graph)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0, bg=COLORS['bg_secondary'], fg=COLORS['text_primary'],
                            activebackground=COLORS['accent_blue'], activeforeground=COLORS['text_on_accent'],
                            borderwidth=0, font=FONTS['label'])
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Keyboard Shortcuts", command=self._show_shortcuts)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _create_status_bar(self):
        """Create bottom status bar."""
        self.status_frame = ttk.Frame(self, style='Card.TFrame')
        self.status_frame.grid(row=1, column=0, sticky='ew', padx=4, pady=(0, 4))
        self.status_frame.columnconfigure(0, weight=1)
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(self.status_frame, textvariable=self.status_var, style='TLabel', font=FONTS['label'])
        status_label.grid(row=0, column=0, padx=12, pady=4, sticky='w')
        
        # Version info
        version_label = ttk.Label(self.status_frame, text="SciGraphCalc v1.0", style='TLabel', font=FONTS['label'], foreground=COLORS['text_muted'])
        version_label.grid(row=0, column=1, padx=12, pady=4, sticky='e')
    
    def _center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def _bind_shortcuts(self):
        """Bind global keyboard shortcuts."""
        self.bind('<Control-n>', lambda e: self._new_session())
        self.bind('<Control-q>', lambda e: self.quit())
        self.bind('<Control-c>', lambda e: self._copy_result())
        self.bind('<Control-v>', lambda e: self._paste())
        self.bind('<Control-1>', lambda e: self._switch_tab(0))
        self.bind('<Control-2>', lambda e: self._switch_tab(1))
        self.bind('<Control-h>', lambda e: self._toggle_history())
        self.bind('<F1>', lambda e: self._show_shortcuts())
    
    def _on_tab_change(self, event):
        """Handle tab change."""
        tab_id = self.notebook.index(self.notebook.select())
        if tab_id == 0:
            self.status_var.set("Calculator mode")
            self.calculator_tab.focus_set()
        elif tab_id == 1:
            self.status_var.set("Graph mode")
            self.graph_tab.focus_set()
    
    def _switch_tab(self, index: int):
        """Switch to specified tab."""
        self.notebook.select(index)
    
    def _toggle_history(self):
        """Toggle calculator history sidebar."""
        if hasattr(self.calculator_tab, '_toggle_history'):
            self.calculator_tab._toggle_history()
    
    def _new_session(self):
        """Start a new session."""
        self.calculator_tab._clear_all()
        self.graph_tab._clear_plot()
        self.status_var.set("New session started")
    
    def _clear_calculator(self):
        """Clear calculator."""
        self.calculator_tab._clear_all()
        self.status_var.set("Calculator cleared")
    
    def _clear_graph(self):
        """Clear graph."""
        self.graph_tab._clear_plot()
        self.status_var.set("Graph cleared")
    
    def _clear_all(self):
        """Clear everything."""
        self._clear_calculator()
        self._clear_graph()
        self.status_var.set("All cleared")
    
    def _copy_result(self):
        """Copy calculator result to clipboard."""
        try:
            result = self.calculator_tab.result_var.get()
            if result and result != "0":
                self.clipboard_clear()
                self.clipboard_append(result)
                self.status_var.set(f"Copied: {result}")
        except Exception:
            pass
    
    def _paste(self):
        """Paste from clipboard to active tab."""
        try:
            text = self.clipboard_get()
            current_tab = self.notebook.index(self.notebook.select())
            if current_tab == 0:
                # Calculator tab - append to expression
                self.calculator_tab._append_to_expression(text)
            elif current_tab == 1:
                # Graph tab - set function
                self.graph_tab.func_var.set(text.strip())
            self.status_var.set("Pasted from clipboard")
        except Exception:
            pass
    
    def _insert_function(self, func: str):
        """Insert a function into the active tab."""
        current_tab = self.notebook.index(self.notebook.select())
        if current_tab == 0:
            self.calculator_tab._append_to_expression(func)
        elif current_tab == 1:
            self.graph_tab.func_var.set(func)
            self.graph_tab._plot_function()
        self.status_var.set(f"Inserted: {func}")
    
    def _send_to_graph(self):
        """Send calculator expression to graph tab."""
        expr = self.calculator_tab.current_expression
        if expr:
            self.graph_tab.func_var.set(expr)
            self._switch_tab(1)
            self.graph_tab._plot_function()
            self.status_var.set(f"Sent to graph: {expr}")
        else:
            self.status_var.set("No expression to send")
    
    def _show_shortcuts(self):
        """Show keyboard shortcuts dialog."""
        shortcuts = """
Keyboard Shortcuts:

Calculator Tab:
  0-9, ., +, -, *, /, ^, %, (, )  - Input
  Enter / =                        - Evaluate
  Backspace                        - Delete last character
  Escape / C                       - Clear
  Up / Down                        - Recall history
  M                                - Memory recall
  P                                - Insert π
  E                                - Insert e

Graph Tab:
  Enter                            - Plot function
  Up / Down                        - Function history
  Ctrl+P                           - Plot
  Ctrl+L                           - Clear plot
  Ctrl+A                           - Auto-scale Y
  Mouse wheel                      - Zoom
  Left drag                        - Pan
  Right drag                       - Zoom rectangle

Global:
  Ctrl+1                           - Switch to Calculator
  Ctrl+2                           - Switch to Graph
  Ctrl+H                           - Toggle history sidebar
  Ctrl+N                           - New session
  Ctrl+C                           - Copy result
  Ctrl+V                           - Paste
  F1                               - Show this help
"""
        dialog = tk.Toplevel(self)
        dialog.title("Keyboard Shortcuts")
        dialog.geometry("500x600")
        dialog.configure(bg=COLORS['bg_primary'])
        dialog.transient(self)
        dialog.grab_set()
        
        text_widget = tk.Text(
            dialog,
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_primary'],
            font=FONTS['monospace'],
            borderwidth=0,
            padx=16,
            pady=16,
            wrap='none'
        )
        text_widget.pack(fill='both', expand=True, padx=8, pady=8)
        text_widget.insert('1.0', shortcuts)
        text_widget.configure(state='disabled')
        
        close_btn = ttk.Button(dialog, text="Close", command=dialog.destroy)
        close_btn.pack(pady=8)
    
    def _show_about(self):
        """Show about dialog."""
        about_text = """SciGraphCalc v1.0

A scientific calculator with interactive graphing
built with Python, tkinter, and matplotlib.

Features:
• Scientific calculator with 40+ functions
• Interactive function plotting
• Zoom, pan, and coordinate display
• Calculation history
• Keyboard shortcuts
• Dark theme

Dependencies:
• matplotlib >= 3.5
• numpy >= 1.21

© 2024 - Open Source
"""
        dialog = tk.Toplevel(self)
        dialog.title("About SciGraphCalc")
        dialog.geometry("400x450")
        dialog.configure(bg=COLORS['bg_primary'])
        dialog.transient(self)
        dialog.grab_set()
        
        text_widget = tk.Text(
            dialog,
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_primary'],
            font=FONTS['label'],
            borderwidth=0,
            padx=16,
            pady=16,
            wrap='word'
        )
        text_widget.pack(fill='both', expand=True, padx=8, pady=8)
        text_widget.insert('1.0', about_text)
        text_widget.configure(state='disabled')
        
        close_btn = ttk.Button(dialog, text="Close", command=dialog.destroy)
        close_btn.pack(pady=8)


def main():
    """Main entry point."""
    app = SciGraphCalc()
    app.mainloop()


if __name__ == "__main__":
    main()