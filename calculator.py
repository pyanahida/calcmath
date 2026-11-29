"""命令行计算器：支持 + - × ÷ * / ( ) 与小数，精确十进制运算，无浮点误差。

一元正负号用「插入 0」的方式处理：
    开头/运算符后/左括号后的 '-' -> 插入 0，再把 '-' 当普通减法（如 5×-1 -> 0-1）
    开头/运算符后/左括号后的 '+' -> 直接丢弃（如 5×+1 -> 5×1）
这样所有 token 都是纯数字和普通二元运算符，不存在一元优先级问题，
5×-1×-2 = 5×(-1)×(-2) = 10、5×-1000 = -5000 均正确。
"""

import re
from decimal import Decimal, DivisionByZero, DivisionUndefined, InvalidOperation


class MathError(Exception):
    """表达式不合法或无解。"""


VALID_CHARS_RE = re.compile(r"^[\d+\-×÷*/().\s]+$")
NUM_RE = re.compile(r"(?:\d+\.\d+|\d+\.|\.\d+|\d+)")  # 支持 .5、5.、1.5


def tokenize(s):
    """切分为数字 / 运算符 / 括号 token，一元 +/- 归一化为 0- 或直接丢弃。"""
    if not VALID_CHARS_RE.match(s):
        raise MathError()
    tokens = []
    pos = 0
    expect_operand = True  # 当前位置是否期待一个操作数（一元号只可能出现在此时）
    while pos < len(s):
        ch = s[pos]
        if ch.isspace():
            pos += 1
            continue
        m = NUM_RE.match(s, pos)
        if m:
            tokens.append(m.group(0))
            pos = m.end()
            expect_operand = False
            continue
        if ch in "+-" and expect_operand:
            # 一元号：后面可以是数字、小数点或左括号，如 5×-1、-(2+3)
            nxt = None
            for j in range(pos + 1, len(s)):
                if not s[j].isspace():
                    nxt = s[j]
                    break
            if nxt is None or (not nxt.isdigit() and nxt != "(" and nxt != "."):
                raise MathError()  # 如 3+×
            if ch == "-":
                tokens.append("0")
                tokens.append("-")
            pos += 1
            continue  # 仍期待操作数，如 3+-2 中的 +
        if ch in "+-×÷*/()":
            tokens.append(ch)
            pos += 1
            expect_operand = ch == "("
            continue
        if ch == ".":
            raise MathError()  # 裸小数点（前面没有数字）不合法
        raise MathError()
    if not tokens:
        raise MathError()
    return tokens


def insert_implicit_mul(tokens):
    """插入省略的乘号：2(3+4) -> 2*(3+4)、(1)(2) -> (1)*(2)。"""
    out = []
    for t in tokens:
        prev = out[-1] if out else None
        prev_closes = prev == ")" or (prev is not None and prev[0].isdigit())
        if t == "(" and prev_closes:
            out.append("*")
        elif t[0].isdigit() and prev == ")":
            out.append("*")
        out.append(t)
    return out


PREC = {"+": 1, "-": 1, "×": 2, "÷": 2, "*": 2, "/": 2}


def is_num(t):
    return t[0].isdigit()


def to_rpn(tokens):
    """调度场算法转逆波兰式，并检查括号与运算符配对。"""
    tokens = insert_implicit_mul(tokens)
    out, ops = [], []
    prev = None
    for t in tokens:
        if is_num(t):
            if prev is not None and (is_num(prev) or prev == ")"):
                raise MathError()  # 数字紧贴数字，如 2 3
            out.append(t)
        elif t in PREC:
            if prev is None or prev == "(" or prev in PREC:
                raise MathError()  # 如 3+×、(+、(×
            while ops and ops[-1] != "(" and PREC[ops[-1]] >= PREC[t]:
                out.append(ops.pop())
            ops.append(t)
        elif t == "(":
            if prev is not None and (is_num(prev) or prev == ")"):
                raise MathError()
            ops.append(t)
        elif t == ")":
            if prev is None or prev == "(" or prev in PREC:
                raise MathError()
            while ops and ops[-1] != "(":
                out.append(ops.pop())
            if not ops:
                raise MathError()  # 右括号没有匹配
            ops.pop()
        prev = t
    if prev in PREC or prev == "(":
        raise MathError()  # 以运算符 / 左括号结尾
    while ops:
        if ops[-1] == "(":
            raise MathError()  # 左括号没有匹配
        out.append(ops.pop())
    if not out:
        raise MathError()
    return out


def apply_op(op, a, b):
    try:
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op in ("×", "*"):
            return a * b
        if op in ("÷", "/"):
            return a / b
    except (DivisionByZero, DivisionUndefined, InvalidOperation, ArithmeticError):
        raise MathError()
    raise MathError()


def fmt(d):
    """Decimal 转字符串：去掉末尾多余的 0 和小数点。"""
    s = format(d, "f").rstrip("0").rstrip(".")
    if s in ("", "-", "+"):
        return "0"
    return s


def evaluate(expr):
    tokens = tokenize(expr)
    rpn = to_rpn(tokens)
    stack = []
    for t in rpn:
        if is_num(t):
            stack.append(Decimal(t))
        else:
            if len(stack) < 2:
                raise MathError()
            b = stack.pop()
            a = stack.pop()
            stack.append(apply_op(t, a, b))
    if len(stack) != 1:
        raise MathError()
    return fmt(stack[0])


def main():
    while True:
        try:
            line = input(">> ")
        except (EOFError, KeyboardInterrupt):
            break
        if line.strip().lower() in ("quit", "exit", "q"):
            break
        try:
            print(evaluate(line))
        except MathError:
            print("MathError")


if __name__ == "__main__":
    main()
