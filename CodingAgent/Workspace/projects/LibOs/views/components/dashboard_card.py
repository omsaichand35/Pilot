"""Dashboard Card Component with animated counters and trend indicators."""

import customtkinter as ctk
import tkinter as tk
from typing import Optional, Callable, Literal
from utils.animation import animate_property, ease_out_cubic, ease_in_out_cubic


class DashboardCard(ctk.CTkFrame):
    """Animated dashboard card with counter, trend, and action button."""

    def __init__(
        self,
        master,
        title: str,
        value: float = 0,
        subtitle: str = "",
        trend: float = 0,
        trend_label: str = "vs last period",
        icon: str = "",
        icon_color: str = None,
        bg_color: str = None,
        border_color: str = None,
        width: int = 240,
        height: int = 140,
        animation_duration: int = 1000,
        format_func: Callable[[float], str] = None,
        on_click: Callable = None,
        **kwargs
    ):
        self._title = title
        self._target_value = value
        self._current_value = 0
        self._subtitle = subtitle
        self._trend = trend
        self._trend_label = trend_label
        self._icon = icon
        self._icon_color = icon_color or ctk.ThemeManager.theme["CTkButton"]["fg_color"]
        self._animation_duration = animation_duration
        self._format_func = format_func or (lambda x: f"{x:,.0f}" if x == int(x) else f"{x:,.1f}")
        self._on_click = on_click
        self._is_animating = False

        super().__init__(
            master,
            width=width,
            height=height,
            fg_color=bg_color or ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
            border_width=1 if border_color else 0,
            border_color=border_color or ctk.ThemeManager.theme["CTkFrame"]["border_color"],
            corner_radius=12,
            **kwargs
        )
        self.pack_propagate(False)
        self._setup_ui()
        self._animate_counter()

    def _setup_ui(self):
        # Main content
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=16)

        # Top row: icon and trend
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x")

        if self._icon:
            self._icon_label = ctk.CTkLabel(
                top_row,
                text=self._icon,
                font=ctk.CTkFont(size=24),
                text_color=self._icon_color
            )
            self._icon_label.pack(side="left")

        # Trend indicator
        trend_color = "#22c55e" if self._trend >= 0 else "#ef4444"
        trend_icon = "↑" if self._trend >= 0 else "↓"
        self._trend_label_widget = ctk.CTkLabel(
            top_row,
            text=f"{trend_icon} {abs(self._trend):.1f}%",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=trend_color
        )
        self._trend_label_widget.pack(side="right")

        # Value (animated counter)
        self._value_label = ctk.CTkLabel(
            content,
            text=self._format_func(0),
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"]
        )
        self._value_label.pack(anchor="w", pady=(8, 0))

        # Title
        self._title_label = ctk.CTkLabel(
            content,
            text=self._title,
            font=ctk.CTkFont(size=13),
            text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"]
        )
        self._title_label.pack(anchor="w")

        # Subtitle/period
        if self._subtitle:
            self._subtitle_label = ctk.CTkLabel(
                content,
                text=f"{self._trend_label}: {self._subtitle}",
                font=ctk.CTkFont(size=11),
                text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color"]
            )
            self._subtitle_label.pack(anchor="w", pady=(2, 0))

        # Click binding
        if self._on_click:
            self.bind("<Button-1>", lambda e: self._on_click())
            self._value_label.bind("<Button-1>", lambda e: self._on_click())
            self._title_label.bind("<Button-1>", lambda e: self._on_click())
            self.configure(cursor="hand2")

    def _animate_counter(self):
        """Animate counter from 0 to target value."""
        if self._is_animating:
            return
        self._is_animating = True
        start = 0
        end = self._target_value
        duration = self._animation_duration
        steps = 60
        step_time = duration // steps
        increment = (end - start) / steps

        def animate_step(current=start, step=0):
            if step >= steps:
                self._current_value = end
                self._value_label.configure(text=self._format_func(end))
                self._is_animating = False
                return
            self._current_value = current
            self._value_label.configure(text=self._format_func(current))
            self.after(step_time, lambda: animate_step(current + increment, step + 1))

        animate_step()

    def update_value(self, value: float, animate: bool = True):
        """Update the card value with optional animation."""
        self._target_value = value
        if animate:
            self._animate_counter()
        else:
            self._value_label.configure(text=self._format_func(value))

    def update_trend(self, trend: float, label: str = None):
        """Update trend indicator."""
        self._trend = trend
        trend_color = "#22c55e" if trend >= 0 else "#ef4444"
        trend_icon = "↑" if trend >= 0 else "↓"
        self._trend_label_widget.configure(text=f"{trend_icon} {abs(trend):.1f}%", text_color=trend_color)
        if label:
            self._trend_label = label
            if hasattr(self, "_subtitle_label"):
                self._subtitle_label.configure(text=f"{label}: {self._subtitle}")

    def set_loading(self, loading: bool):
        """Show loading state."""
        if loading:
            self._value_label.configure(text="—")
        else:
            self._value_label.configure(text=self._format_func(self._target_value))


class StatCard(DashboardCard):
    """Simplified stat card for grid layouts."""

    def __init__(self, master, title: str, value: float, icon: str = "", **kwargs):
        super().__init__(master, title=title, value=value, icon=icon, height=120, **kwargs)


class ProgressCard(ctk.CTkFrame):
    """Card with progress bar and animated fill."""

    def __init__(
        self,
        master,
        title: str,
        value: float = 0,
        max_value: float = 100,
        subtitle: str = "",
        progress_color: str = None,
        bg_color: str = None,
        width: int = 240,
        height: int = 120,
        animation_duration: int = 800,
        **kwargs
    ):
        self._title = title
        self._target_value = value
        self._max_value = max_value
        self._subtitle = subtitle
        self._progress_color = progress_color or ctk.ThemeManager.theme["CTkProgressBar"]["progress_color"]
        self._animation_duration = animation_duration
        self._current_progress = 0

        super().__init__(
            master,
            width=width,
            height=height,
            fg_color=bg_color or ctk.ThemeManager.theme["CTkFrame"]["fg_color"],
            corner_radius=12,
            **kwargs
        )
        self.pack_propagate(False)
        self._setup_ui()
        self._animate_progress()

    def _setup_ui(self):
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=16)

        # Title and value row
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x")

        ctk.CTkLabel(
            top_row,
            text=self._title,
            font=ctk.CTkFont(size=13),
            text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color_disabled"]
        ).pack(side="left")

        self._value_label = ctk.CTkLabel(
            top_row,
            text=f"{self._target_value:.0f}%",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self._value_label.pack(side="right")

        # Progress bar
        self._progress = ctk.CTkProgressBar(
            content,
            height=8,
            corner_radius=4,
            progress_color=self._progress_color
        )
        self._progress.pack(fill="x", pady=(12, 0))
        self._progress.set(0)

        if self._subtitle:
            ctk.CTkLabel(
                content,
                text=self._subtitle,
                font=ctk.CTkFont(size=11),
                text_color=ctk.ThemeManager.theme["CTkLabel"]["text_color_disabled"]
            ).pack(anchor="w", pady=(8, 0))

    def _animate_progress(self):
        target = min(self._target_value / self._max_value, 1.0)
        steps = 40
        step_time = self._animation_duration // steps
        increment = target / steps

        def animate_step(current=0, step=0):
            if step >= steps:
                self._progress.set(target)
                self._value_label.configure(text=f"{self._target_value:.0f}%")
                return
            self._progress.set(current)
            self._value_label.configure(text=f"{current * self._max_value:.0f}%")
            self.after(step_time, lambda: animate_step(current + increment, step + 1))

        animate_step()

    def update_progress(self, value: float, animate: bool = True):
        self._target_value = min(value, self._max_value)
        if animate:
            self._animate_progress()
        else:
            self._progress.set(self._target_value / self._max_value)
            self._value_label.configure(text=f"{self._target_value:.0f}%")


class ChartCard(ctk.CTkFrame):
    """Card containing a mini chart."""

    def __init__(
        self,
        master,
        title: str,
        chart_type: Literal["line", "bar", "area"] = "line",
        data: list = None,
        width: int = 320,
        height: int = 200,
        **kwargs
    ):
        super().__init__(master, width=width, height=height, corner_radius=12, **kwargs)
        self.pack_propagate(False)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(header, text=title, font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")

        from views.components.chart_canvas import LineChart, BarChart
        chart_class = LineChart if chart_type in ("line", "area") else BarChart
        self._chart = chart_class(self, width=width-32, height=height-60)
        self._chart.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        if data:
            self._chart.set_data(data)

    def update_data(self, data: list):
        self._chart.set_data(data)
