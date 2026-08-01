"""Toast notification system."""
import threading
import time
from enum import Enum
from typing import Optional, Callable, List
from dataclasses import dataclass, field
import customtkinter as ctk
import tkinter as tk


class ToastType(Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class Toast:
    """Toast notification data."""
    message: str
    toast_type: ToastType = ToastType.INFO
    duration_ms: int = 3000
    action_text: Optional[str] = None
    action_callback: Optional[Callable[[], None]] = None
    dismissible: bool = True
    _id: int = field(default=0, init=False)


class ToastManager:
    """Manages toast notifications with a container widget."""
    
    _instance: Optional["ToastManager"] = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, parent: Optional[ctk.CTk] = None):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        
        self.parent = parent
        self.toasts: List[Toast] = []
        self._container: Optional[ctk.CTkFrame] = None
        self._toast_widgets: List[ctk.CTkFrame] = []
        self._next_id = 1
        self._lock = threading.Lock()
    
    def set_parent(self, parent: ctk.CTk) -> None:
        """Set parent window for toast container."""
        self.parent = parent
        self._create_container()
    
    def _create_container(self) -> None:
        """Create toast container widget."""
        if self._container:
            return
        
        self._container = ctk.CTkFrame(self.parent, fg_color="transparent")
        self._container.place(relx=1.0, rely=1.0, anchor="se", x=-20, y=-20)
        self._container.lift()
    
    def show(self, 
             message: str,
             toast_type: ToastType = ToastType.INFO,
             duration_ms: int = 3000,
             action_text: Optional[str] = None,
             action_callback: Optional[Callable[[], None]] = None,
             dismissible: bool = True) -> int:
        """Show a toast notification."""
        if not self.parent:
            return 0
        
        toast = Toast(
            message=message,
            toast_type=toast_type,
            duration_ms=duration_ms,
            action_text=action_text,
            action_callback=action_callback,
            dismissible=dismissible
        )
        toast._id = self._next_id
        self._next_id += 1
        
        with self._lock:
            self.toasts.append(toast)
        
        # Schedule UI update on main thread
        self.parent.after(0, lambda: self._render_toast(toast))
        
        # Auto-dismiss
        if duration_ms > 0:
            self.parent.after(duration_ms, lambda: self.dismiss(toast._id))
        
        return toast._id
    
    def _render_toast(self, toast: Toast) -> None:
        """Render toast widget."""
        if not self._container:
            self._create_container()
        
        # Color scheme per type
        colors = {
            ToastType.INFO: ("#3B82F6", "#1E40AF"),
            ToastType.SUCCESS: ("#22C55E", "#166534"),
            ToastType.WARNING: ("#F59E0B", "#92400E"),
            ToastType.ERROR: ("#EF4444", "#991B1B"),
        }
        bg_color, hover_color = colors.get(toast.toast_type, colors[ToastType.INFO])
        
        frame = ctk.CTkFrame(
            self._container,
            fg_color=bg_color,
            corner_radius=8,
            border_width=0
        )
        frame.pack(fill="x", pady=(0, 8), padx=8, anchor="e")
        
        # Message label
        label = ctk.CTkLabel(
            frame,
            text=toast.message,
            text_color="white",
            font=ctk.CTkFont(size=13),
            wraplength=300,
            justify="left"
        )
        label.pack(side="left", padx=16, pady=12)
        
        # Action button
        if toast.action_text and toast.action_callback:
            btn = ctk.CTkButton(
                frame,
                text=toast.action_text,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color="transparent",
                text_color="white",
                hover_color=hover_color,
                height=28,
                command=lambda: self._on_action(toast)
            )
            btn.pack(side="right", padx=(0, 12), pady=8)
        
        # Close button
        if toast.dismissible:
            close_btn = ctk.CTkButton(
                frame,
                text="✕",
                width=24,
                height=24,
                fg_color="transparent",
                text_color="white",
                hover_color=hover_color,
                font=ctk.CTkFont(size=12),
                command=lambda: self.dismiss(toast._id)
            )
            close_btn.pack(side="right", padx=(0, 8), pady=8)
        
        # Store reference
        toast._widget = frame
        self._toast_widgets.append(frame)
        
        # Animate in
        self._animate_in(frame)
    
    def _animate_in(self, widget: ctk.CTkFrame) -> None:
        """Animate toast sliding in."""
        widget.update_idletasks()
        start_x = widget.winfo_width() + 50
        widget.place(x=start_x, y=0, anchor="ne")
        
        def animate(step: int = 0):
            if step >= 10:
                widget.place(x=0, y=0, anchor="ne")
                return
            progress = step / 10.0
            eased = 1 - (1 - progress) ** 3
            x = int(start_x * (1 - eased))
            widget.place(x=x, y=0, anchor="ne")
            widget.after(16, lambda: animate(step + 1))
        
        animate()
    
    def _animate_out(self, widget: ctk.CTkFrame, callback: Callable) -> None:
        """Animate toast sliding out."""
        start_x = 0
        end_x = widget.winfo_width() + 50
        
        def animate(step: int = 0):
            if step >= 10:
                widget.destroy()
                callback()
                return
            progress = step / 10.0
            eased = progress ** 3
            x = int(start_x + (end_x - start_x) * eased)
            widget.place(x=x, y=0, anchor="ne")
            widget.after(16, lambda: animate(step + 1))
        
        animate()
    
    def _on_action(self, toast: Toast) -> None:
        """Handle action button click."""
        if toast.action_callback:
            try:
                toast.action_callback()
            except Exception:
                pass
        self.dismiss(toast._id)
    
    def dismiss(self, toast_id: int) -> bool:
        """Dismiss a specific toast."""
        with self._lock:
            toast = next((t for t in self.toasts if t._id == toast_id), None)
            if not toast:
                return False
            self.toasts.remove(toast)
        
        if hasattr(toast, '_widget') and toast._widget.winfo_exists():
            def cleanup():
                if toast._widget in self._toast_widgets:
                    self._toast_widgets.remove(toast._widget)
                self._reflow()
            self._animate_out(toast._widget, cleanup)
        return True
    
    def dismiss_all(self) -> None:
        """Dismiss all toasts."""
        with self._lock:
            toasts = self.toasts.copy()
            self.toasts.clear()
        
        for toast in toasts:
            if hasattr(toast, '_widget') and toast._widget.winfo_exists():
                toast._widget.destroy()
        self._toast_widgets.clear()
    
    def _reflow(self) -> None:
        """Re-flow remaining toasts."""
        # In a real implementation, this would animate remaining toasts to fill gaps
        pass


# Global instance and convenience function
_toast_manager = ToastManager()

def show_toast(message: str, toast_type: ToastType = ToastType.INFO, **kwargs) -> int:
    """Convenience function to show toast."""
    return _toast_manager.show(message, toast_type, **kwargs)

def set_toast_parent(parent: ctk.CTk) -> None:
    """Set parent for global toast manager."""
    _toast_manager.set_parent(parent)

def get_toast_manager() -> ToastManager:
    """Get global toast manager instance."""
    return _toast_manager