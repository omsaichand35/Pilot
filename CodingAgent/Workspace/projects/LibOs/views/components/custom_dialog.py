from __future__ import annotations
import customtkinter as ctk
import tkinter as tk
from typing import Optional, Callable, Any, Dict
from views.components.animated_button import AnimatedButton


class CustomDialog(ctk.CTkToplevel):
    """Base class for custom animated dialogs with premium UX."""
    
    def __init__(
        self,
        master,
        title: str = "",
        width: int = 400,
        height: int = 300,
        modal: bool = True,
        resizable: bool = False,
        show_close_button: bool = True,
        **kwargs
    ):
        super().__init__(master, **kwargs)
        
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.minsize(width, height)
        self.resizable(resizable, resizable)
        
        self._result: Any = None
        self._callback: Optional[Callable] = None
        self._animating = False
        
        # Center on parent
        self._center_on_parent()
        
        if modal:
            self.transient(master)
            self.grab_set()
        
        # Animation setup
        self.attributes("-alpha", 0.0)
        self._fade_in()
        
        # Close protocol
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # UI setup
        self._setup_ui(show_close_button)
        
        # Bind escape key
        self.bind("<Escape>", lambda e: self._on_close())
        self.focus_set()
    
    def _center_on_parent(self) -> None:
        self.update_idletasks()
        parent = self.master
        if parent:
            px = parent.winfo_rootx()
            py = parent.winfo_rooty()
            pw = parent.winfo_width()
            ph = parent.winfo_height()
            w = self.winfo_width()
            h = self.winfo_height()
            x = px + (pw - w) // 2
            y = py + (ph - h) // 2
            self.geometry(f"+{x}+{y}")
    
    def _fade_in(self, duration: int = 200) -> None:
        steps = 20
        step_duration = duration // steps
        
        def animate(step: int = 0):
            if step <= steps:
                alpha = step / steps
                self.attributes("-alpha", alpha)
                self.after(step_duration, lambda: animate(step + 1))
            else:
                self.attributes("-alpha", 1.0)
        
        animate()
    
    def _fade_out(self, duration: int = 150, callback: Optional[Callable] = None) -> None:
        steps = 15
        step_duration = duration // steps
        
        def animate(step: int = 0):
            if step <= steps:
                alpha = 1.0 - (step / steps)
                self.attributes("-alpha", alpha)
                self.after(step_duration, lambda: animate(step + 1))
            else:
                self.attributes("-alpha", 0.0)
                if callback:
                    callback()
                else:
                    self.destroy()
        
        animate()
    
    def _setup_ui(self, show_close_button: bool) -> None:
        # Main container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header
        self.header_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=(0, 16))
        
        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text=self.title(),
            font=ctk.CTkFont(size=20, weight="bold"),
            anchor="w"
        )
        self.title_label.pack(side="left", fill="x", expand=True)
        
        if show_close_button:
            self.close_btn = AnimatedButton(
                self.header_frame,
                text="✕",
                width=32,
                height=32,
                corner_radius=16,
                font=ctk.CTkFont(size=14),
                command=self._on_close,
                fg_color="transparent",
                hover_color=("#e0e0e0", "#3a3a3a")
            )
            self.close_btn.pack(side="right")
        
        # Content area (to be filled by subclasses)
        self.content_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)
        
        # Button bar
        self.button_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.button_frame.pack(fill="x", pady=(16, 0))
        
    def add_button(
        self,
        text: str,
        command: Callable,
        variant: str = "primary",
        width: int = 100,
        **kwargs
    ) -> AnimatedButton:
        """Add a button to the dialog's button bar."""
        colors = {
            "primary": {
                "fg_color": ctk.ThemeManager.theme["CTkButton"]["fg_color"][1],
                "hover_color": ctk.ThemeManager.theme["CTkButton"]["hover_color"][1],
                "text_color": ctk.ThemeManager.theme["CTkButton"]["text_color"][1]
            },
            "secondary": {
                "fg_color": ("#e0e0e0", "#3a3a3a"),
                "hover_color": ("#d0d0d0", "#4a4a4a"),
                "text_color": ("#333333", "#cccccc")
            },
            "danger": {
                "fg_color": ("#dc3545", "#c82333"),
                "hover_color": ("#c82333", "#bd2130"),
                "text_color": "#ffffff"
            },
            "ghost": {
                "fg_color": "transparent",
                "hover_color": ("#e0e0e0", "#3a3a3a"),
                "text_color": ctk.ThemeManager.theme["CTkButton"]["fg_color"][1]
            }
        }
        
        color_scheme = colors.get(variant, colors["primary"])
        
        btn = AnimatedButton(
            self.button_frame,
            text=text,
            width=width,
            height=36,
            corner_radius=8,
            command=command,
            **color_scheme,
            **kwargs
        )
        btn.pack(side="right", padx=(8, 0))
        return btn
    
    def set_result(self, result: Any) -> None:
        self._result = result
    
    def get_result(self) -> Any:
        return self._result
    
    def set_callback(self, callback: Callable) -> None:
        self._callback = callback
    
    def _on_close(self) -> None:
        if self._animating:
            return
        self._animating = True
        
        def cleanup():
            if self._callback:
                self._callback(self._result)
            self.grab_release()
            self.destroy()
        
        self._fade_out(callback=cleanup)
    
    def close(self, result: Any = None) -> None:
        """Close dialog with a result."""
        self._result = result
        self._on_close()


class ConfirmDialog(CustomDialog):
    """Simple confirmation dialog with Yes/No buttons."""
    
    def __init__(
        self,
        master,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
        cancel_text: str = "Cancel",
        variant: str = "primary",
        **kwargs
    ):
        super().__init__(master, title, width=380, height=180, **kwargs)
        
        # Message
        msg_label = ctk.CTkLabel(
            self.content_frame,
            text=message,
            font=ctk.CTkFont(size=13),
            wraplength=340,
            justify="left"
        )
        msg_label.pack(expand=True, fill="both", pady=10)
        
        # Buttons
        self.add_button(cancel_text, lambda: self.close(False), "ghost", width=100)
        self.add_button(confirm_text, lambda: self.close(True), variant, width=100)


class InputDialog(CustomDialog):
    """Dialog with text input field."""
    
    def __init__(
        self,
        master,
        title: str,
        message: str,
        placeholder: str = "",
        initial_value: str = "",
        validate: Optional[Callable[[str], bool]] = None,
        **kwargs
    ):
        super().__init__(master, title, width=380, height=200, **kwargs)
        
        self.validate = validate
        
        # Message
        msg_label = ctk.CTkLabel(
            self.content_frame,
            text=message,
            font=ctk.CTkFont(size=13),
            wraplength=340,
            justify="left"
        )
        msg_label.pack(anchor="w", pady=(0, 12))
        
        # Input field
        self.entry = ctk.CTkEntry(
            self.content_frame,
            placeholder_text=placeholder,
            width=340,
            height=36,
            font=ctk.CTkFont(size=13)
        )
        self.entry.pack(fill="x")
        self.entry.insert(0, initial_value)
        self.entry.select_range(0, tk.END)
        self.entry.focus_set()
        
        # Buttons
        self.add_button("Cancel", lambda: self.close(None), "ghost", width=100)
        self.confirm_btn = self.add_button("OK", self._on_confirm, "primary", width=100)
        
        self.entry.bind("<Return>", lambda e: self._on_confirm())
    
    def _on_confirm(self) -> None:
        value = self.entry.get().strip()
        if self.validate and not self.validate(value):
            # Shake animation on invalid input
            self._shake_entry()
            return
        self.close(value)
    
    def _shake_entry(self) -> None:
        original_x = self.entry.winfo_x()
        for i, offset in enumerate([-5, 5, -5, 5, 0]):
            self.after(i * 30, lambda o=offset: self.entry.place_configure(x=original_x + o))


class ProgressDialog(CustomDialog):
    """Dialog with progress bar for long-running operations."""
    
    def __init__(
        self,
        master,
        title: str,
        message: str = "Processing...",
        determinate: bool = True,
        **kwargs
    ):
        super().__init__(master, title, width=400, height=160, show_close_button=False, **kwargs)
        
        self.determinate = determinate
        
        # Message
        self.msg_label = ctk.CTkLabel(
            self.content_frame,
            text=message,
            font=ctk.CTkFont(size=13),
            wraplength=360
        )
        self.msg_label.pack(pady=(10, 16))
        
        # Progress bar
        self.progress = ctk.CTkProgressBar(
            self.content_frame,
            width=360,
            height=8,
            corner_radius=4
        )
        self.progress.pack(fill="x", padx=10)
        
        if not determinate:
            self.progress.configure(mode="indeterminate")
            self.progress.start()
        else:
            self.progress.set(0)
        
        # Cancel button
        self.cancel_btn = self.add_button("Cancel", self._on_cancel, "ghost", width=100)
        
        self._cancelled = False
    
    def set_progress(self, value: float, message: Optional[str] = None) -> None:
        """Set progress value (0.0 to 1.0)."""
        if self.determinate:
            self.progress.set(max(0.0, min(1.0, value)))
        if message:
            self.msg_label.configure(text=message)
        self.update_idletasks()
    
    def _on_cancel(self) -> None:
        self._cancelled = True
        self.close(None)
    
    def is_cancelled(self) -> bool:
        return self._cancelled