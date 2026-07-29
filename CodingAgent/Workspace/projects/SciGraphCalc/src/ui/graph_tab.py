"""
Graph Tab

Interactive graphing tab with matplotlib embedding, zoom, pan, and function plotting.
"""

import tkinter as tk
from tkinter import ttk
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.backend_bases import MouseButton
from typing import Optional, List
from src.core.graph_engine import GraphEngine, GraphError, PlotData
from src.ui.styles import (
    COLORS, FONTS, DIMS, apply_theme, create_styled_button
)


class GraphTab(ttk.Frame):
    """Interactive graphing tab with matplotlib embedding."""
    
    def __init__(self, parent):
        super().__init__(parent, style='TFrame')
        self.graph_engine = GraphEngine()
        self.current_plot_data: Optional[PlotData] = None
        self.function_history: List[str] = []
        self.history_index = -1
        self._build_ui()
        self._bind_keys()
    
    def _build_ui(self):
        """Build the graph tab UI."""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        
        # Top toolbar: function input + controls
        self._build_toolbar()
        
        # Main graph area
        self._build_graph_area()
        
        # Bottom status bar
        self._build_status_bar()
    
    def _build_toolbar(self):
        """Build the function input toolbar."""
        toolbar = ttk.Frame(self, style='Card.TFrame')
        toolbar.grid(row=0, column=0, sticky='ew', padx=DIMS['tab_padding'], pady=DIMS['tab_padding'])
        toolbar.columnconfigure(1, weight=1)
        
        # Function label
        ttk.Label(toolbar, text="y =", style='TLabel', font=FONTS['label_bold']).grid(
            row=0, column=0, padx=(12, 4), pady=8, sticky='w'
        )
        
        # Function entry
        self.func_var = tk.StringVar(value="sin(x)")
        self.func_entry = ttk.Entry(
            toolbar,
            textvariable=self.func_var,
            font=FONTS['monospace'],
            style='TEntry'
        )
        self.func_entry.grid(row=0, column=1, sticky='ew', padx=4, pady=8)
        self.func_entry.bind('<Return>', lambda e: self._plot_function())
        self.func_entry.bind('<Up>', self._history_up)
        self.func_entry.bind('<Down>', self._history_down)
        
        # Plot button
        plot_btn = create_styled_button(
            toolbar,
            text="Plot",
            style_type='special',
            command=self._plot_function,
            width=8
        )
        plot_btn.grid(row=0, column=2, padx=4, pady=8)
        
        # Clear button
        clear_btn = create_styled_button(
            toolbar,
            text="Clear",
            style_type='danger',
            command=self._clear_plot,
            width=8
        )
        clear_btn.grid(row=0, column=3, padx=4, pady=8)
        
        # Range controls
        range_frame = ttk.Frame(toolbar, style='TFrame')
        range_frame.grid(row=0, column=4, padx=12, pady=8, sticky='e')
        
        ttk.Label(range_frame, text="X:", style='TLabel', font=FONTS['label']).grid(row=0, column=0, padx=2)
        self.xmin_var = tk.StringVar(value="-10")
        self.xmax_var = tk.StringVar(value="10")
        ttk.Entry(range_frame, textvariable=self.xmin_var, width=6, font=FONTS['monospace_small']).grid(row=0, column=1, padx=2)
        ttk.Label(range_frame, text="to", style='TLabel', font=FONTS['label']).grid(row=0, column=2, padx=2)
        ttk.Entry(range_frame, textvariable=self.xmax_var, width=6, font=FONTS['monospace_small']).grid(row=0, column=3, padx=2)
        
        ttk.Label(range_frame, text="Y:", style='TLabel', font=FONTS['label']).grid(row=0, column=4, padx=(8, 2))
        self.ymin_var = tk.StringVar(value="-5")
        self.ymax_var = tk.StringVar(value="5")
        ttk.Entry(range_frame, textvariable=self.ymin_var, width=6, font=FONTS['monospace_small']).grid(row=0, column=5, padx=2)
        ttk.Label(range_frame, text="to", style='TLabel', font=FONTS['label']).grid(row=0, column=6, padx=2)
        ttk.Entry(range_frame, textvariable=self.ymax_var, width=6, font=FONTS['monospace_small']).grid(row=0, column=7, padx=2)
        
        # Auto-scale button
        auto_btn = create_styled_button(
            range_frame,
            text="Auto",
            style_type='function',
            command=self._auto_scale,
            width=6
        )
        auto_btn.grid(row=0, column=8, padx=4)
        
        # Function history dropdown
        self.history_var = tk.StringVar()
        self.history_combo = ttk.Combobox(
            toolbar,
            textvariable=self.history_var,
            values=[],
            state='readonly',
            width=20,
            font=FONTS['monospace_small']
        )
        self.history_combo.grid(row=0, column=5, padx=8, pady=8)
        self.history_combo.bind('<<ComboboxSelected>>', self._on_history_select)
    
    def _build_graph_area(self):
        """Build the matplotlib graph area."""
        graph_frame = ttk.Frame(self, style='Card.TFrame')
        graph_frame.grid(row=1, column=0, sticky='nsew', padx=DIMS['tab_padding'], pady=(0, DIMS['tab_padding']))
        graph_frame.columnconfigure(0, weight=1)
        graph_frame.rowconfigure(0, weight=1)
        
        # Create matplotlib figure
        self.figure = Figure(figsize=(8, 6), dpi=100, facecolor=COLORS['graph_bg'])
        self.ax = self.figure.add_subplot(111)
        self._configure_plot_style()
        
        # Create canvas
        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky='nsew')
        
        # Add matplotlib toolbar
        toolbar_frame = ttk.Frame(graph_frame, style='TFrame')
        toolbar_frame.grid(row=1, column=0, sticky='ew')
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.update()
        
        # Bind mouse events for coordinate display
        self.canvas.mpl_connect('motion_notify_event', self._on_mouse_move)
        self.canvas.mpl_connect('button_press_event', self._on_mouse_click)
        self.canvas.mpl_connect('scroll_event', self._on_scroll)
        
        # Initial empty plot
        self._draw_empty_plot()
    
    def _configure_plot_style(self):
        """Configure matplotlib plot styling."""
        self.ax.set_facecolor(COLORS['graph_bg'])
        self.ax.tick_params(
            colors=COLORS['text_secondary'],
            labelsize=9,
            grid_color=COLORS['graph_grid'],
            grid_alpha=0.5
        )
        self.ax.spines['bottom'].set_color(COLORS['graph_axis'])
        self.ax.spines['top'].set_color(COLORS['graph_axis'])
        self.ax.spines['left'].set_color(COLORS['graph_axis'])
        self.ax.spines['right'].set_color(COLORS['graph_axis'])
        self.ax.xaxis.label.set_color(COLORS['text_secondary'])
        self.ax.yaxis.label.set_color(COLORS['text_secondary'])
        self.ax.title.set_color(COLORS['text_primary'])
        self.ax.grid(True, color=COLORS['graph_grid'], linestyle='-', linewidth=0.5, alpha=0.5)
        self.ax.axhline(y=0, color=COLORS['graph_axis'], linewidth=1, alpha=0.7)
        self.ax.axvline(x=0, color=COLORS['graph_axis'], linewidth=1, alpha=0.7)
    
    def _draw_empty_plot(self):
        """Draw empty plot with grid."""
        self.ax.clear()
        self._configure_plot_style()
        self.ax.set_xlim(-10, 10)
        self.ax.set_ylim(-5, 5)
        self.ax.set_xlabel('x', fontsize=10)
        self.ax.set_ylabel('y', fontsize=10)
        self.ax.set_title('Enter a function and click Plot', fontsize=11, color=COLORS['text_muted'])
        self.canvas.draw()
    
    def _build_status_bar(self):
        """Build the status bar with coordinates and info."""
        status_frame = ttk.Frame(self, style='Card.TFrame')
        status_frame.grid(row=2, column=0, sticky='ew', padx=DIMS['tab_padding'], pady=(0, DIMS['tab_padding']))
        status_frame.columnconfigure(0, weight=1)
        
        # Coordinate display
        self.coord_var = tk.StringVar(value="x: —, y: —")
        coord_label = ttk.Label(status_frame, textvariable=self.coord_var, style='TLabel', font=FONTS['monospace_small'])
        coord_label.grid(row=0, column=0, padx=12, pady=4, sticky='w')
        
        # Function info
        self.info_var = tk.StringVar(value="Ready")
        info_label = ttk.Label(status_frame, textvariable=self.info_var, style='TLabel', font=FONTS['label'])
        info_label.grid(row=0, column=1, padx=12, pady=4, sticky='e')
        
        # Analysis info (roots, extrema)
        self.analysis_var = tk.StringVar(value="")
        analysis_label = ttk.Label(status_frame, textvariable=self.analysis_var, style='TLabel', font=FONTS['label'], foreground=COLORS['accent_blue'])
        analysis_label.grid(row=0, column=2, padx=12, pady=4, sticky='e')
    
    def _bind_keys(self):
        """Bind keyboard shortcuts."""
        self.bind_all('<Control-p>', lambda e: self._plot_function())
        self.bind_all('<Control-l>', lambda e: self._clear_plot())
        self.bind_all('<Control-a>', lambda e: self._auto_scale())
        self.focus_set()
    
    def _plot_function(self):
        """Plot the current function."""
        func_str = self.func_var.get().strip()
        if not func_str:
            self.info_var.set("Error: Empty function")
            return
        
        try:
            # Parse range
            x_min = float(self.xmin_var.get())
            x_max = float(self.xmax_var.get())
            if x_min >= x_max:
                raise ValueError("X min must be less than X max")
            
            # Generate plot data
            plot_data = self.graph_engine.generate_plot_data(func_str, x_min, x_max)
            self.current_plot_data = plot_data
            
            # Add to history
            if func_str not in self.function_history:
                self.function_history.append(func_str)
                self.history_combo['values'] = self.function_history
                self.history_index = len(self.function_history)
            
            # Plot
            self._draw_plot(plot_data)
            
            # Update status
            self.info_var.set(f"Plotted: y = {func_str}")
            self._analyze_function(plot_data)
            
        except GraphError as e:
            self.info_var.set(f"Error: {str(e)}")
        except ValueError as e:
            self.info_var.set(f"Invalid range: {str(e)}")
        except Exception as e:
            self.info_var.set(f"Error: {str(e)}")
    
    def _draw_plot(self, plot_data: PlotData):
        """Draw the plot on the canvas."""
        self.ax.clear()
        self._configure_plot_style()
        
        # Plot valid points
        x_valid = plot_data.x[plot_data.valid_mask]
        y_valid = plot_data.y[plot_data.valid_mask]
        
        if len(x_valid) > 0:
            color = COLORS['graph_line_1']
            self.ax.plot(x_valid, y_valid, color=color, linewidth=1.5, label=f"y = {plot_data.function_str}")
            self.ax.legend(loc='upper right', fontsize=9, facecolor=COLORS['bg_tertiary'], edgecolor=COLORS['border_subtle'])
        
        # Set axis limits
        if self.ymin_var.get() and self.ymax_var.get():
            try:
                y_min = float(self.ymin_var.get())
                y_max = float(self.ymax_var.get())
                if y_min < y_max:
                    self.ax.set_ylim(y_min, y_max)
                else:
                    self.ax.set_ylim(plot_data.y_range)
            except ValueError:
                self.ax.set_ylim(plot_data.y_range)
        else:
            self.ax.set_ylim(plot_data.y_range)
        
        self.ax.set_xlim(plot_data.x_range)
        self.ax.set_xlabel('x', fontsize=10)
        self.ax.set_ylabel('y', fontsize=10)
        self.ax.set_title(f"y = {plot_data.function_str}", fontsize=11)
        
        self.canvas.draw()
    
    def _clear_plot(self):
        """Clear the current plot."""
        self.current_plot_data = None
        self._draw_empty_plot()
        self.info_var.set("Cleared")
        self.analysis_var.set("")
        self.coord_var.set("x: —, y: —")
    
    def _auto_scale(self):
        """Auto-scale Y axis to fit the function."""
        if self.current_plot_data is None:
            return
        
        y_min, y_max = self.current_plot_data.y_range
        # Add 10% padding
        padding = (y_max - y_min) * 0.1
        if padding == 0:
            padding = 1
        self.ymin_var.set(f"{y_min - padding:.2f}")
        self.ymax_var.set(f"{y_max + padding:.2f}")
        self._draw_plot(self.current_plot_data)
        self.info_var.set("Auto-scaled Y axis")
    
    def _analyze_function(self, plot_data: PlotData):
        """Analyze function for roots and extrema."""
        try:
            roots = self.graph_engine.find_roots(plot_data.x_range[0], plot_data.x_range[1])
            extrema = self.graph_engine.find_extrema(plot_data.x_range[0], plot_data.x_range[1])
            
            parts = []
            if roots:
                roots_str = ", ".join(f"{r:.3f}" for r in roots[:5])
                parts.append(f"Roots: {roots_str}")
            if extrema:
                extrema_str = ", ".join(f"{t}@{x:.3f}" for x, y, t in extrema[:5])
                parts.append(f"Extrema: {extrema_str}")
            
            self.analysis_var.set(" | ".join(parts) if parts else "No roots/extrema found in range")
        except Exception:
            self.analysis_var.set("Analysis unavailable")
    
    def _on_mouse_move(self, event):
        """Handle mouse move for coordinate display."""
        if event.inaxes == self.ax:
            x, y = event.xdata, event.ydata
            if x is not None and y is not None:
                self.coord_var.set(f"x: {x:.4f}, y: {y:.4f}")
        else:
            self.coord_var.set("x: —, y: —")
    
    def _on_mouse_click(self, event):
        """Handle mouse click."""
        if event.button == MouseButton.RIGHT and event.inaxes == self.ax:
            # Right-click context menu could go here
            pass
    
    def _on_scroll(self, event):
        """Handle scroll for zoom."""
        # Handled by matplotlib toolbar
        pass
    
    def _history_up(self, event):
        """Navigate function history up."""
        if self.function_history and self.history_index > 0:
            self.history_index -= 1
            self.func_var.set(self.function_history[self.history_index])
    
    def _history_down(self, event):
        """Navigate function history down."""
        if self.function_history and self.history_index < len(self.function_history) - 1:
            self.history_index += 1
            self.func_var.set(self.function_history[self.history_index])
        elif self.history_index == len(self.function_history) - 1:
            self.history_index = len(self.function_history)
            self.func_var.set("")
    
    def _on_history_select(self, event):
        """Handle history dropdown selection."""
        selected = self.history_var.get()
        if selected:
            self.func_var.set(selected)
            self.history_index = self.function_history.index(selected)


# For testing
if __name__ == "__main__":
    root = tk.Tk()
    root.title("SciGraphCalc - Graph")
    root.geometry("900x700")
    apply_theme(root)
    
    tab = GraphTab(root)
    tab.pack(fill='both', expand=True)
    
    root.mainloop()