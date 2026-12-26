"""
Scientific Calculator (Tkinter)
Run this file with Python. Trigonometry uses DEGREES.
"""

import math
import re
import ast
import tkinter as tk


# ---------------------------------------------------------------
# 1. MATH ENGINE
# ---------------------------------------------------------------
def sin_d(x):
    return math.sin(math.radians(x))


def cos_d(x):
    return math.cos(math.radians(x))


def tan_d(x):
    return math.tan(math.radians(x))


def asin_d(x):
    return math.degrees(math.asin(x))


def acos_d(x):
    return math.degrees(math.acos(x))


def atan_d(x):
    return math.degrees(math.atan(x))


# Only these names are allowed inside a typed expression (for safety)
ALLOWED_NAMES = {
    "sin": sin_d, "cos": cos_d, "tan": tan_d,
    "asin": asin_d, "acos": acos_d, "atan": atan_d,
    "log": math.log10, "ln": math.log, "exp": math.exp,
    "sqrt": math.sqrt, "abs": abs,
    "fact": lambda n: math.factorial(int(n)),
    "pi": math.pi, "e": math.e,
}


def evaluate(expression):
    """Convert the text on the screen into a number."""
    text = (expression.replace("÷", "/").replace("×", "*").replace("−", "-")
            .replace("√", "sqrt").replace("π", "pi")
            .replace("²", "**2").replace("³", "**3").replace("^", "**"))
    # Turn 5! into fact(5), and (2+3)! into fact((2+3))
    text = re.sub(r"(\([^()]*\)|\d+(?:\.\d+)?)!",
                  lambda m: f"fact({m.group(1)})", text)
    # Automatically close any brackets the user forgot to close
    text += ")" * max(text.count("(") - text.count(")"), 0)

    tree = ast.parse(text, mode="eval")

    def _evaluate_node(node):
        if isinstance(node, ast.Expression):
            return _evaluate_node(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                return node.value
            raise ValueError("invalid number")
        if isinstance(node, ast.Name):
            if node.id in ALLOWED_NAMES:
                return ALLOWED_NAMES[node.id]
            raise ValueError("unknown name")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = _evaluate_node(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op,
                (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod)):
            left = _evaluate_node(node.left)
            right = _evaluate_node(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                return left ** right
            return left % right
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("invalid function")
            function = ALLOWED_NAMES.get(node.func.id)
            if function is None or node.func.id in ("pi", "e"):
                raise ValueError("unknown function")
            if node.keywords:
                raise ValueError("invalid arguments")
            args = [_evaluate_node(arg) for arg in node.args]
            return function(*args)
        raise ValueError("invalid expression")

    return _evaluate_node(tree)


def format_result(value):
    """Make the result look neat (e.g. 2.0 -> 2, 1/3 -> 0.3333333333)."""
    if isinstance(value, complex):
        raise ValueError("complex result")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise OverflowError("too big")
        if value.is_integer() and abs(value) < 1e15:
            return str(int(value))
        return f"{value:.10g}"
    return str(value)


# ---------------------------------------------------------------
# 2. LOOK AND FEEL
# ---------------------------------------------------------------
BG = "#1e1e2e"
DISPLAY_BG = "#11111b"
TEXT = "#cdd6f4"

STYLES = {
    "num":   ("#313244", "#cdd6f4"),   # digits
    "func":  ("#45475a", "#89b4fa"),   # sin, cos, log...
    "const": ("#45475a", "#f9e2af"),   # pi, e
    "op":    ("#fab387", "#1e1e2e"),   # + - × ÷ ...
    "clear": ("#f38ba8", "#1e1e2e"),   # C
    "back":  ("#f38ba8", "#1e1e2e"),   # DEL
    "equal": ("#a6e3a1", "#1e1e2e"),   # =
}

BUTTON_FONT = ("Arial", 13, "bold")

# Keys on the keyboard -> what they insert on the calculator
KEY_MAP = {str(d): (str(d), "num") for d in range(10)}
KEY_MAP.update({
    ".": (".", "num"), "+": ("+", "op"), "-": ("−", "op"),
    "*": ("×", "op"), "/": ("÷", "op"), "(": ("(", "op"),
    ")": (")", "op"), "^": ("^", "op"), "%": ("%", "op"),
    "!": ("!", "op"),
})

# Multi-character pieces that DEL should remove all at once
MULTI_CHAR_TOKENS = ("asin(", "acos(", "atan(", "sin(", "cos(", "tan(",
                     "log(", "ln(", "exp(", "abs(", "√(", "1/(", "10^")


# ---------------------------------------------------------------
# 3. THE CALCULATOR WINDOW
# ---------------------------------------------------------------
class ScientificCalculator:
    def __init__(self, root):
        self.root = root
        self.expression = ""          # the text being built
        self.just_calculated = False  # True right after pressing =

        root.title("Scientific Calculator")
        root.configure(bg=BG)
        root.resizable(False, False)

        # Display screen
        self.screen = tk.Label(root, text="0", anchor="e",
                               font=("Arial", 24), bg=DISPLAY_BG, fg=TEXT,
                               padx=14, pady=16, width=26)
        self.screen.grid(row=0, column=0, columnspan=6, sticky="nsew",
                         padx=8, pady=(8, 4))

        # Button layout: (label, value inserted, style)
        rows = [
            [("sin", "sin(", "func"), ("cos", "cos(", "func"),
             ("tan", "tan(", "func"), ("asin", "asin(", "func"),
             ("acos", "acos(", "func"), ("atan", "atan(", "func")],
            [("log", "log(", "func"), ("ln", "ln(", "func"),
             ("√", "√(", "func"), ("x²", "²", "op"),
             ("xʸ", "^", "op"), ("eˣ", "exp(", "func")],
            [("n!", "!", "op"), ("π", "π", "const"), ("e", "e", "const"),
             ("(", "(", "op"), (")", ")", "op"), ("|x|", "abs(", "func")],
            [("7", "7", "num"), ("8", "8", "num"), ("9", "9", "num"),
             ("÷", "÷", "op"), ("C", None, "clear"), ("DEL", None, "back")],
            [("4", "4", "num"), ("5", "5", "num"), ("6", "6", "num"),
             ("×", "×", "op"), ("1/x", "1/(", "func"), ("mod", "%", "op")],
            [("1", "1", "num"), ("2", "2", "num"), ("3", "3", "num"),
             ("−", "−", "op"), ("10ˣ", "10^", "func"), ("x³", "³", "op")],
        ]

        for r, row in enumerate(rows, start=1):
            for c, (text, value, kind) in enumerate(row):
                self.make_button(text, value, kind, r, c)

        # Bottom row has some wider buttons
        self.make_button("0", "0", "num", 7, 0, span=2)
        self.make_button(".", ".", "num", 7, 2)
        self.make_button("+", "+", "op", 7, 3)
        self.make_button("=", None, "equal", 7, 4, span=2)

        # Keyboard support
        root.bind("<Key>", self.on_key)

    # ----- building buttons -----
    def make_button(self, text, value, kind, row, col, span=1):
        if kind == "clear":
            command = self.clear
        elif kind == "back":
            command = self.backspace
        elif kind == "equal":
            command = self.calculate
        else:
            command = lambda v=value, k=kind: self.press(v, k)

        bg, fg = STYLES[kind]
        btn = tk.Button(self.root, text=text, command=command,
                        font=BUTTON_FONT, bg=bg, fg=fg,
                        activebackground=bg, activeforeground=fg,
                        relief="flat", bd=0, width=6, height=2,
                        cursor="hand2")
        btn.grid(row=row, column=col, columnspan=span,
                 sticky="nsew", padx=3, pady=3)

    # ----- screen -----
    def show(self, text=None):
        text = self.expression if text is None else text
        self.screen.config(text=text[-26:] if text else "0")

    def show_error(self, message):
        self.expression = ""
        self.just_calculated = True
        self.show(message)

    # ----- pressing buttons -----
    def press(self, value, kind="op"):
        # If we just pressed "=", a new number or function starts fresh.
        # An operator (+, −, ×...) continues from the result.
        if self.just_calculated:
            starts_new = ((value[0].isdigit() and value[0] not in "²³")
                          or value[0].isalpha() or value[0] in "(.√")
            if starts_new:
                self.expression = ""
            self.just_calculated = False

        # Insert × automatically, e.g. 2π becomes 2×π, 3sin( becomes 3×sin(
        if kind in ("func", "const") or value == "(":
            if self.expression and self.expression[-1] in "0123456789²³)!πe":
                self.expression += "×"

        self.expression += value
        self.show()

    def clear(self):
        self.expression = ""
        self.just_calculated = False
        self.show()

    def solve_equation(self):
        text = self.equation_entry.get().strip()
        variable = self.variable_entry.get().strip() or "x"
        if not text:
            self.show_error("Enter an equation")
            return
        try:
            result = solve_equation(text, variable)
            self.expression = result
            self.just_calculated = True
            self.show()
        except Exception as error:
            self.show_error(str(error) or "Cannot solve")

    def solve_system(self):
        text = self.equation_entry.get().strip()
        variables = self.variable_entry.get().strip()
        if not text:
            self.show_error("Enter equations")
            return
        try:
            result = solve_system(text, variables)
            self.expression = result
            self.just_calculated = True
            self.show()
        except Exception as error:
            self.show_error(str(error) or "Cannot solve")

    def solve_quadratic(self):
        text = self.equation_entry.get().strip()
        variable = self.variable_entry.get().strip() or "x"
        if not text:
            self.show_error("Enter a quadratic equation")
            return
        try:
            self.expression = solve_quadratic(text, variable)
            self.just_calculated = True
            self.show()
        except Exception as error:
            self.show_error(str(error) or "Cannot solve quadratic")

    def calculate_laplace(self):
        text = self.equation_entry.get().strip()
        variable = self.variable_entry.get().strip() or "t"
        if not text:
            self.show_error("Enter f(t)")
            return
        try:
            self.expression = laplace_transform(text, variable)
            self.just_calculated = True
            self.show()
        except Exception as error:
            self.show_error(str(error) or "Laplace transform failed")

    def calculate_fourier(self):
        text = self.equation_entry.get().strip()
        variable = self.variable_entry.get().strip() or "t"
        if not text:
            self.show_error("Enter f(t)")
            return
        try:
            self.expression = fourier_transform(text, variable)
            self.just_calculated = True
            self.show()
        except Exception as error:
            self.show_error(str(error) or "Fourier transform failed")

    def backspace(self):
        if self.just_calculated:
            self.clear()
            return
        for token in MULTI_CHAR_TOKENS:
            if self.expression.endswith(token):
                self.expression = self.expression[:-len(token)]
                break
        else:
            self.expression = self.expression[:-1]
        self.show()

    def calculate(self):
        if not self.expression:
            return
        try:
            result = format_result(evaluate(self.expression))
            self.expression = result
            self.just_calculated = True
            self.show()
        except ZeroDivisionError:
            self.show_error("Cannot divide by zero")
        except (ValueError, OverflowError):
            self.show_error("Math error")
        except Exception:
            self.show_error("Invalid expression")

    # ----- keyboard -----
    def on_key(self, event):
        if isinstance(event.widget, tk.Entry):
            return
        key, keysym = event.char, event.keysym
        if keysym in ("Return", "KP_Enter") or key == "=":
            self.calculate()
        elif keysym == "BackSpace":
            self.backspace()
        elif keysym == "Escape":
            self.clear()
        elif key in KEY_MAP:
            value, kind = KEY_MAP[key]
            self.press(value, kind)


# ---------------------------------------------------------------
# 4. START THE PROGRAM
# ---------------------------------------------------------------
def main():
    root = tk.Tk()
    ScientificCalculator(root)
    root.mainloop()


if __name__ == "__main__":
    main()