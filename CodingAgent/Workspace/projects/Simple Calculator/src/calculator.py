import tkinter as tk
from tkinter import messagebox


class Calculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Simple Calculator")
        self.root.geometry("300x400")
        self.root.resizable(False, False)

        self.expression = ""
        self.display_var = tk.StringVar()
        self.display_var.set("0")

        self.create_display()
        self.create_buttons()

    def create_display(self):
        display_frame = tk.Frame(self.root)
        display_frame.pack(pady=20)

        self.display = tk.Entry(
            display_frame,
            textvariable=self.display_var,
            font=("Arial", 24),
            justify="right",
            bd=10,
            relief="sunken",
            state="readonly"
        )
        self.display.pack()

    def create_buttons(self):
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)

        buttons = [
            ("7", 0, 0), ("8", 0, 1), ("9", 0, 2), ("/", 0, 3),
            ("4", 1, 0), ("5", 1, 1), ("6", 1, 2), ("*", 1, 3),
            ("1", 2, 0), ("2", 2, 1), ("3", 2, 2), ("-", 2, 3),
            ("0", 3, 0), (".", 3, 1), ("=", 3, 2), ("+", 3, 3),
            ("C", 4, 0),
        ]

        for (text, row, col) in buttons:
            if text == "=":
                btn = tk.Button(
                    button_frame,
                    text=text,
                    font=("Arial", 18),
                    width=4,
                    height=2,
                    bg="#4CAF50",
                    fg="white",
                    command=self.evaluate
                )
            elif text == "C":
                btn = tk.Button(
                    button_frame,
                    text=text,
                    font=("Arial", 18),
                    width=18,
                    height=2,
                    bg="#f44336",
                    fg="white",
                    command=self.clear
                )
                btn.grid(row=row, column=col, columnspan=4, padx=5, pady=5)
                continue
            else:
                btn = tk.Button(
                    button_frame,
                    text=text,
                    font=("Arial", 18),
                    width=4,
                    height=2,
                    command=lambda t=text: self.on_button_click(t)
                )
            btn.grid(row=row, column=col, padx=5, pady=5)

    def on_button_click(self, char):
        if self.display_var.get() == "0" and char != ".":
            self.expression = char
        else:
            self.expression += char
        self.display_var.set(self.expression)

    def clear(self):
        self.expression = ""
        self.display_var.set("0")

    def evaluate(self):
        try:
            result = eval(self.expression)
            self.display_var.set(str(result))
            self.expression = str(result)
        except ZeroDivisionError:
            self.display_var.set("Error")
            self.expression = ""
            messagebox.showerror("Error", "Cannot divide by zero")
        except Exception:
            self.display_var.set("Error")
            self.expression = ""
            messagebox.showerror("Error", "Invalid expression")


def main():
    root = tk.Tk()
    app = Calculator(root)
    root.mainloop()


if __name__ == "__main__":
    main()