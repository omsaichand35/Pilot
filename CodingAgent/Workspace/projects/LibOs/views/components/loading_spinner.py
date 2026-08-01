from __future__ import annotations
import customtkinter as ctk
import tkinter as tk
from typing import Optional, Literal
import math


class LoadingSpinner(ctk.CTkFrame):
    """Animated loading spinner with multiple styles and sizes."""
    
    def __init__(
        self,
        master,
        size: int = 32,
        style: Literal["spinner", "dots", "pulse", "bars"] = "spinner",
        color: Optional[str] = None,
        bg_color: Optional[str] = None,
        speed: float = 1.0,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.size = size
        self.style = style
        self.color = color or ctk.ThemeManager.theme["CTkButton"]["fg_color"][1]
        self.bg_color = bg_color
        self.speed = speed
        self._running = False
        self._animation_id: Optional[str] = None
        self._angle = 0
        self._dot_phase = 0
        
        self.canvas = tk.Canvas(
            self,
            width=size,
            height=size,
            highlightthickness=0,
            bg=self._get_bg_color()
        )
        self.canvas.pack()
        
        if bg_color:
            self.configure(fg_color=bg_color)
    
    def _get_bg_color(self) -> str:
        if self.bg_color:
            return self.bg_color
        try:
            return ctk.ThemeManager.theme["CTkFrame"]["fg_color"][1]
        except Exception:
            return "#2b2b2b"
    
    def start(self) -> None:
        """Start the spinner animation."""
        if self._running:
            return
        self._running = True
        self._animate()
    
    def stop(self) -> None:
        """Stop the spinner animation."""
        self._running = False
        if self._animation_id:
            self.after_cancel(self._animation_id)
            self._animation_id = None
        self.canvas.delete("all")
    
    def _animate(self) -> None:
        if not self._running:
            return
        
        self.canvas.delete("all")
        center = self.size // 2
        radius = (self.size - 8) // 2
        
        if self.style == "spinner":
            self._draw_spinner(center, radius)
            self._angle = (self._angle + 15 * self.speed) % 360
        elif self.style == "dots":
            self._draw_dots(center, radius)
            self._dot_phase = (self._dot_phase + 0.15 * self.speed) % (2 * math.pi)
        elif self.style == "pulse":
            self._draw_pulse(center, radius)
            self._dot_phase = (self._dot_phase + 0.1 * self.speed) % (2 * math.pi)
        elif self.style == "bars":
            self._draw_bars(center, radius)
            self._dot_phase = (self._dot_phase + 0.2 * self.speed) % (2 * math.pi)
        
        self._animation_id = self.after(16, self._animate)
    
    def _draw_spinner(self, center: int, radius: int) -> None:
        for i in range(12):
            angle = math.radians(self._angle - i * 30)
            alpha = 1.0 - (i / 12) * 0.8
            r = int(radius * (0.6 + 0.4 * alpha))
            x = center + r * math.cos(angle)
            y = center + r * math.sin(angle)
            size = max(2, int(4 * alpha))
            color = self._adjust_alpha(self.color, alpha)
            self.canvas.create_oval(
                x - size, y - size, x + size, y + size,
                fill=color, outline=color
            )
    
    def _draw_dots(self, center: int, radius: int) -> None:
        for i in range(3):
            phase = self._dot_phase - i * 0.5
            y_offset = math.sin(phase) * (radius * 0.3)
            alpha = 0.4 + 0.6 * (math.sin(phase) + 1) / 2
            color = self._adjust_alpha(self.color, alpha)
            dot_size = max(3, int(6 * alpha))
            self.canvas.create_oval(
                center - dot_size + (i - 1) * 16,
                center - dot_size + y_offset,
                center + dot_size + (i - 1) * 16,
                center + dot_size + y_offset,
                fill=color, outline=color
            )
    
    def _draw_pulse(self, center: int, radius: int) -> None:
        for i in range(3):
            phase = self._dot_phase - i * 0.8
            scale = 0.3 + 0.7 * (math.sin(phase) + 1) / 2
            alpha = 0.3 + 0.7 * (math.sin(phase) + 1) / 2
            r = int(radius * scale)
            color = self._adjust_alpha(self.color, alpha)
            self.canvas.create_oval(
                center - r, center - r, center + r, center + r,
                outline=color, width=2
            )
    
    def _draw_bars(self, center: int, radius: int) -> None:
        bar_width = 4
        for i in range(5):
            phase = self._dot_phase - i * 0.4
            height = int(radius * (0.3 + 0.7 * (math.sin(phase) + 1) / 2))
            alpha = 0.3 + 0.7 * (math.sin(phase) + 1) / 2
            color = self._adjust_alpha(self.color, alpha)
            x = center - 24 + i * 12
            self.canvas.create_rectangle(
                x - bar_width // 2, center - height // 2,
                x + bar_width // 2, center + height // 2,
                fill=color, outline=color
            )
    
    def _adjust_alpha(self, color: str, alpha: float) -> str:
        """Adjust color alpha (simplified for tkinter)."""
        if color.startswith("#") and len(color) == 7:
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            bg = self._get_bg_color()
            if bg.startswith("#") and len(bg) == 7:
                br = int(bg[1:3], 16)
                bg_g = int(bg[3:5], 16)
                bb = int(bg[5:7], 16)
                r = int(r * alpha + br * (1 - alpha))
                g = int(g * alpha + bg_g * (1 - alpha))
                b = int(b * alpha + bb * (1 - alpha))
                return f"#{r:02x}{g:02x}{b:02x}"
        return color


class LoadingOverlay(ctk.CTkFrame):
    """Full-screen loading overlay with spinner and message."""
    
    def __init__(
        self,
        master,
        message: str = "Loading...",
        spinner_style: str = "spinner",
        spinner_size: int = 48,
        **kwargs
    ):
        super().__init__(master, fg_color=("#ffffffcc", "#000000cc"), **kwargs)
        self.message = message
        
        self.spinner = LoadingSpinner(
            self,
            size=spinner_size,
            style=spinner_style,
            color=ctk.ThemeManager.theme["CTkButton"]["fg_color"][1]
        )
        self.spinner.place(relx=0.5, rely=0.45, anchor="center")
        
        self.label = ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=14, weight="normal"),
            text_color=("#333333", "#cccccc")
        )
        self.label.place(relx=0.5, rely=0.58, anchor="center")
        
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lower()
        self.spinner.start()
    
    def show(self) -> None:
        self.lift()
        self.spinner.start()
    
    def hide(self) -> None:
        self.spinner.stop()
        self.lower()
    
    def set_message(self, message: str) -> None:
        self.message = message
        self.label.configure(text=message)