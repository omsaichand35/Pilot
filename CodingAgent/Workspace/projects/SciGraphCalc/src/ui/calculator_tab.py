"""
Calculator Tab

Full-featured scientific calculator with history, memory, and keyboard support.
"""

import tkinter as tk
from tkinter import ttk
import math
import re
from typing import Optional, List, Tuple, Union
from src.core.calculator import Calculator, CalculatorError
from src.ui.styles import (
    COLORS, FONTS, DIMS, CALC_BUTTON_LAYOUT, BUTTON_STYLES,
    BUTTON_DISPLAY_MAP, create_styled_button, apply_theme
)


class CalculatorTab(ttk.Frame):
    """Scientific calculator tab."""
    
    def __init__(self, parent):
        super().__init__(parent, style='TFrame')
        self.calculator = Calculator()
        self.current_expression = ""
        self.last_result = 0.0
        self.history_visible = True
        self._build_ui()
        self._bind_keys()
    
    def _build_ui(self):
        """Build the calculator UI."""
        # Main layout: display area + buttons + history sidebar
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        self.rowconfigure(0, weight=1)
        
        # Left panel: display + buttons
        left_panel = ttk.Frame(self, style='TFrame')
        left_panel.grid(row=0, column=0, sticky='nsew', padx=DIMS['tab_padding'], pady=DIMS['tab_padding'])
        left_panel.columnconfigure(0, weight=1)
        left_panel.rowconfigure(1, weight=1)
        
        # Display area
        self._build_display(left_panel)
        
        # Button grid
        self._build_buttons(left_panel)
        
        # Right panel: History sidebar
        self._build_history_sidebar()
        
        # Toggle history button
        self._build_toggle_button()
    
    def _build_display(self, parent):
        """Build the expression display and result display."""
        display_frame = ttk.Frame(parent, style='Card.TFrame')
        display_frame.grid(row=0, column=0, sticky='ew', pady=(0, DIMS['tab_padding']))
        display_frame.columnconfigure(0, weight=1)
        
        # Expression display (shows current expression)
        self.expr_var = tk.StringVar(value="")
        self.expr_display = tk.Entry(
            display_frame,
            textvariable=self.expr_var,
            font=FONTS['display_small'],
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_secondary'],
            insertbackground=COLORS['accent_blue'],
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=COLORS['border_subtle'],
            highlightcolor=COLORS['border_focus'],
            justify='right',
            readonlybackground=COLORS['bg_tertiary'],
            state='readonly'
        )
        self.expr_display.grid(row=0, column=0, sticky='ew', padx=12, pady=(12, 4))
        
        # Result display (shows result)
        self.result_var = tk.StringVar(value="0")
        self.result_display = tk.Entry(
            display_frame,
            textvariable=self.result_var,
            font=FONTS['display_large'],
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_primary'],
            insertbackground=COLORS['accent_blue'],
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=COLORS['border_subtle'],
            highlightcolor=COLORS['border_focus'],
            justify='right',
            readonlybackground=COLORS['bg_tertiary'],
            state='readonly'
        )
        self.result_display.grid(row=1, column=0, sticky='ew', padx=12, pady=(0, 12))
        
        # Memory indicator
        self.memory_var = tk.StringVar(value="")
        self.memory_label = tk.Label(
            display_frame,
            textvariable=self.memory_var,
            font=FONTS['label'],
            bg=COLORS['bg_tertiary'],
            fg=COLORS['accent_orange']
        )
        self.memory_label.grid(row=0, column=1, rowspan=2, padx=12, sticky='e')
    
    def _build_buttons(self, parent):
        """Build the calculator button grid."""
        btn_frame = ttk.Frame(parent, style='TFrame')
        btn_frame.grid(row=1, column=0, sticky='nsew')
        
        # Configure grid
        for i in range(8):
            btn_frame.rowconfigure(i, weight=1)
        for i in range(5):
            btn_frame.columnconfigure(i, weight=1)
        
        self.buttons = {}
        
        for row_idx, row in enumerate(CALC_BUTTON_LAYOUT):
            for col_idx, (text, style_type) in enumerate(row):
                btn = create_styled_button(
                    btn_frame,
                    text=text,
                    style_type=style_type,
                    command=lambda t=text, s=style_type: self._on_button_click(t, s)
                )
                btn.grid(
                    row=row_idx, column=col_idx,
                    sticky='nsew',
                    padx=DIMS['btn_padx'],
                    pady=DIMS['btn_pady']
                )
                self.buttons[text] = btn
    
    def _build_history_sidebar(self):
        """Build the history sidebar."""
        self.history_frame = ttk.Frame(self, style='Card.TFrame', width=DIMS['history_width'])
        self.history_frame.grid(row=0, column=1, sticky='ns', padx=(DIMS['tab_padding'], DIMS['tab_padding']), pady=DIMS['tab_padding'])
        self.history_frame.grid_propagate(False)
        self.history_frame.columnconfigure(0, weight=1)
        self.history_frame.rowconfigure(1, weight=1)
        
        # Header
        header_frame = ttk.Frame(self.history_frame, style='TFrame')
        header_frame.grid(row=0, column=0, sticky='ew', padx=8, pady=8)
        header_frame.columnconfigure(0, weight=1)
        
        ttk.Label(header_frame, text="History", style='TLabel', font=FONTS['label_bold']).grid(row=0, column=0, sticky='w')
        
        clear_hist_btn = ttk.Button(header_frame, text="Clear", command=self._clear_history, width=6)
        clear_hist_btn.grid(row=0, column=1, sticky='e')
        
        # History list with scrollbar
        list_frame = ttk.Frame(self.history_frame, style='TFrame')
        list_frame.grid(row=1, column=0, sticky='nsew', padx=8, pady=(0, 8))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        self.history_listbox = tk.Listbox(
            list_frame,
            bg=COLORS['bg_tertiary'],
            fg=COLORS['text_primary'],
            font=FONTS['history'],
            borderwidth=0,
            highlightthickness=0,
            selectbackground=COLORS['accent_blue'],
            selectforeground=COLORS['text_on_accent'],
            activestyle='none'
        )
        self.history_listbox.grid(row=0, column=0, sticky='nsew')
        
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.history_listbox.yview)
        scrollbar.grid(row=0, column=1, sticky='ns')
        self.history_listbox.configure(yscrollcommand=scrollbar.set)
        
        # Bind double-click to use history item
        self.history_listbox.bind('<Double-Button-1>', self._on_history_double_click)
        self.history_listbox.bind('<Return>', self._on_history_double_click)
    
    def _build_toggle_button(self):
        """Build the history toggle button."""
        self.toggle_btn = ttk.Button(
            self,
            text="◀",
            command=self._toggle_history,
            width=3
        )
        self.toggle_btn.grid(row=0, column=1, sticky='ns', padx=(0, DIMS['tab_padding']), pady=DIMS['tab_padding'])
    
    def _bind_keys(self):
        """Bind keyboard shortcuts."""
        self.bind_all('<Key>', self._on_key_press)
        self.focus_set()
    
    def _on_key_press(self, event):
        """Handle keyboard input."""
        key = event.keysym
        char = event.char
        
        # Ignore if focus is in an entry widget (but not our displays)
        focused = self.focus_get()
        if isinstance(focused, tk.Entry) and focused not in (self.expr_display, self.result_display):
            return
        
        # Number keys and operators
        if char in '0123456789.+-*/()^%':
            self._append_to_expression(char)
        elif key == 'Return' or key == 'equal':
            self._evaluate()
        elif key == 'BackSpace':
            self._backspace()
        elif key == 'Delete' or key == 'Escape':
            self._clear()
        elif key == 'Up':
            self._recall_history(-1)
        elif key == 'Down':
            self._recall_history(1)
        elif key == 'm' or key == 'M':
            self._memory_recall()
        elif key == 'c' or key == 'C':
            self._clear()
        elif key == 'p' or key == 'P':
            self._append_to_expression('pi')
        elif key == 'e' or key == 'E':
            if not (event.state & 0x4):  # Not Ctrl+E
                self._append_to_expression('e')
    
    def _on_button_click(self, text: str, style_type: str):
        """Handle button clicks."""
        if text in ('C', 'clear'):
            self._clear()
        elif text in ('⌫', '⌫', 'DEL', 'backspace'):
            self._backspace()
        elif text == '=':
            self._evaluate()
        elif text == 'ans':
            self._append_to_expression(str(self.last_result))
        elif text == 'π':
            self._append_to_expression('pi')
        elif text == 'e':
            self._append_to_expression('e')
        elif text == '^':
            self._append_to_expression('**')
        elif text == '√':
            self._append_to_expression('sqrt(')
        elif text == 'x²':
            self._append_to_expression('**2')
        elif text == '±':
            self._negate_last_number()
        elif text in BUTTON_DISPLAY_MAP:
            self._append_to_expression(BUTTON_DISPLAY_MAP[text])
        else:
            self._append_to_expression(text)
    
    def _append_to_expression(self, text: str):
        """Append text to the current expression."""
        self.current_expression += text
        self._update_expression_display()
    
    def _negate_last_number(self):
        """Negate the last number in the expression."""
        if not self.current_expression:
            self.current_expression = '-'
        else:
            # Find the last number and negate it
            match = re.search(r'(\d+\.?\d*)$', self.current_expression)
            if match:
                start, end = match.span()
                num = match.group(1)
                self.current_expression = self.current_expression[:start] + f'(-{num})'
            else:
                # If no number at end, just add *-1
                self.current_expression += '*-1'
        self._update_expression_display()
    
    def _backspace(self):
        """Remove last character from expression."""
        if self.current_expression:
            self.current_expression = self.current_expression[:-1]
            self._update_expression_display()
    
    def _clear(self):
        """Clear the current expression and result."""
        self.current_expression = ""
        self.result_var.set("0")
        self._update_expression_display()
    
    def _clear_all(self):
        """Clear everything including history."""
        self._clear()
        self.calculator.clear_history()
        self._update_history_display()
        self.last_result = 0.0
        self.memory_var.set("")
    
    def _evaluate(self):
        """Evaluate the current expression."""
        if not self.current_expression:
            return
        
        try:
            result = self.calculator.evaluate(self.current_expression)
            self.last_result = result
            self.result_var.set(self.calculator.format_result(result))
            
            # Add to history
            self.calculator.history.append((self.current_expression, result))
            self._update_history_display()
            
            # Update expression to show result
            self.current_expression = self.calculator.format_result(result)
            self._update_expression_display()
            
        except CalculatorError as e:
            self.result_var.set(f"Error: {str(e)}")
            self.result_display.configure(fg=COLORS['accent_red'])
            self.after(2000, lambda: self.result_display.configure(fg=COLORS['text_primary']))
        except Exception as e:
            self.result_var.set(f"Error: {str(e)}")
            self.result_display.configure(fg=COLORS['accent_red'])
            self.after(2000, lambda: self.result_display.configure(fg=COLORS['text_primary']))
    
    def _update_expression_display(self):
        """Update the expression display."""
        self.expr_var.set(self.current_expression)
    
    def _update_history_display(self):
        """Update the history listbox."""
        self.history_listbox.delete(0, tk.END)
        history = self.calculator.get_history()
        for expr, result in history:
            result_str = self.calculator.format_result(result) if isinstance(result, float) else str(result)
            self.history_listbox.insert(tk.END, f"{expr} = {result_str}")
        # Scroll to bottom
        if history:
            self.history_listbox.see(tk.END)
    
    def _clear_history(self):
        """Clear calculation history."""
        self.calculator.clear_history()
        self._update_history_display()
    
    def _on_history_double_click(self, event):
        """Use selected history item."""
        selection = self.history_listbox.curselection()
        if selection:
            idx = selection[0]
            history = self.calculator.get_history()
            if idx < len(history):
                expr, result = history[idx]
                self.current_expression = expr
                self._update_expression_display()
    
    def _recall_history(self, direction: int):
        """Recall previous/next history item."""
        history = self.calculator.get_history()
        if not history:
            return
        
        # For simplicity, just use the last item
        if direction < 0:
            expr, _ = history[-1]
            self.current_expression = expr
            self._update_expression_display()
    
    def _memory_store(self):
        """Store current result in memory."""
        try:
            self.last_result = float(self.result_var.get())
            self.memory_var.set("M")
        except ValueError:
            pass
    
    def _memory_recall(self):
        """Recall memory value."""
        if self.memory_var.get():
            self._append_to_expression(str(self.last_result))
    
    def _memory_clear(self):
        """Clear memory."""
        self.last_result = 0.0
        self.memory_var.set("")
    
    def _memory_add(self):
        """Add current result to memory."""
        try:
            self.last_result += float(self.result_var.get())
            self.memory_var.set("M")
        except ValueError:
            pass
    
    def _toggle_history(self):
        """Toggle history sidebar visibility."""
        self.history_visible = not self.history_visible
        if self.history_visible:
            self.history_frame.grid()
            self.toggle_btn.configure(text="◀")
        else:
            self.history_frame.grid_remove()
            self.toggle_btn.configure(text="▶")


# For testing
if __name__ == "__main__":
    root = tk.Tk()
    root.title("SciGraphCalc - Calculator")
    root.geometry("600x700")
    apply_theme(root)
    
    tab = CalculatorTab(root)
    tab.pack(fill='both', expand=True)
    
    root.mainloop()