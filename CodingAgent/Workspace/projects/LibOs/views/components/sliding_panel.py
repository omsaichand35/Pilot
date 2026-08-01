"""Sliding Panel Component for navigation drawers and side panels."""

import customtkinter as ctk
import tkinter as tk
from typing import Optional, Callable, Literal
from utils.animation import animate_property, ease_out_cubic, ease_in_cubic


class SlidingPanel(ctk.CTkFrame):
    """Animated sliding panel that can slide from any edge."""

    def __init__(
        self,
        master,
        width: int = 280,
        height: int = None,
        position: Literal["left", "right", "top", "bottom"] = "left",
        animation_duration: int = 300,
        overlay_color: str = "#00000080",
        bg_color: str = None,
        **kwargs
    ):
        self._width = width
        self._height = height
        self._position = position
        self._animation_duration = animation_duration
        self._overlay_color = overlay_color
        self._is_open = False
        self._is_animating = False
        self._overlay = None
        self._content_frame = None
        self._on_open_callback: Optional[Callable] = None
        self._on_close_callback: Optional[Callable] = None

        super().__init__(master, fg_color=bg_color or ctk.ThemeManager.theme["CTkFrame"]["fg_color"], **kwargs)
        self._setup_panel()
        self._hide_panel()

    def _setup_panel(self):
        self._content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._content_frame.pack(fill="both", expand=True)

        if self._position in ("left", "right"):
            self.configure(width=self._width)
            self.pack_propagate(False)
        else:
            self.configure(height=self._height or 200)
            self.pack_propagate(False)

    def _hide_panel(self):
        if self._position == "left":
            self.place(x=-self._width, y=0, relheight=1)
        elif self._position == "right":
            parent_width = self.master.winfo_width() or 1000
            self.place(x=parent_width, y=0, relheight=1)
        elif self._position == "top":
            self.place(x=0, y=-(self._height or 200), relwidth=1)
        elif self._position == "bottom":
            parent_height = self.master.winfo_height() or 600
            self.place(x=0, y=parent_height, relwidth=1)

    def _show_overlay(self):
        if self._overlay:
            return
        self._overlay = ctk.CTkFrame(self.master, fg_color=self._overlay_color, corner_radius=0)
        self._overlay.place(x=0, y=0, relwidth=1, relheight=1)
        self._overlay.lower(self)
        self._overlay.bind("<Button-1>", lambda e: self.close())
        self._overlay.attributes("-alpha", 0)
        animate_property(
            self._overlay,
            "-alpha",
            0,
            0.5,
            self._animation_duration // 2,
            ease_out_cubic
        )

    def _hide_overlay(self):
        if not self._overlay:
            return
        animate_property(
            self._overlay,
            "-alpha",
            0.5,
            0,
            self._animation_duration // 2,
            ease_in_cubic,
            on_complete=lambda: self._overlay.destroy() if self._overlay else None
        )
        self._overlay = None

    def open(self, callback: Optional[Callable] = None):
        """Open the sliding panel with animation."""
        if self._is_open or self._is_animating:
            return
        self._is_animating = True
        self._on_open_callback = callback
        self.lift()
        self._show_overlay()

        start_pos = self._get_start_position()
        end_pos = self._get_end_position()

        def on_complete():
            self._is_open = True
            self._is_animating = False
            if self._on_open_callback:
                self._on_open_callback()

        animate_property(
            self,
            self._get_position_attr(),
            start_pos,
            end_pos,
            self._animation_duration,
            ease_out_cubic,
            on_complete=on_complete
        )

    def close(self, callback: Optional[Callable] = None):
        """Close the sliding panel with animation."""
        if not self._is_open or self._is_animating:
            return
        self._is_animating = True
        self._on_close_callback = callback
        self._hide_overlay()

        start_pos = self._get_end_position()
        end_pos = self._get_start_position()

        def on_complete():
            self._is_open = False
            self._is_animating = False
            self._hide_panel()
            if self._on_close_callback:
                self._on_close_callback()

        animate_property(
            self,
            self._get_position_attr(),
            start_pos,
            end_pos,
            self._animation_duration,
            ease_in_cubic,
            on_complete=on_complete
        )

    def toggle(self):
        """Toggle panel open/closed."""
        if self._is_open:
            self.close()
        else:
            self.open()

    def _get_position_attr(self) -> str:
        return "x" if self._position in ("left", "right") else "y"

    def _get_start_position(self) -> int:
        if self._position == "left":
            return -self._width
        elif self._position == "right":
            return self.master.winfo_width() or 1000
        elif self._position == "top":
            return -(self._height or 200)
        else:
            return self.master.winfo_height() or 600

    def _get_end_position(self) -> int:
        if self._position == "left":
            return 0
        elif self._position == "right":
            return (self.master.winfo_width() or 1000) - self._width
        elif self._position == "top":
            return 0
        else:
            return (self.master.winfo_height() or 600) - (self._height or 200)

    def add_content(self, widget):
        """Add content widget to the panel."""
        widget.pack(in_=self._content_frame, fill="both", expand=True, padx=16, pady=16)
        return widget

    def clear_content(self):
        """Clear all content from the panel."""
        for widget in self._content_frame.winfo_children():
            widget.destroy()

    @property
    def is_open(self) -> bool:
        return self._is_open

    @property
    def content_frame(self) -> ctk.CTkFrame:
        return self._content_frame


class NavigationDrawer(SlidingPanel):
    """Pre-configured navigation drawer with common patterns."""

    def __init__(self, master, width: int = 280, **kwargs):
        super().__init__(master, width=width, position="left", **kwargs)
        self._nav_items = []
        self._build_default_structure()

    def _build_default_structure(self):
        self._header_frame = ctk.CTkFrame(self._content_frame, fg_color="transparent")
        self._header_frame.pack(fill="x", pady=(0, 20))

        self._nav_frame = ctk.CTkScrollableFrame(self._content_frame, fg_color="transparent")
        self._nav_frame.pack(fill="both", expand=True)

        self._footer_frame = ctk.CTkFrame(self._content_frame, fg_color="transparent")
        self._footer_frame.pack(fill="x", pady=(20, 0))

    def set_header(self, widget):
        widget.pack(in_=self._header_frame, fill="x")

    def set_footer(self, widget):
        widget.pack(in_=self._footer_frame, fill="x")

    def add_nav_item(self, text: str, icon=None, command=None, active: bool = False) -> ctk.CTkButton:
        """Add a navigation item."""
        from views.components.animated_button import AnimatedButton
        
        btn = AnimatedButton(
            self._nav_frame,
            text=text,
            command=command,
            width=240,
            height=44,
            corner_radius=8,
            anchor="w",
            font=ctk.CTkFont(size=14),
            fg_color="transparent",
            hover_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"]
        )
        btn.pack(fill="x", pady=2)
        if active:
            btn.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"])
        self._nav_items.append(btn)
        return btn

    def set_active_item(self, index: int):
        for i, btn in enumerate(self._nav_items):
            if i == index:
                btn.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"])
            else:
                btn.configure(fg_color="transparent")
