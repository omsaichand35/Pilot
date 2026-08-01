from __future__ import annotations
import tkinter as tk
from typing import List, Tuple, Optional, Dict, Any
import customtkinter as ctk
from datetime import date, timedelta
import math


class ChartCanvas(tk.Canvas):
    """Interactive chart canvas using Tkinter Canvas with animations."""
    
    def __init__(
        self,
        master,
        width: int = 400,
        height: int = 250,
        bg_color: Optional[str] = None,
        **kwargs
    ):
        self.bg_color = bg_color or ("#ffffff", "#1a1a1a")[ctk.get_appearance_mode() == "Dark"]
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            bg=self.bg_color,
            **kwargs
        )
        
        self.width = width
        self.height = height
        self.padding = {"left": 60, "right": 20, "top": 20, "bottom": 40}
        self.plot_width = width - self.padding["left"] - self.padding["right"]
        self.plot_height = height - self.padding["top"] - self.padding["bottom"]
        
        self.data: List[Tuple[str, float]] = []
        self.max_value = 0
        self.min_value = 0
        self.chart_type = "line"
        self.colors = [
            "#3b82f6", "#10b981", "#f59e0b", "#ef4444",
            "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16"
        ]
        self._animation_progress = 0.0
        self._animating = False
        self._hover_index = -1
        self._tooltip = None
        
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Configure>", self._on_resize)
    
    def set_data(self, data: List[Tuple[str, float]], chart_type: str = "line") -> None:
        """Set chart data and trigger animation."""
        self.data = data
        self.chart_type = chart_type
        
        if data:
            values = [v for _, v in data]
            self.max_value = max(values) if values else 1
            self.min_value = min(values) if values else 0
            # Add 10% padding
            range_val = self.max_value - self.min_value
            self.max_value += range_val * 0.1
            self.min_value -= range_val * 0.1
            if self.min_value < 0 and all(v >= 0 for v in values):
                self.min_value = 0
        else:
            self.max_value = 1
            self.min_value = 0
        
        self._animate_draw()
    
    def _animate_draw(self, duration: int = 800) -> None:
        """Animate chart drawing."""
        if self._animating:
            return
        
        self._animating = True
        self._animation_progress = 0.0
        steps = 40
        step_time = duration // steps
        
        def animate(step: int = 0):
            if step <= steps:
                self._animation_progress = step / steps
                self._draw_chart()
                self.after(step_time, lambda: animate(step + 1))
            else:
                self._animation_progress = 1.0
                self._draw_chart()
                self._animating = False
        
        animate()
    
    def _draw_chart(self) -> None:
        self.delete("all")
        
        if not self.data:
            self._draw_empty_state()
            return
        
        # Draw grid
        self._draw_grid()
        
        # Draw axes
        self._draw_axes()
        
        # Draw chart based on type
        if self.chart_type == "line":
            self._draw_line_chart()
        elif self.chart_type == "bar":
            self._draw_bar_chart()
        elif self.chart_type == "area":
            self._draw_area_chart()
        
        # Draw hover tooltip
        if self._hover_index >= 0 and self._hover_index < len(self.data):
            self._draw_tooltip()
    
    def _draw_empty_state(self) -> None:
        self.create_text(
            self.width // 2, self.height // 2,
            text="No data available",
            fill="#888888",
            font=("Segoe UI", 14)
        )
    
    def _draw_grid(self) -> None:
        grid_color = "#e0e0e0" if ctk.get_appearance_mode() == "Light" else "#333333"
        
        # Horizontal grid lines
        for i in range(6):
            y = self.padding["top"] + (i / 5) * self.plot_height
            self.create_line(
                self.padding["left"], y,
                self.width - self.padding["right"], y,
                fill=grid_color, width=1
            )
            # Y-axis labels
            value = self.max_value - (i / 5) * (self.max_value - self.min_value)
            label = self._format_value(value)
            self.create_text(
                self.padding["left"] - 10, y,
                text=label,
                fill="#888888",
                font=("Segoe UI", 9),
                anchor="e"
            )
    
    def _draw_axes(self) -> None:
        axis_color = "#cccccc" if ctk.get_appearance_mode() == "Light" else "#444444"
        
        # Y-axis
        self.create_line(
            self.padding["left"], self.padding["top"],
            self.padding["left"], self.height - self.padding["bottom"],
            fill=axis_color, width=1
        )
        
        # X-axis
        self.create_line(
            self.padding["left"], self.height - self.padding["bottom"],
            self.width - self.padding["right"], self.height - self.padding["bottom"],
            fill=axis_color, width=1
        )
    
    def _draw_line_chart(self) -> None:
        if len(self.data) < 2:
            return
        
        points = []
        for i, (label, value) in enumerate(self.data):
            x = self.padding["left"] + (i / (len(self.data) - 1)) * self.plot_width
            y = self._value_to_y(value)
            points.extend([x, y])
        
        # Animated line drawing
        if self._animation_progress < 1.0:
            visible_points = int(len(points) * self._animation_progress)
            visible_points -= visible_points % 2  # Ensure even number of coordinates
            if visible_points >= 4:
                points = points[:visible_points]
            else:
                return
        
        # Draw area under line (optional)
        if self.chart_type == "area":
            area_points = points + [
                self.padding["left"] + self.plot_width, self.height - self.padding["bottom"],
                self.padding["left"], self.height - self.padding["bottom"]
            ]
            self.create_polygon(
                area_points,
                fill="#3b82f633",
                outline=""
            )
        
        # Draw line
        self.create_line(
            points,
            fill=self.colors[0],
            width=2,
            smooth=True,
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND
        )
        
        # Draw points
        for i in range(0, len(points), 2):
            x, y = points[i], points[i + 1]
            idx = i // 2
            is_hover = idx == self._hover_index
            
            r = 6 if is_hover else 4
            self.create_oval(
                x - r, y - r, x + r, y + r,
                fill=self.colors[0],
                outline=self.bg_color,
                width=2
            )
    
    def _draw_bar_chart(self) -> None:
        if not self.data:
            return
        
        bar_width = self.plot_width / len(self.data) * 0.7
        spacing = self.plot_width / len(self.data)
        
        for i, (label, value) in enumerate(self.data):
            x_center = self.padding["left"] + (i + 0.5) * spacing
            x1 = x_center - bar_width / 2
            x2 = x_center + bar_width / 2
            y_base = self.height - self.padding["bottom"]
            y_top = self._value_to_y(value)
            
            # Animated bar height
            if self._animation_progress < 1.0:
                y_top = y_base - (y_base - y_top) * self._animation_progress
            
            color = self.colors[i % len(self.colors)]
            is_hover = i == self._hover_index
            
            self.create_rectangle(
                x1, y_top, x2, y_base,
                fill=color,
                outline="",
                tags=f"bar_{i}"
            )
            
            # Value label on top
            if value > 0:
                self.create_text(
                    x_center, y_top - 8,
                    text=self._format_value(value),
                    fill="#888888",
                    font=("Segoe UI", 9),
                    anchor="s"
                )
            
            # X-axis label
            self.create_text(
                x_center, y_base + 16,
                text=label,
                fill="#888888",
                font=("Segoe UI", 9),
                anchor="n"
            )
    
    def _draw_area_chart(self) -> None:
        self.chart_type = "area"
        self._draw_line_chart()
    
    def _value_to_y(self, value: float) -> float:
        if self.max_value == self.min_value:
            return self.height - self.padding["bottom"] - self.plot_height / 2
        ratio = (value - self.min_value) / (self.max_value - self.min_value)
        return self.padding["top"] + (1 - ratio) * self.plot_height
    
    def _format_value(self, value: float) -> str:
        if abs(value) >= 1000000:
            return f"{value/1000000:.1f}M"
        elif abs(value) >= 1000:
            return f"{value/1000:.1f}K"
        elif abs(value) >= 100:
            return f"{value:.0f}"
        elif abs(value) >= 1:
            return f"{value:.1f}"
        else:
            return f"{value:.2f}"
    
    def _draw_tooltip(self) -> None:
        if self._hover_index < 0:
            return
        
        label, value = self.data[self._hover_index]
        x = self.padding["left"] + (self._hover_index / max(1, len(self.data) - 1)) * self.plot_width
        y = self._value_to_y(value)
        
        # Tooltip background
        tooltip_text = f"{label}: {self._format_value(value)}"
        text_width = len(tooltip_text) * 7
        
        tx = max(self.padding["left"], min(x - text_width // 2, self.width - self.padding["right"] - text_width))
        ty = y - 35
        
        self.create_rectangle(
            tx - 6, ty - 6, tx + text_width + 6, ty + 18,
            fill="#1a1a1a" if ctk.get_appearance_mode() == "Dark" else "#ffffff",
            outline=self.colors[0],
            width=1,
            tags="tooltip"
        )
        
        self.create_text(
            tx + text_width // 2, ty + 6,
            text=tooltip_text,
            fill="#ffffff" if ctk.get_appearance_mode() == "Dark" else "#333333",
            font=("Segoe UI", 10, "bold"),
            anchor="center",
            tags="tooltip"
        )
    
    def _on_motion(self, event: tk.Event) -> None:
        if not self.data or self.chart_type != "bar":
            return
        
        # Find which bar is hovered
        spacing = self.plot_width / len(self.data)
        rel_x = event.x - self.padding["left"]
        
        if 0 <= rel_x <= self.plot_width:
            index = int(rel_x / spacing)
            if 0 <= index < len(self.data):
                if index != self._hover_index:
                    self._hover_index = index
                    self._draw_chart()
            else:
                if self._hover_index != -1:
                    self._hover_index = -1
                    self._draw_chart()
        else:
            if self._hover_index != -1:
                self._hover_index = -1
                self._draw_chart()
    
    def _on_leave(self, event: tk.Event) -> None:
        if self._hover_index != -1:
            self._hover_index = -1
            self._draw_chart()
    
    def _on_resize(self, event: tk.Event) -> None:
        self.width = event.width
        self.height = event.height
        self.plot_width = self.width - self.padding["left"] - self.padding["right"]
        self.plot_height = self.height - self.padding["top"] - self.padding["bottom"]
        self._draw_chart()
    
    def update_theme(self) -> None:
        """Update colors when theme changes."""
        self.bg_color = ("#ffffff", "#1a1a1a")[ctk.get_appearance_mode() == "Dark"]
        self.configure(bg=self.bg_color)
        self._draw_chart()


class MultiSeriesChart(ChartCanvas):
    """Chart supporting multiple data series."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.series_data: Dict[str, List[Tuple[str, float]]] = {}
        self.series_colors: Dict[str, str] = {}
    
    def add_series(self, name: str, data: List[Tuple[str, float]], color: Optional[str] = None) -> None:
        """Add a data series."""
        self.series_data[name] = data
        if color:
            self.series_colors[name] = color
        else:
            idx = len(self.series_colors) % len(self.colors)
            self.series_colors[name] = self.colors[idx]
        
        # Update global min/max
        all_values = [v for series in self.series_data.values() for _, v in series]
        if all_values:
            self.max_value = max(all_values) * 1.1
            self.min_value = min(all_values) * 0.9
            if self.min_value < 0 and all(v >= 0 for v in all_values):
                self.min_value = 0
        
        self._animate_draw()
    
    def _draw_chart(self) -> None:
        self.delete("all")
        
        if not self.series_data:
            self._draw_empty_state()
            return
        
        self._draw_grid()
        self._draw_axes()
        
        # Draw each series
        for name, data in self.series_data.items():
            color = self.series_colors.get(name, self.colors[0])
            self._draw_series(data, color, name)
        
        # Draw legend
        self._draw_legend()
    
    def _draw_series(self, data: List[Tuple[str, float]], color: str, name: str) -> None:
        if len(data) < 2:
            return
        
        points = []
        for i, (label, value) in enumerate(data):
            x = self.padding["left"] + (i / (len(data) - 1)) * self.plot_width
            y = self._value_to_y(value)
            points.extend([x, y])
        
        if self._animation_progress < 1.0:
            visible_points = int(len(points) * self._animation_progress)
            if visible_points >= 4:
                points = points[:visible_points]
            else:
                return
        
        self.create_line(
            points,
            fill=color,
            width=2,
            smooth=True,
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND
        )
        
        # Draw points
        for i in range(0, len(points), 2):
            x, y = points[i], points[i + 1]
            self.create_oval(
                x - 3, y - 3, x + 3, y + 3,
                fill=color,
                outline=self.bg_color,
                width=1.5
            )
    
    def _draw_legend(self) -> None:
        x = self.width - self.padding["right"] - 10
        y = self.padding["top"] + 10
        
        for i, (name, color) in enumerate(self.series_colors.items()):
            self.create_rectangle(
                x - 80, y + i * 22, x - 60, y + i * 22 + 12,
                fill=color, outline=""
            )
            self.create_text(
                x - 85, y + i * 22 + 6,
                text=name,
                fill="#888888",
                font=("Segoe UI", 9),
                anchor="e"
            )