"""Animated Button Component with hover, press, and loading states."""

import customtkinter as ctk
import tkinter as tk
from typing import Optional, Callable, Any
from utils.animation import animate_property, ease_out_cubic, ease_in_out_cubic


class AnimatedButton(ctk.CTkButton):
    """Custom button with smooth animations for hover, press, and loading states."""

    def __init__(
        self,
        master,
        text: str = "",
        command: Optional[Callable] = None,
        width: int = 140,
        height: int = 40,
        corner_radius: int = 8,
        font: tuple = None,
        fg_color: str = None,
        hover_color: str = None,
        text_color: str = None,
        border_width: int = 0,
        border_color: str = None,
        icon: Any = None,
        icon_spacing: int = 8,
        loading_text: str = "Loading...",
        animation_duration: int = 150,
        **kwargs
    ):
        self._original_fg = fg_color or ctk.ThemeManager.theme["CTkButton"]["fg_color"]
        self._original_hover = hover_color or ctk.ThemeManager.theme["CTkButton"]["hover_color"]
        self._original_text_color = text_color or ctk.ThemeManager.theme["CTkButton"]["text_color"]
        self._loading_text = loading_text
        self._original_text = text
        self._animation_duration = animation_duration
        self._is_loading = False
        self._icon = icon
        self._icon_spacing = icon_spacing
        self._press_animation_id = None

        super().__init__(
            master,
            text=text,
            command=self._on_click,
            width=width,
            height=height,
            corner_radius=corner_radius,
            font=font,
            fg_color=self._original_fg,
            hover_color=self._original_hover,
            text_color=self._original_text_color,
            border_width=border_width,
            border_color=border_color,
            **kwargs
        )

        self._user_command = command
        self._setup_bindings()

    def _setup_bindings(self):
        self.bind("<Enter>", self._on_enter, add="+")
        self.bind("<Leave>", self._on_leave, add="+")
        self.bind("<Button-1>", self._on_press, add="+")
        self.bind("<ButtonRelease-1>", self._on_release, add="+")

    def _on_enter(self, event):
        if not self._is_loading and self.cget("state") != "disabled":
            self.configure(fg_color=self._original_hover)
            if self._icon:
                self._animate_icon_scale(1.1)

    def _on_leave(self, event):
        if not self._is_loading:
            self.configure(fg_color=self._original_fg)
            if self._icon:
                self._animate_icon_scale(1.0)

    def _on_press(self, event):
        if not self._is_loading and self.cget("state") != "disabled":
            pressed_color = self._darken_color(self._original_hover, 0.15)
            self.configure(fg_color=pressed_color)
            self._animate_scale(0.97)

    def _on_release(self, event):
        if not self._is_loading:
            self.configure(fg_color=self._original_hover if self._is_hovering() else self._original_fg)
            self._animate_scale(1.0)

    def _is_hovering(self) -> bool:
        try:
            x, y = self.winfo_pointerxy()
            widget = self.winfo_containing(x, y)
            return widget == self or (widget and widget.winfo_toplevel() == self.winfo_toplevel() and self in widget.winfo_children())
        except Exception:
            return False

    def _on_click(self):
        if self._user_command and not self._is_loading:
            self._user_command()

    def _animate_scale(self, scale: float):
        if self._press_animation_id:
            self.after_cancel(self._press_animation_id)
        
        def animate_step(current=1.0, target=scale, step=0):
            if step >= 10:
                return
            progress = step / 10
            eased = ease_out_cubic(progress)
            current_scale = current + (target - current) * eased
            # CTkButton doesn't support scale directly, simulate with padding
            self._press_animation_id = self.after(16, lambda: animate_step(current_scale, target, step + 1))
        
        animate_step()

    def _animate_icon_scale(self, scale: float):
        pass

    def _darken_color(self, color, factor: float):
        if isinstance(color, (list, tuple)):
            return [self._darken_color(c, factor) for c in color]
        if isinstance(color, str) and color.startswith("#"):
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            r = max(0, int(r * (1 - factor)))
            g = max(0, int(g * (1 - factor)))
            b = max(0, int(b * (1 - factor)))
            return f"#{r:02x}{g:02x}{b:02x}"
        return color

    def set_loading(self, loading: bool, text: str = None):
        """Set loading state with animated spinner."""
        self._is_loading = loading
        if loading:
            self._original_text = self.cget("text")
            self.configure(text=text or self._loading_text, state="disabled")
            self._start_loading_animation()
        else:
            self.configure(text=self._original_text, state="normal")
            self._stop_loading_animation()

    def _start_loading_animation(self):
        self._loading_dots = 0
        self._animate_loading_dots()

    def _animate_loading_dots(self):
        if not self._is_loading:
            return
        self._loading_dots = (self._loading_dots + 1) % 4
        dots = "." * self._loading_dots
        base_text = (self._loading_text.rstrip(".") if self._loading_text.endswith(".") else self._loading_text)
        self.configure(text=f"{base_text}{dots}")
        self.after(400, self._animate_loading_dots)

    def _stop_loading_animation(self):
        pass

    def configure(self, **kwargs):
        if "fg_color" in kwargs and not self._is_loading:
            self._original_fg = kwargs["fg_color"]
        if "hover_color" in kwargs and not self._is_loading:
            self._original_hover = kwargs["hover_color"]
        if "text_color" in kwargs and not self._is_loading:
            self._original_text_color = kwargs["text_color"]
        super().configure(**kwargs)


class IconButton(AnimatedButton):
    """Icon-only button with tooltip support."""

    def __init__(self, master, icon, tooltip: str = "", size: int = 40, **kwargs):
        self._tooltip = tooltip
        self._tooltip_window = None
        super().__init__(master, text="", width=size, height=size, corner_radius=size//2, icon=icon, **kwargs)
        self.bind("<Enter>", self._show_tooltip, add="+")
        self.bind("<Leave>", self._hide_tooltip, add="+")

    def _show_tooltip(self, event):
        if not self._tooltip:
            return
        x = self.winfo_rootx() + self.winfo_width() // 2
        y = self.winfo_rooty() - 30
        self._tooltip_window = tk.Toplevel(self)
        self._tooltip_window.wm_overrideredirect(True)
        self._tooltip_window.wm_geometry(f"+{x}+{y}")
        label = ctk.CTkLabel(self._tooltip_window, text=self._tooltip, corner_radius=4, padx=8, pady=4)
        label.pack()

    def _hide_tooltip(self, event):
        if self._tooltip_window:
            self._tooltip_window.destroy()
            self._tooltip_window = None
