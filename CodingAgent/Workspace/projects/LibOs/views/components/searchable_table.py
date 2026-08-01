"""Searchable Table Component with live filtering, sorting, and pagination."""

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from typing import List, Dict, Any, Optional, Callable
from utils.animation import animate_property, ease_out_cubic
import re


class SearchableTable(ctk.CTkFrame):
    """Advanced table with search, filter, sort, and pagination capabilities."""

    def __init__(
        self,
        master,
        columns: List[Dict[str, Any]],
        data: List[Dict[str, Any]] = None,
        height: int = 400,
        page_size: int = 25,
        show_search: bool = True,
        show_pagination: bool = True,
        show_column_picker: bool = True,
        row_click_callback: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(master, **kwargs)

        self._columns = columns
        self._all_data = data or []
        self._filtered_data = self._all_data.copy()
        self._page_size = page_size
        self._current_page = 0
        self._total_pages = 1
        self._sort_column = None
        self._sort_reverse = False
        self._row_click_callback = row_click_callback
        self._search_var = tk.StringVar()
        self._filter_vars = {}
        self._visible_columns = [c["key"] for c in columns if c.get("visible", True)]

        self._setup_ui(height, show_search, show_pagination, show_column_picker)
        self._bind_events()
        self.refresh()

    def _setup_ui(self, height, show_search, show_pagination, show_column_picker):
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=8, pady=8)

        if show_search:
            search_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
            search_frame.pack(side="left", fill="x", expand=True)

            search_icon = ctk.CTkLabel(search_frame, text="🔍", font=ctk.CTkFont(size=16))
            search_icon.pack(side="left", padx=(8, 4))

            self._search_entry = ctk.CTkEntry(
                search_frame,
                textvariable=self._search_var,
                placeholder_text="Search...",
                width=300,
                height=36
            )
            self._search_entry.pack(side="left", fill="x", expand=True)

        if show_column_picker:
            self._column_btn = ctk.CTkButton(
                toolbar,
                text="Columns ▼",
                width=120,
                height=36,
                command=self._show_column_picker
            )
            self._column_btn.pack(side="right", padx=4)

        # Table container
        table_container = ctk.CTkFrame(self)
        table_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Treeview with scrollbars
        tree_frame = ctk.CTkFrame(table_container, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True)

        self._tree = ttk.Treeview(
            tree_frame,
            columns=[c["key"] for c in self._columns if c["key"] in self._visible_columns],
            show="headings",
            selectmode="browse"
        )

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self._tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self._tree.xview)
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Configure columns
        for col in self._columns:
            if col["key"] in self._visible_columns:
                self._tree.heading(
                    col["key"],
                    text=col["title"],
                    command=lambda c=col: self._on_column_click(c)
                )
                self._tree.column(
                    col["key"],
                    width=col.get("width", 120),
                    minwidth=col.get("minwidth", 50),
                    anchor=col.get("anchor", "w"),
                    stretch=col.get("stretch", True)
                )

        # Style
        style = ttk.Style()
        style.configure("Custom.Treeview", rowheight=36, font=("Segoe UI", 11))
        style.configure("Custom.Treeview.Heading", font=("Segoe UI", 11, "bold"))
        self._tree.configure(style="Custom.Treeview")

        # Pagination
        if show_pagination:
            self._pagination_frame = ctk.CTkFrame(self, fg_color="transparent")
            self._pagination_frame.pack(fill="x", padx=8, pady=(0, 8))

            self._prev_btn = ctk.CTkButton(
                self._pagination_frame,
                text="← Prev",
                width=80,
                height=32,
                command=self._prev_page
            )
            self._prev_btn.pack(side="left")

            self._page_label = ctk.CTkLabel(self._pagination_frame, text="Page 1 of 1")
            self._page_label.pack(side="left", padx=16)

            self._next_btn = ctk.CTkButton(
                self._pagination_frame,
                text="Next →",
                width=80,
                height=32,
                command=self._next_page
            )
            self._next_btn.pack(side="left")

            self._page_size_var = tk.StringVar(value=str(self._page_size))
            page_size_menu = ctk.CTkOptionMenu(
                self._pagination_frame,
                values=["10", "25", "50", "100"],
                variable=self._page_size_var,
                width=80,
                command=self._on_page_size_change
            )
            page_size_menu.pack(side="right")

            ctk.CTkLabel(self._pagination_frame, text="Rows per page:").pack(side="right", padx=(0, 8))

        # Status label
        self._status_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11))
        self._status_label.pack(anchor="w", padx=12, pady=(0, 8))

    def _bind_events(self):
        self._search_var.trace_add("write", lambda *args: self._on_search_change())
        self._tree.bind("<Double-1>", self._on_row_double_click)
        self._tree.bind("<ButtonRelease-1>", self._on_row_select)
        self._tree.bind("<Return>", self._on_row_activate)

    def _on_search_change(self):
        self._current_page = 0
        self._apply_filters()

    def _apply_filters(self):
        search_text = self._search_var.get().lower().strip()
        
        self._filtered_data = [
            row for row in self._all_data
            if self._row_matches_search(row, search_text) and self._row_matches_filters(row)
        ]

        if self._sort_column:
            self._filtered_data.sort(
                key=lambda x: self._get_sort_key(x, self._sort_column),
                reverse=self._sort_reverse
            )

        self._total_pages = max(1, (len(self._filtered_data) + self._page_size - 1) // self._page_size)
        self._current_page = min(self._current_page, self._total_pages - 1)
        self._render_page()
        self._update_pagination()
        self._update_status()

    def _row_matches_search(self, row: Dict, search_text: str) -> bool:
        if not search_text:
            return True
        for col in self._columns:
            if col.get("searchable", True):
                value = str(row.get(col["key"], "")).lower()
                if search_text in value:
                    return True
        return False

    def _row_matches_filters(self, row: Dict) -> bool:
        for key, var in self._filter_vars.items():
            if var.get() and str(row.get(key, "")) != var.get():
                return False
        return True

    def _get_sort_key(self, row: Dict, column_key: str):
        value = row.get(column_key, "")
        if isinstance(value, (int, float)):
            return value
        return str(value).lower()

    def _on_column_click(self, column: Dict):
        if not column.get("sortable", True):
            return
        key = column["key"]
        if self._sort_column == key:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_column = key
            self._sort_reverse = False
        self._apply_filters()
        self._update_sort_indicators()

    def _update_sort_indicators(self):
        for col in self._columns:
            if col["key"] in self._visible_columns:
                title = col["title"]
                if self._sort_column == col["key"]:
                    title += " ↓" if self._sort_reverse else " ↑"
                self._tree.heading(col["key"], text=title)

    def _render_page(self):
        self._tree.delete(*self._tree.get_children())
        start = self._current_page * self._page_size
        end = start + self._page_size
        page_data = self._filtered_data[start:end]

        for row in page_data:
            values = [row.get(col["key"], "") for col in self._columns if col["key"] in self._visible_columns]
            self._tree.insert("", "end", values=values, tags=(row.get("id", ""),))

    def _update_pagination(self):
        if hasattr(self, "_page_label"):
            self._page_label.configure(text=f"Page {self._current_page + 1} of {self._total_pages}")
            self._prev_btn.configure(state="normal" if self._current_page > 0 else "disabled")
            self._next_btn.configure(state="normal" if self._current_page < self._total_pages - 1 else "disabled")

    def _update_status(self):
        total = len(self._all_data)
        filtered = len(self._filtered_data)
        if total == filtered:
            self._status_label.configure(text=f"{total} rows")
        else:
            self._status_label.configure(text=f"{filtered} of {total} rows")

    def _prev_page(self):
        if self._current_page > 0:
            self._current_page -= 1
            self._render_page()
            self._update_pagination()

    def _next_page(self):
        if self._current_page < self._total_pages - 1:
            self._current_page += 1
            self._render_page()
            self._update_pagination()

    def _on_page_size_change(self, value: str):
        self._page_size = int(value)
        self._current_page = 0
        self._apply_filters()

    def _on_row_select(self, event):
        selection = self._tree.selection()
        if selection:
            item = self._tree.item(selection[0])
            row_id = item["tags"][0] if item["tags"] else None
            if row_id:
                row_data = next((r for r in self._filtered_data if str(r.get("id")) == str(row_id)), None)
                if row_data and self._row_click_callback:
                    self._row_click_callback(row_data)

    def _on_row_double_click(self, event):
        self._on_row_select(event)

    def _on_row_activate(self, event):
        self._on_row_select(event)

    def _show_column_picker(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Select Columns")
        dialog.geometry("300x400")
        dialog.transient(self)
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="Visible Columns", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=16)

        scroll = ctk.CTkScrollableFrame(dialog)
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        vars_dict = {}
        for col in self._columns:
            var = tk.BooleanVar(value=col["key"] in self._visible_columns)
            vars_dict[col["key"]] = var
            cb = ctk.CTkCheckBox(scroll, text=col["title"], variable=var)
            cb.pack(anchor="w", pady=4, padx=8)

        def apply():
            self._visible_columns = [k for k, v in vars_dict.items() if v.get()]
            self._rebuild_columns()
            dialog.destroy()

        ctk.CTkButton(dialog, text="Apply", command=apply).pack(pady=16)

    def _rebuild_columns(self):
        self._tree.configure(columns=self._visible_columns)
        for col in self._columns:
            if col["key"] in self._visible_columns:
                self._tree.heading(col["key"], text=col["title"])
                self._tree.column(col["key"], width=col.get("width", 120))
            else:
                self._tree.column(col["key"], width=0, stretch=False)
        self._render_page()

    def set_data(self, data: List[Dict[str, Any]]):
        """Set new data and refresh."""
        self._all_data = data
        self._filtered_data = data.copy()
        self._current_page = 0
        self._apply_filters()

    def refresh(self):
        """Refresh the table display."""
        self._apply_filters()

    def get_selected_row(self) -> Optional[Dict]:
        """Get currently selected row data."""
        selection = self._tree.selection()
        if selection:
            item = self._tree.item(selection[0])
            row_id = item["tags"][0] if item["tags"] else None
            if row_id:
                return next((r for r in self._filtered_data if str(r.get("id")) == str(row_id)), None)
        return None

    def add_filter(self, column_key: str, values: List[str]):
        """Add a filter dropdown for a column."""
        pass


class LiveFilterTable(SearchableTable):
    """Table with per-column filter inputs in header."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._filter_entries = {}
        self._create_filter_row()

    def _create_filter_row(self):
        filter_frame = ctk.CTkFrame(self._tree.master, fg_color="transparent")
        filter_frame.grid(row=2, column=0, sticky="ew", pady=(4, 0))

        for col in self._columns:
            if col["key"] in self._visible_columns and col.get("filterable", True):
                entry = ctk.CTkEntry(filter_frame, placeholder_text=f"Filter {col['title']}", width=col.get("width", 120))
                entry.pack(side="left", padx=2)
                entry.bind("<KeyRelease>", lambda e, k=col["key"]: self._on_filter_change(k))
                self._filter_entries[col["key"]] = entry

    def _on_filter_change(self, column_key: str):
        self._current_page = 0
        self._apply_filters()

    def _row_matches_filters(self, row: Dict) -> bool:
        for key, entry in self._filter_entries.items():
            filter_text = entry.get().lower().strip()
            if filter_text and filter_text not in str(row.get(key, "")).lower():
                return False
        return True
