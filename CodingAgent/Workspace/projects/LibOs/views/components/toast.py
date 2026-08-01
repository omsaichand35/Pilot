"""Toast Notification System with animations and queue management."""

import customtkinter as ctk
import tkinter as tk
from typing import Optional, Literal, Callable
from utils.animation import animate_property, ease_out_cubic, ease_in_cubic
from dataclasses import dataclass
from enum import Enum
import time


class ToastType(Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class Toast:
    message: str
    type: ToastType = ToastType.INFO
    duration: int = 4000
    action_text: str = ""
    action_callback: Callable = None
    persistent: bool = False


class ToastContainer(ctk.CTkFrame):
    """Container managing toast notifications with stacking and animations."""

    _instance: Optional["ToastContainer"] = None

    def __new__(cls, master=None, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, master, position: Literal["top-right", "top-left", "bottom-right", "bottom-left", "top-center", "bottom-center"] = "top-right", max_toasts: int = 5, **kwargs):
        if hasattr(self, "_initialized"):
            return
        self._initialized = True

        # Create as toplevel for overlay behavior
        self._toplevel = ctk.CTkToplevel(master)
        self._toplevel.withdraw()
        self._toplevel.overrideredirect(True)
        self._toplevel.attributes("-topmost", True)

        super().__init__(self._toplevel, fg_color="transparent")
        self.pack(fill="both", expand=True, padx=16, pady=16)

        self._position = position
        self._max_toasts = max_toasts
        self._toasts = []
        self._animation_duration = 300

        self._setup_position()
        self._toplevel.deiconify()

    def _setup_position(self):
        self._toplevel.update_idletasks()
        screen_w = self._toplevel.winfo_screenwidth()
        screen_h = self._toplevel.winfo_screenheight()
        
        # Position will be updated in _reposition
        self._reposition()

    def _reposition(self):
        self._toplevel.update_idletasks()
        container_w = self.winfo_reqwidth() or 400
        container_h = self.winfo_reqheight() or 100
        screen_w = self._toplevel.winfo_screenwidth()
        screen_h = self._toplevel.winfo_screenheight()

        margin = 24
        if "right" in self._position:
            x = screen_w - container_w - margin
        elif "left" in self._position:
            x = margin
        else:
            x = (screen_w - container_w) // 2

        if "top" in self._position:
            y = margin
        else:
            y = screen_h - container_h - margin

        self._toplevel.geometry(f"{container_w}x{container_h}+{x}+{y}")

    def show(self, toast: Toast):
        """Add and show a toast notification."""
        if len(self._toasts) >= self._max_toasts:
            self._remove_oldest()

        toast_widget = self._create_toast_widget(toast)
        self._toasts.append((toast, toast_widget))
        toast_widget.pack(fill="x", pady=(0, 8))
        self._animate_in(toast_widget)
        self._reposition()

        if not toast.persistent and toast.duration > 0:
            self._toplevel.after(toast.duration, lambda: self.dismiss(toast_widget))

    def _create_toast_widget(self, toast: Toast) -> ctk.CTkFrame:
        colors = {
            ToastType.INFO: ("#3b82f6", "#dbeafe"),
            ToastType.SUCCESS: ("#22c55e", "#dcfce7"),
            ToastType.WARNING: ("#f59e0b", "#fef3c7"),
            ToastType.ERROR: ("#ef4444", "#fee2e2"),
        }
        icons = {
            ToastType.INFO: "ℹ️",
            ToastType.SUCCESS: "✅",
            ToastType.WARNING: "⚠️",
            ToastType.ERROR: "❌",
        }

        primary, bg = colors[toast.type]
        icon = icons[toast.type]

        frame = ctk.CTkFrame(self, fg_color=bg, border_width=1, border_color=primary, corner_radius=8)

        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=12, pady=10)

        # Icon and message
        msg_frame = ctk.CTkFrame(content, fg_color="transparent")
        msg_frame.pack(fill="x", side="left", expand=True)

        ctk.CTkLabel(msg_frame, text=icon, font=ctk.CTkFont(size=16)).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            msg_frame,
            text=toast.message,
            font=ctk.CTkFont(size=13),
            wraplength=300,
            justify="left"
        ).pack(side="left", fill="x", expand=True)

        # Action button
        if toast.action_text and toast.action_callback:
            btn = ctk.CTkButton(
                content,
                text=toast.action_text,
                width=80,
                height=28,
                font=ctk.CTkFont(size=11),
                fg_color=primary,
                hover_color=primary,
                command=lambda: (toast.action_callback(), self.dismiss(frame))
            )
            btn.pack(side="right", padx=(8, 0))

        # Close button
        if not toast.persistent:
            close_btn = ctk.CTkButton(
                content,
                text="✕",
                width=24,
                height=24,
                font=ctk.CTkFont(size=12),
                fg_color="transparent",
                hover_color=primary,
                text_color=primary,
                command=lambda: self.dismiss(frame)
            )
            close_btn.pack(side="right")

        return frame

    def _animate_in(self, widget: ctk.CTkFrame):
        widget.update_idletasks()
        start_y = -widget.winfo_reqheight()
        widget.place(y=start_y, relwidth=1)
        animate_property(
            widget,
            "y",
            start_y,
            0,
            self._animation_duration,
            ease_out_cubic
        )

    def dismiss(self, widget: ctk.CTkFrame):
        """Dismiss a specific toast."""
        self._animate_out(widget)

    def _animate_out(self, widget: ctk.CTkFrame):
        end_y = -widget.winfo_reqheight()
        animate_property(
            widget,
            "y",
            widget.winfo_y(),
            end_y,
            self._animation_duration,
            ease_in_cubic,
            on_complete=lambda: self._remove_toast(widget)
        )

    def _remove_toast(self, widget: ctk.CTkFrame):
        self._toasts = [(t, w) for t, w in self._toasts if w != widget]
        widget.destroy()
        self._reposition()
        self._reflow()

    def _remove_oldest(self):
        if self._toasts:
            _, widget = self._toasts[0]
            self._animate_out(widget)

    def _reflow(self):
        for i, (_, widget) in enumerate(self._toasts):
            target_y = i * (widget.winfo_reqheight() + 8)
            animate_property(
                widget,
                "y",
                widget.winfo_y(),
                target_y,
                200,
                ease_out_cubic
            )

    def clear_all(self):
        """Dismiss all toasts."""
        for _, widget in self._toasts[:]:
            self._animate_out(widget)


# Global toast functions
_toast_container: Optional[ToastContainer] = None


def init_toast_system(master, **kwargs) -> ToastContainer:
    """Initialize the global toast system."""
    global _toast_container
    _toast_container = ToastContainer(master, **kwargs)
    return _toast_container


def show_toast(
    message: str,
    type: ToastType = ToastType.INFO,
    duration: int = 4000,
    action_text: str = "",
    action_callback: Callable = None,
    persistent: bool = False
):
    """Show a toast notification globally."""
    global _toast_container
    if _toast_container is None:
        # Try to find a root window
        import tkinter as tk
        root = tk._default_root
        if root:
            _toast_container = ToastContainer(root)
        else:
            return
    toast = Toast(message, type, duration, action_text, action_callback, persistent)
    _toast_container.show(toast)


def show_info(message: str, **kwargs):
    show_toast(message, ToastType.INFO, **kwargs)


def show_success(message: str, **kwargs):
    show_toast(message, ToastType.SUCCESS, **kwargs)


def show_warning(message: str, **kwargs):
    show_toast(message, ToastType.WARNING, **kwargs)


def show_error(message: str, **kwargs):
    show_toast(message, ToastType.ERROR, **kwargs)
