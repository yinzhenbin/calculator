"""Flet 计算器界面 - 支持 Android / Web 部署"""

from __future__ import annotations

import os

import flet as ft

from calculator.engine import (
    BasicEngine,
    CalcMode,
    CalcState,
    NumberBase,
    ProgrammerEngine,
    ScientificEngine,
)

# iOS 计算器配色
BG = "#000000"
DIGIT_BG = "#333333"
FUNC_BG = "#A5A5A5"
OP_BG = "#FF9F0A"
OP_ACTIVE_BG = "#FFFFFF"
TEXT_WHITE = "#FFFFFF"
TEXT_DARK = "#000000"
SUBTEXT = "#8E8E93"


def _btn(text: str, on_click, bg: str = DIGIT_BG, color: str = TEXT_WHITE, expand: int = 1):
    return ft.Container(
        content=ft.Text(text, size=26, weight=ft.FontWeight.W_500, color=color, text_align=ft.TextAlign.CENTER),
        bgcolor=bg,
        border_radius=40,
        alignment=ft.alignment.center,
        expand=expand,
        height=72,
        on_click=on_click,
        ink=True,
    )


class CalculatorView(ft.Column):
    def __init__(self, mode: CalcMode, page: ft.Page):
        super().__init__(expand=True, spacing=8)
        self.calc_mode = mode
        self.page = page
        self.state = CalcState(mode=mode)

        self.expr_text = ft.Text("", size=22, color=SUBTEXT, text_align=ft.TextAlign.RIGHT)
        self.display_text = ft.Text("0", size=56, weight=ft.FontWeight.W_300, color=TEXT_WHITE, text_align=ft.TextAlign.RIGHT, no_wrap=True)
        self.sub_text = ft.Text("", size=13, color=SUBTEXT, text_align=ft.TextAlign.RIGHT)

        self.base_row: ft.Row | None = None
        self.base_info = ft.Text("", size=11, color=SUBTEXT)

        header = ft.Column(
            [
                self.expr_text,
                self.display_text,
                self.sub_text,
            ],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.END,
        )

        parts: list[ft.Control] = [ft.Container(content=header, padding=ft.padding.only(left=16, right=16, top=8), height=140)]

        if mode == CalcMode.PROGRAMMER:
            self.base_row = self._build_base_selector()
            parts.append(self.base_row)
            parts.append(ft.Container(content=self.base_info, padding=ft.padding.symmetric(horizontal=16)))

        parts.append(self._build_keypad())
        self.controls = parts

    def _build_base_selector(self) -> ft.Row:
        buttons = []
        for base in (NumberBase.HEX, NumberBase.DEC, NumberBase.OCT, NumberBase.BIN):
            btn = ft.TextButton(
                text=base.label,
                style=ft.ButtonStyle(
                    color=TEXT_DARK if base == NumberBase.DEC else TEXT_WHITE,
                    bgcolor=OP_BG if base == NumberBase.DEC else "#1C1C1E",
                ),
                on_click=lambda e, b=base: self._set_base(b),
            )
            buttons.append(ft.Container(content=btn, expand=1))
        return ft.Row(buttons, spacing=4)

    def _set_base(self, base: NumberBase):
        ProgrammerEngine.set_base(self.state, base)
        if self.base_row:
            for i, b in enumerate((NumberBase.HEX, NumberBase.DEC, NumberBase.OCT, NumberBase.BIN)):
                container = self.base_row.controls[i]
                btn = container.content
                btn.style = ft.ButtonStyle(
                    color=TEXT_DARK if b == base else TEXT_WHITE,
                    bgcolor=OP_BG if b == base else "#1C1C1E",
                )
        self.refresh()
        self.page.update()

    def _build_keypad(self) -> ft.Container:
        layouts = {
            CalcMode.BASIC: self._basic_rows,
            CalcMode.SCIENTIFIC: self._scientific_rows,
            CalcMode.PROGRAMMER: self._programmer_rows,
        }
        rows = []
        for row_spec in layouts[self.calc_mode]():
            row = ft.Row(
                [_btn(t, lambda e, a=act, r=role: self._action(a, r), bg, fg, exp) for t, act, role, bg, fg, exp in row_spec],
                spacing=8,
            )
            rows.append(row)
        return ft.Container(content=ft.Column(rows, spacing=8), padding=8, expand=True)

    def _basic_rows(self):
        def R(*items):
            return items
        return [
            R(("C", "clear", "func", FUNC_BG, TEXT_DARK, 1), ("±", "sign", "func", FUNC_BG, TEXT_DARK, 1),
              ("%", "percent", "func", FUNC_BG, TEXT_DARK, 1), ("÷", ("op", "/"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("7", ("digit", "7"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("8", ("digit", "8"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("9", ("digit", "9"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("×", ("op", "*"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("4", ("digit", "4"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("5", ("digit", "5"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("6", ("digit", "6"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("−", ("op", "-"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("1", ("digit", "1"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("2", ("digit", "2"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("3", ("digit", "3"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("+", ("op", "+"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("0", ("digit", "0"), "digit", DIGIT_BG, TEXT_WHITE, 2), (".", ("digit", "."), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("⌫", "backspace", "func", FUNC_BG, TEXT_DARK, 1), ("=", "equals", "op", OP_BG, TEXT_WHITE, 1)),
        ]

    def _scientific_rows(self):
        def R(*items):
            return items
        return [
            R(("deg", "angle", "func", FUNC_BG, TEXT_DARK, 1), ("sin", ("unary", "sin"), "func", FUNC_BG, TEXT_DARK, 1),
              ("cos", ("unary", "cos"), "func", FUNC_BG, TEXT_DARK, 1), ("tan", ("unary", "tan"), "func", FUNC_BG, TEXT_DARK, 1)),
            R(("xʸ", ("op", "^"), "func", FUNC_BG, TEXT_DARK, 1), ("lg", ("unary", "log"), "func", FUNC_BG, TEXT_DARK, 1),
              ("ln", ("unary", "ln"), "func", FUNC_BG, TEXT_DARK, 1), ("√", ("unary", "sqrt"), "func", FUNC_BG, TEXT_DARK, 1)),
            R(("π", ("const", "pi"), "func", FUNC_BG, TEXT_DARK, 1), ("e", ("const", "e"), "func", FUNC_BG, TEXT_DARK, 1),
              ("(", ("digit", "("), "func", FUNC_BG, TEXT_DARK, 1), (")", ("digit", ")"), "func", FUNC_BG, TEXT_DARK, 1)),
            R(("C", "clear", "func", FUNC_BG, TEXT_DARK, 1), ("⌫", "backspace", "func", FUNC_BG, TEXT_DARK, 1),
              ("±", "sign", "func", FUNC_BG, TEXT_DARK, 1), ("÷", ("op", "/"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("7", ("digit", "7"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("8", ("digit", "8"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("9", ("digit", "9"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("×", ("op", "*"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("4", ("digit", "4"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("5", ("digit", "5"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("6", ("digit", "6"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("−", ("op", "-"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("1", ("digit", "1"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("2", ("digit", "2"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("3", ("digit", "3"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("+", ("op", "+"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("0", ("digit", "0"), "digit", DIGIT_BG, TEXT_WHITE, 2), (".", ("digit", "."), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("=", "equals", "op", OP_BG, TEXT_WHITE, 2)),
        ]

    def _programmer_rows(self):
        def R(*items):
            return items
        return [
            R(("A", ("digit", "A"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("B", ("digit", "B"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("C", ("digit", "C"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("D", ("digit", "D"), "digit", DIGIT_BG, TEXT_WHITE, 1)),
            R(("E", ("digit", "E"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("F", ("digit", "F"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("NOT", "not", "func", FUNC_BG, TEXT_DARK, 1), ("AND", "and", "func", FUNC_BG, TEXT_DARK, 1)),
            R(("OR", "or", "func", FUNC_BG, TEXT_DARK, 1), ("XOR", "xor", "func", FUNC_BG, TEXT_DARK, 1),
              ("<<", "lsh", "func", FUNC_BG, TEXT_DARK, 1), (">>", "rsh", "func", FUNC_BG, TEXT_DARK, 1)),
            R(("C", "clear", "func", FUNC_BG, TEXT_DARK, 1), ("⌫", "backspace", "func", FUNC_BG, TEXT_DARK, 1),
              ("±", "negate", "func", FUNC_BG, TEXT_DARK, 1), ("MOD", ("op", "%"), "func", FUNC_BG, TEXT_DARK, 1)),
            R(("7", ("digit", "7"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("8", ("digit", "8"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("9", ("digit", "9"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("÷", ("op", "/"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("4", ("digit", "4"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("5", ("digit", "5"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("6", ("digit", "6"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("×", ("op", "*"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("1", ("digit", "1"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("2", ("digit", "2"), "digit", DIGIT_BG, TEXT_WHITE, 1),
              ("3", ("digit", "3"), "digit", DIGIT_BG, TEXT_WHITE, 1), ("−", ("op", "-"), "op", OP_BG, TEXT_WHITE, 1)),
            R(("0", ("digit", "0"), "digit", DIGIT_BG, TEXT_WHITE, 2), ("+", ("op", "+"), "op", OP_BG, TEXT_WHITE, 1),
              ("=", "equals", "op", OP_BG, TEXT_WHITE, 2)),
        ]

    def _action(self, action, _role: str):
        if action == "clear":
            self._clear()
        elif action == "backspace":
            self._backspace()
        elif action == "equals":
            self._equals()
        elif action == "sign":
            BasicEngine.toggle_sign(self.state)
        elif action == "percent":
            BasicEngine.percent(self.state)
        elif action == "angle":
            ScientificEngine.toggle_angle_unit(self.state)
        elif action == "not":
            ProgrammerEngine.bitwise_not(self.state)
        elif action == "and":
            ProgrammerEngine.bitwise_and(self.state)
        elif action == "or":
            ProgrammerEngine.bitwise_or(self.state)
        elif action == "xor":
            ProgrammerEngine.bitwise_xor(self.state)
        elif action == "lsh":
            ProgrammerEngine.left_shift(self.state)
        elif action == "rsh":
            ProgrammerEngine.right_shift(self.state)
        elif action == "negate":
            ProgrammerEngine.set_value(self.state, -ProgrammerEngine.get_value(self.state))
        elif isinstance(action, tuple):
            kind, value = action
            if kind == "digit":
                self._append_digit(value)
            elif kind == "op":
                self._append_operator(value)
            elif kind == "unary":
                ScientificEngine.apply_unary(self.state, value)
            elif kind == "const":
                ScientificEngine.insert_constant(self.state, value)
        self.refresh()
        self.page.update()

    def _append_digit(self, digit: str):
        if self.calc_mode == CalcMode.PROGRAMMER:
            ProgrammerEngine.append_digit(self.state, digit)
        elif self.calc_mode == CalcMode.SCIENTIFIC and digit in ("(", ")"):
            if self.state.display == "0" and digit == "(":
                self.state.display = "("
            else:
                self.state.display = self.state.display + digit if self.state.display != "错误" else digit
        else:
            BasicEngine.append_digit(self.state, digit)

    def _append_operator(self, op: str):
        if self.calc_mode == CalcMode.PROGRAMMER:
            if getattr(self.state, "_pending_op", None):
                ProgrammerEngine.apply_pending(self.state)
            elif op in ("+", "-", "*", "/", "%"):
                self.state.expression = f"{self.state.display} {op}"
                self.state._pending_left = ProgrammerEngine.get_value(self.state)
                self.state._pending_op = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD"}.get(op)
                ProgrammerEngine.set_value(self.state, 0)
                return
            return
        if self.state.expression and self.state.display != "0":
            BasicEngine.calculate(self.state)
        BasicEngine.append_operator(self.state, op)

    def _equals(self):
        if self.calc_mode == CalcMode.PROGRAMMER:
            pending = getattr(self.state, "_pending_op", None)
            if pending in ("ADD", "SUB", "MUL", "DIV", "MOD"):
                left = self.state._pending_left
                right = ProgrammerEngine.get_value(self.state)
                ops = {
                    "ADD": lambda a, b: a + b,
                    "SUB": lambda a, b: a - b,
                    "MUL": lambda a, b: a * b,
                    "DIV": lambda a, b: a // b if b else 0,
                    "MOD": lambda a, b: a % b if b else 0,
                }
                try:
                    ProgrammerEngine.set_value(self.state, ops[pending](left, right))
                except (ValueError, ZeroDivisionError):
                    self.state.set_error("无效运算")
                self.state.expression = ""
                self.state._pending_op = None
            elif pending:
                ProgrammerEngine.apply_pending(self.state)
            return
        if self.calc_mode == CalcMode.SCIENTIFIC and ("(" in self.state.display or self.state.expression):
            expr = self.state.expression.replace(" ", "") + self.state.display
            ScientificEngine.evaluate_expression(self.state, expr)
            self.state.expression = ""
        else:
            BasicEngine.calculate(self.state)

    def _clear(self):
        if self.calc_mode == CalcMode.PROGRAMMER:
            ProgrammerEngine.clear(self.state)
        else:
            self.state.clear_error()
            self.state.display = "0"
            self.state.expression = ""

    def _backspace(self):
        if self.calc_mode == CalcMode.PROGRAMMER:
            ProgrammerEngine.backspace(self.state)
        elif self.state.display not in ("0", "错误") and len(self.state.display) > 1:
            self.state.display = self.state.display[:-1]
        else:
            self.state.display = "0"

    def refresh(self):
        self.expr_text.value = self.state.expression
        self.display_text.value = self.state.display
        if self.calc_mode == CalcMode.SCIENTIFIC:
            unit = "DEG" if self.state.angle_unit == "DEG" else "RAD"
            self.sub_text.value = f"角度单位: {unit}（点击 deg 切换）"
        elif self.calc_mode == CalcMode.PROGRAMMER:
            info = ProgrammerEngine.convert_base_display(self.state)
            self.sub_text.value = ""
            self.base_info.value = (
                f"HEX  {info['HEX']}\n"
                f"DEC  {info['DEC']}\n"
                f"OCT  {info['OCT']}\n"
                f"BIN  {info['BIN']}"
            )
        else:
            self.sub_text.value = ""


def build_app(page: ft.Page):
    page.title = "计算器"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BG
    page.padding = 0
    page.spacing = 0

    views = {
        CalcMode.BASIC: CalculatorView(CalcMode.BASIC, page),
        CalcMode.SCIENTIFIC: CalculatorView(CalcMode.SCIENTIFIC, page),
        CalcMode.PROGRAMMER: CalculatorView(CalcMode.PROGRAMMER, page),
    }

    body = ft.Container(content=views[CalcMode.BASIC], expand=True)

    def on_tab(e: ft.ControlEvent):
        idx = e.control.selected_index
        mode = [CalcMode.BASIC, CalcMode.SCIENTIFIC, CalcMode.PROGRAMMER][idx]
        body.content = views[mode]
        views[mode].refresh()
        page.update()

    tabs = ft.Tabs(
        selected_index=0,
        animation_duration=200,
        on_change=on_tab,
        tabs=[
            ft.Tab(label="基础", content=ft.Container()),
            ft.Tab(label="科学", content=ft.Container()),
            ft.Tab(label="程序员", content=ft.Container()),
        ],
        expand=False,
    )

    page.add(
        ft.Column(
            [
                ft.Container(content=tabs, bgcolor="#1C1C1E"),
                body,
            ],
            expand=True,
            spacing=0,
        )
    )


def run_app():
    web_mode = os.getenv("FLET_WEB", "").lower() in ("1", "true", "yes")
    host = os.getenv("FLET_HOST", "127.0.0.1")
    port = int(os.getenv("FLET_PORT", "8550"))

    if web_mode:
        ft.app(
            target=build_app,
            view=ft.AppView.WEB_BROWSER,
            host=host,
            port=port,
        )
    else:
        ft.app(target=build_app)
