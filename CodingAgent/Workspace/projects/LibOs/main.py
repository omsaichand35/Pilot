import os
import sys

# Ensure the LibOs project root is in the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk

from views.components import (
    AnimatedButton,
    SlidingPanel,
    DashboardCard,
    ChartCanvas,
    SearchableTable
)

class MainApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("LibraryManager Pro")
        self.geometry("1100x700")
        self.minsize(800, 600)
        
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self._setup_top_bar()
        self._setup_main_content()
        self._setup_sidebar()
        
        self.show_dashboard()

    def _setup_top_bar(self):
        self.top_bar = ctk.CTkFrame(self, height=50, corner_radius=0)
        self.top_bar.grid(row=0, column=0, sticky="ew")
        self.top_bar.pack_propagate(False)
        
        self.menu_btn = AnimatedButton(
            self.top_bar, 
            text="☰", 
            width=40, 
            height=40,
            command=self.toggle_sidebar
        )
        self.menu_btn.pack(side="left", padx=10, pady=5)
        
        self.title_label = ctk.CTkLabel(
            self.top_bar, 
            text="LibOs - Library Manager", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.title_label.pack(side="left", padx=10)

    def _setup_sidebar(self):
        # We need to master it to self to overlay correctly
        self.sidebar = SlidingPanel(self, width=250, position="left")
        
        title = ctk.CTkLabel(
            self.sidebar._content_frame, 
            text="Menu", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title.pack(pady=20, padx=20, anchor="w")
        
        # Navigation Buttons
        nav_items = ["Dashboard", "Books", "Members", "Borrowing", "Reports", "Settings"]
        for item in nav_items:
            btn = AnimatedButton(
                self.sidebar._content_frame,
                text=item,
                anchor="w",
                height=40,
                command=lambda p=item: self.navigate(p)
            )
            btn.pack(fill="x", padx=10, pady=5)

    def _setup_main_content(self):
        self.main_content = ctk.CTkFrame(self, fg_color="transparent")
        self.main_content.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        self.main_content.grid_rowconfigure(0, weight=1)
        self.main_content.grid_columnconfigure(0, weight=1)
        
        self.current_view = None

    def toggle_sidebar(self):
        if self.sidebar._is_open:
            self.sidebar.close()
        else:
            self.sidebar.open()

    def navigate(self, page_name: str):
        self.sidebar.close()
        
        if self.current_view:
            self.current_view.destroy()
            
        if page_name == "Dashboard":
            self.show_dashboard()
        else:
            self.show_placeholder(page_name)

    def show_placeholder(self, title: str):
        self.current_view = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.current_view.grid(row=0, column=0, sticky="nsew")
        
        label = ctk.CTkLabel(
            self.current_view, 
            text=f"{title} View (Under Construction)", 
            font=ctk.CTkFont(size=28, weight="bold")
        )
        label.pack(expand=True)

    def show_dashboard(self):
        self.current_view = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.current_view.grid(row=0, column=0, sticky="nsew")
        self.current_view.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.current_view.grid_rowconfigure(1, weight=1)
        
        # Top Cards
        cards_data = [
            ("Total Books", 12450, "Up 5%"),
            ("Active Members", 850, "Up 12%"),
            ("Overdue", 42, "Action Needed"),
            ("Today's Borrows", 112, "Normal")
        ]
        
        for i, (title, val, sub) in enumerate(cards_data):
            card = DashboardCard(
                self.current_view, 
                title=title, 
                value=val, 
                subtitle=sub
            )
            card.grid(row=0, column=i, padx=10, pady=(0, 20), sticky="ew")
            
        # Main Dashboard Layout Frame
        bottom_frame = ctk.CTkFrame(self.current_view, fg_color="transparent")
        bottom_frame.grid(row=1, column=0, columnspan=4, sticky="nsew")
        bottom_frame.grid_columnconfigure(0, weight=2)
        bottom_frame.grid_columnconfigure(1, weight=3)
        bottom_frame.grid_rowconfigure(0, weight=1)
        
        # Chart placeholder
        chart_frame = ctk.CTkFrame(bottom_frame)
        chart_frame.grid(row=0, column=0, sticky="nsew", padx=(10, 10))
        
        chart_label = ctk.CTkLabel(chart_frame, text="Circulation Trends", font=ctk.CTkFont(size=16, weight="bold"))
        chart_label.pack(pady=10)
        
        chart = ChartCanvas(chart_frame, width=300, height=200)
        chart.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Add some dummy data to chart
        chart.set_data([("Mon", 40), ("Tue", 55), ("Wed", 30), ("Thu", 70), ("Fri", 90)])
        
        # Table placeholder
        table_frame = ctk.CTkFrame(bottom_frame)
        table_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 10))
        
        table_label = ctk.CTkLabel(table_frame, text="Recent Activity", font=ctk.CTkFont(size=16, weight="bold"))
        table_label.pack(pady=10)
        
        table = SearchableTable(
            table_frame, 
            columns=[
                {"key": "User", "title": "User", "width": 100},
                {"key": "Action", "title": "Action", "width": 100},
                {"key": "Book", "title": "Book", "width": 150},
                {"key": "Date", "title": "Date", "width": 100}
            ],
            show_search=False
        )
        table.pack(fill="both", expand=True, padx=10, pady=10)
        table.set_data([
            {"User": "John Doe", "Action": "Borrowed", "Book": "1984", "Date": "Today"},
            {"User": "Jane Smith", "Action": "Returned", "Book": "To Kill a Mockingbird", "Date": "Today"},
            {"User": "Alice Lee", "Action": "Reserved", "Book": "Dune", "Date": "Yesterday"}
        ])

if __name__ == "__main__":
    app = MainApp()
    app.mainloop()
