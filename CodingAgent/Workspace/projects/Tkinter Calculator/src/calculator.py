import tkinter as tk
from tkinter import messagebox


class Calculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Calculator")
        self.root.geometry("320x420")
        self.root.resizable(False, False)

        self.expression = ""
        self.display_var = tk.StringVar()
        self.display_var.set("0")

        self.create_display()
        self.create_buttons()

    def create_display(self):
        display_frame = tk.Frame(self.root, bg="#f0f0f0")
        display_frame.pack(fill=tk.BOTH, padx=10, pady=10)

        self.display = tk.Entry(
            display_frame,
            textvariable=self.display_var,
            font=("Arial", 28),
            justify="right",
            bd=5,
            relief=tk.RIDGE,
            bg="white"
        )
        self.display.pack(fill=tk.BOTH, ipady=10)

    def create_buttons(self):
        buttons_frame = tk.Frame(self.root)
        buttons_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        button_layout = [
            ["C", "Back", "%", "/"],
            ["7", "8", "9", "*"],
            ["4", "5", "6", "-"],
            ["1", "2", "3", "+"],
            ["+/-", "0", ".", "="]
        ]

        for row_idx, row in enumerate(button_layout):
            buttons_frame.rowconfigure(row_idx, weight=1)
            for col_idx, btn_text in enumerate(row):
                buttons_frame.columnconfigure(col_idx, weight=1)

                if btn_text == "=":
                    btn = tk.Button(
                        buttons_frame,
                        text=btn_text,
                        font=("Arial", 18, "bold"),
                        bg="#4CAF50",
                        fg="white",
                        activebackground="#45a049",
                        activeforeground="white",
                        command=lambda t=btn_text: self.on_button_click(t)
                    )
                elif btn_text in ["C", "Back", "%", "+/-"]:
                    btn = tk.Button(
                        buttons_frame,
                        text=btn_text,
                        font=("Arial", 18),
                        bg="#f44336" if btn_text == "C" else "#ff9800",
                        fg="white",
                        activebackground="#da190b" if btn_text == "C" else "#f57c00",
                        activeforeground="white",
                        command=lambda t=btn_text: self.on_button_click(t)
                    )
                elif btn_text in ["/", "*", "-", "+"]:
                    btn = tk.Button(
                        buttons_frame,
                        text=btn_text,
                        font=("Arial", 18, "bold"),
                        bg="#2196F3",
                        fg="white",
                        activebackground="#1976D2",
                        activeforeground="white",
                        command=lambda t=btn_text: self.on_button_click(t)
                    )
                else:
                    btn = tk.Button(
                        buttons_frame,
                        text=btn_text,
                        font=("Arial", 18),
                        bg="#e0e0e0",
                        activebackground="#bdbdbd",
                        command=lambda t=btn_text: self.on_button_click(t)
                    )

                btn.grid(row=row_idx, column=col_idx, sticky="nsew", padx=3, pady=3)

    def on_button_click(self, button_text):
        if button_text == "C":
            self.clear()
        elif button_text == "Back":
            self.backspace()
        elif button_text == "=":
            self.calculate()
        elif button_text == "%":
            self.percentage()
        elif button_text == "+/-":
            self.negate()
        else:
            self.append_to_expression(button_text)

    def append_to_expression(self, value):
        if self.display_var.get() == "0" and value != ".":
            self.expression = value
        else:
            self.expression += value
        self.display_var.set(self.expression)

    def clear(self):
        self.expression = ""
        self.display_var.set("0")

    def backspace(self):
        if self.expression:
            self.expression = self.expression[:-1]
            self.display_var.set(self.expression if self.expression else "0")

    def percentage(self):
        try:
            result = eval(self.expression) / 100
            self.expression = str(result)
            self.display_var.set(self.expression)
        except Exception:
            self.display_var.set("Error")
            self.expression = ""

    def negate(self):
        try:
            if self.expression:
                result = -eval(self.expression)
                self.expression = str(result)
                self.display_var.set(self.expression)
        except Exception:
            self.display_var.set("Error")
            self.expression = ""

    def calculate(self):
        try:
            result = eval(self.expression)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            self.expression = str(result)
            self.display_var.set(self.expression)
        except ZeroDivisionError:
            self.display_var.set("Error")
            self.expression = ""
            messagebox.showerror("Error", "Cannot divide by zero")
        except Exception:
            self.display_var.set("Error")
            self.expression = ""


def main():
    root = tk.Tk()
    Calculator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
