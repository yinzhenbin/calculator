"""计算器核心运算引擎"""

from __future__ import annotations

import ast
import math
import operator
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable


class CalcMode(Enum):
    BASIC = "basic"
    SCIENTIFIC = "scientific"
    PROGRAMMER = "programmer"


class NumberBase(Enum):
    BIN = 2
    OCT = 8
    DEC = 10
    HEX = 16

    @property
    def label(self) -> str:
        return self.name


@dataclass
class CalcState:
    display: str = "0"
    expression: str = ""
    mode: CalcMode = CalcMode.BASIC
    angle_unit: str = "DEG"  # DEG or RAD
    number_base: NumberBase = NumberBase.DEC
    memory: float = 0.0
    last_result: float | None = None
    error: str = ""
    _programmer_value: int = field(default=0, repr=False)

    def clear_error(self) -> None:
        self.error = ""

    def set_error(self, message: str) -> None:
        self.error = message
        self.display = "错误"


class BasicEngine:
    """基础四则运算"""

    @staticmethod
    def append_digit(state: CalcState, digit: str) -> None:
        state.clear_error()
        if state.display in ("0", "错误") and digit != ".":
            state.display = digit
        elif digit == "." and "." in state.display:
            return
        else:
            state.display = state.display + digit if state.display != "错误" else digit

    @staticmethod
    def append_operator(state: CalcState, op: str) -> None:
        state.clear_error()
        if state.display == "错误":
            state.display = "0"
        state.expression = f"{state.display} {op}"
        state.display = "0"

    @staticmethod
    def calculate(state: CalcState) -> None:
        if not state.expression:
            return
        state.clear_error()
        try:
            parts = state.expression.split()
            if len(parts) != 2:
                return
            left, op = parts[0], parts[1]
            right = state.display
            result = _binary_op(float(left), op, float(right))
            state.display = _format_number(result)
            state.last_result = result
            state.expression = ""
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            state.set_error(str(exc) if str(exc) else "无效运算")

    @staticmethod
    def toggle_sign(state: CalcState) -> None:
        state.clear_error()
        if state.display == "错误":
            return
        val = float(state.display)
        state.display = _format_number(-val)

    @staticmethod
    def percent(state: CalcState) -> None:
        state.clear_error()
        if state.display == "错误":
            return
        val = float(state.display)
        state.display = _format_number(val / 100.0)


class ScientificEngine:
    """科学计算：三角函数、对数、幂等"""

    SAFE_FUNCS: dict[str, Callable] = {
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "asin": math.asin,
        "acos": math.acos,
        "atan": math.atan,
        "sinh": math.sinh,
        "cosh": math.cosh,
        "tanh": math.tanh,
        "log": math.log10,
        "ln": math.log,
        "sqrt": math.sqrt,
        "abs": abs,
        "floor": math.floor,
        "ceil": math.ceil,
        "exp": math.exp,
    }

    @staticmethod
    def _to_radians(value: float, unit: str) -> float:
        return math.radians(value) if unit == "DEG" else value

    @staticmethod
    def _from_radians(value: float, unit: str) -> float:
        return math.degrees(value) if unit == "DEG" else value

    @classmethod
    def apply_unary(cls, state: CalcState, func_name: str) -> None:
        state.clear_error()
        if state.display == "错误":
            return
        try:
            val = float(state.display)
            if func_name in ("sin", "cos", "tan", "sinh", "cosh", "tanh"):
                val = cls._to_radians(val, state.angle_unit)
                result = cls.SAFE_FUNCS[func_name](val)
            elif func_name in ("asin", "acos", "atan"):
                result = cls.SAFE_FUNCS[func_name](val)
                result = cls._from_radians(result, state.angle_unit)
            elif func_name == "log":
                if val <= 0:
                    raise ValueError("对数定义域错误")
                result = math.log10(val)
            elif func_name == "ln":
                if val <= 0:
                    raise ValueError("对数定义域错误")
                result = math.log(val)
            elif func_name == "sqrt":
                if val < 0:
                    raise ValueError("负数不能开平方")
                result = math.sqrt(val)
            else:
                result = cls.SAFE_FUNCS[func_name](val)
            state.display = _format_number(result)
            state.last_result = result
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            state.set_error(str(exc) if str(exc) else "无效运算")

    @classmethod
    def apply_binary(cls, state: CalcState, func_name: str) -> None:
        state.clear_error()
        if state.display == "错误":
            return
        try:
            val = float(state.display)
            if func_name == "pow":
                base = state.last_result if state.last_result is not None else val
                result = math.pow(base, val)
            elif func_name == "nCr":
                n = int(state.last_result or val)
                r = int(val)
                result = math.comb(n, r)
            elif func_name == "nPr":
                n = int(state.last_result or val)
                r = int(val)
                result = math.perm(n, r)
            else:
                return
            state.display = _format_number(result)
            state.last_result = result
        except (ValueError, OverflowError) as exc:
            state.set_error(str(exc) if str(exc) else "无效运算")

    @staticmethod
    def insert_constant(state: CalcState, name: str) -> None:
        state.clear_error()
        constants = {"pi": math.pi, "e": math.e}
        if name in constants:
            state.display = _format_number(constants[name])
            state.last_result = constants[name]

    @staticmethod
    def toggle_angle_unit(state: CalcState) -> None:
        state.angle_unit = "RAD" if state.angle_unit == "DEG" else "DEG"

    @staticmethod
    def evaluate_expression(state: CalcState, expr: str) -> None:
        state.clear_error()
        try:
            result = _safe_eval(expr)
            state.display = _format_number(result)
            state.last_result = result
        except Exception as exc:
            state.set_error(str(exc) if str(exc) else "表达式错误")


class ProgrammerEngine:
    """程序员模式：进制转换与位运算"""

    MAX_BITS = 64
    MAX_VALUE = (1 << 64) - 1

    @classmethod
    def _clamp(cls, value: int) -> int:
        value &= cls.MAX_VALUE
        if value >= (1 << 63):
            value -= 1 << 64
        return value

    @classmethod
    def get_value(cls, state: CalcState) -> int:
        return state._programmer_value

    @classmethod
    def set_value(cls, state: CalcState, value: int) -> None:
        state._programmer_value = cls._clamp(value)
        cls.refresh_display(state)

    @classmethod
    def refresh_display(cls, state: CalcState) -> None:
        value = state._programmer_value
        base = state.number_base
        if base == NumberBase.BIN:
            if value < 0:
                bits = f"{value & cls.MAX_VALUE:064b}"
                state.display = bits.lstrip("0") or "0"
            else:
                state.display = bin(value)[2:] or "0"
        elif base == NumberBase.OCT:
            state.display = oct(value & cls.MAX_VALUE)[2:].upper() if value >= 0 else oct(value & cls.MAX_VALUE)
        elif base == NumberBase.HEX:
            state.display = hex(value & cls.MAX_VALUE)[2:].upper()
        else:
            state.display = str(value)

    @classmethod
    def _valid_digits(cls, base: int) -> set[str]:
        chars = "0123456789ABCDEF"
        return set(chars[:base])

    @classmethod
    def append_digit(cls, state: CalcState, digit: str) -> None:
        state.clear_error()
        base = state.number_base.value
        if digit.upper() not in cls._valid_digits(base):
            return
        current = state.display if state.display not in ("0", "错误") else ""
        new_str = current + digit.upper()
        try:
            value = int(new_str, base)
            cls.set_value(state, value)
        except ValueError:
            state.set_error("数值超出范围")

    @classmethod
    def backspace(cls, state: CalcState) -> None:
        state.clear_error()
        if state.display in ("0", "错误") or len(state.display) <= 1:
            cls.set_value(state, 0)
        else:
            new_str = state.display[:-1]
            try:
                value = int(new_str, state.number_base.value) if new_str else 0
                cls.set_value(state, value)
            except ValueError:
                cls.set_value(state, 0)

    @classmethod
    def clear(cls, state: CalcState) -> None:
        state.clear_error()
        state.expression = ""
        cls.set_value(state, 0)

    @classmethod
    def set_base(cls, state: CalcState, base: NumberBase) -> None:
        state.number_base = base
        cls.refresh_display(state)

    @classmethod
    def bitwise_not(cls, state: CalcState) -> None:
        cls.set_value(state, ~state._programmer_value)

    @classmethod
    def _start_pending(cls, state: CalcState, op: str, label: str) -> None:
        state._pending_left = state._programmer_value
        state.expression = f"{state.display} {label}"
        state._pending_op = op
        cls.set_value(state, 0)

    @classmethod
    def bitwise_and(cls, state: CalcState) -> None:
        cls._start_pending(state, "AND", "AND")

    @classmethod
    def bitwise_or(cls, state: CalcState) -> None:
        cls._start_pending(state, "OR", "OR")

    @classmethod
    def bitwise_xor(cls, state: CalcState) -> None:
        cls._start_pending(state, "XOR", "XOR")

    @classmethod
    def left_shift(cls, state: CalcState) -> None:
        cls._start_pending(state, "LSH", "<<")

    @classmethod
    def right_shift(cls, state: CalcState) -> None:
        cls._start_pending(state, "RSH", ">>")

    @classmethod
    def apply_pending(cls, state: CalcState) -> None:
        pending = getattr(state, "_pending_op", None)
        if not pending:
            return
        left = getattr(state, "_pending_left", state._programmer_value)
        try:
            right = state._programmer_value
        except ValueError:
            state.set_error("无效操作数")
            return
        ops = {
            "AND": operator.and_,
            "OR": operator.or_,
            "XOR": operator.xor,
            "LSH": lambda a, b: a << b,
            "RSH": lambda a, b: a >> b,
        }
        try:
            result = ops[pending](left, right)
            cls.set_value(state, result)
            state.expression = ""
            state._pending_op = None
        except (ValueError, OverflowError):
            state.set_error("位运算错误")

    @classmethod
    def convert_base_display(cls, state: CalcState) -> dict[str, str]:
        value = state._programmer_value & cls.MAX_VALUE
        signed = state._programmer_value
        return {
            "HEX": hex(value)[2:].upper(),
            "DEC": str(signed),
            "OCT": oct(value)[2:].upper(),
            "BIN": bin(value)[2:],
        }


def _binary_op(left: float, op: str, right: float) -> float:
    ops = {
        "+": operator.add,
        "-": operator.sub,
        "*": operator.mul,
        "/": operator.truediv,
        "%": operator.mod,
        "^": operator.pow,
    }
    if op not in ops:
        raise ValueError("未知运算符")
    if op == "/" and right == 0:
        raise ZeroDivisionError("除数不能为零")
    return ops[op](left, right)


def _format_number(value: float) -> str:
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    text = f"{value:.10g}"
    return text


def _safe_eval(expr: str) -> float:
    allowed_names = {
        "pi": math.pi,
        "e": math.e,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log10,
        "ln": math.log,
        "sqrt": math.sqrt,
        "abs": abs,
    }
    tree = ast.parse(expr, mode="eval")
    return _eval_node(tree.body, allowed_names)


def _eval_node(node: ast.AST, names: dict) -> float:
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Num):  # noqa: UP036 — py<3.8 compat
        return float(node.n)
    if isinstance(node, ast.Name):
        if node.id in names:
            return float(names[node.id])
        raise ValueError(f"未知符号: {node.id}")
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left, names)
        right = _eval_node(node.right, names)
        return _binary_op(left, _op_symbol(node.op), right)
    if isinstance(node, ast.UnaryOp):
        val = _eval_node(node.operand, names)
        if isinstance(node.op, ast.USub):
            return -val
        if isinstance(node.op, ast.UAdd):
            return val
        raise ValueError("不支持的一元运算")
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id in names:
            args = [_eval_node(a, names) for a in node.args]
            return float(names[node.func.id](*args))
        raise ValueError("不支持的函数调用")
    raise ValueError("不支持的表达式")


def _op_symbol(op: ast.operator) -> str:
    mapping = {
        ast.Add: "+",
        ast.Sub: "-",
        ast.Mult: "*",
        ast.Div: "/",
        ast.Mod: "%",
        ast.Pow: "^",
    }
    if type(op) not in mapping:
        raise ValueError("不支持的运算符")
    return mapping[type(op)]
