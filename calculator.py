"""命令行计算器：支持 + - × ÷ * / ( ) 与小数，精确十进制运算，无浮点误差。

一元正负号处理策略：在词法阶段把紧邻数字的一元 + / - 直接并入该数字
（如 5×-1×-2 -> 5 × (-1) × (-2)），不再当作独立运算符参与优先级比较，
从根本上避免一元号与乘除的优先级歧义。
"""

import re
from decimal import Decimal, DivisionByZero, DivisionUndefined, InvalidOperation


class MathError(Exception):
    """表达式不合法或无解。"""


VALID_CHARS_RE = re.compile(r"^[\d+\-×÷*/().\s]+$")
TOKEN_RE = re.compile(r"\s*(\d+(?:\.\d+)?|[+\-×÷*/()])")


def tokenize(s):
    """切 token 并把一元 +/- 合并进随后的数字。"""
    if not VALID_CHARS_RE.match(s):
        raise MathError()
    raw = []
    pos = 0
    while pos < len(s):
        if s[pos].isspace():
            pos += 1
            continue
        m = TOKEN_RE.match(s, pos)
        if not m:
            raise MathError()
        raw.append(m.group(1))
        pos = m.end()
    if not raw:
        raise MathError()

    tokens = []
    skip = False
    for i, t in enumerate(raw):
        if skip:
            skip = False
            continue
        if t in "+-":
            prev = tokens[-1] if tokens else None
            # 一元号：位于开头，或前面是运算符 / 左括号
            if prev is None or prev in ("+", "-", "×", "÷", "*", "/", "("):
                nxt = raw[i + 1] if i + 1 < len(raw) else None
                if nxt is None or not nxt[0].isdigit():
                    raise MathError()  # +- 后面必须跟数字，如 3+×
                tokens.append(t + nxt)
                skip = True  # 消费掉后面的数字
                continue
        tokens.append(t)
    if not tokens:
        raise MathError()
    return tokens


def insert_implicit_mul(tokens):
    """插入省略的乘号：2(3+4) -> 2*(3+4)、(1)(2) -> (1)*(2)、2 3 视为非法由后续检测。"""
    out = []
    value_end = {"num", ")"}
    for t in tokens:
        prev = out[-1] if out else None
        prev_kind = "num" if prev is not None and is_num(prev) else prev
        if t == "(" and prev_kind in value_end:
            out.append("*")
        elif is_num(t) and prev == ")":
            out.append("*")
        out.append(t)
    return out


PREC = {"+": 1, "-": 1, "×": 2, "÷": 2, "*": 2, "/": 2}


def is_num(t):
    """数字 token 可能带一元正负号前缀，如 -1、+3.5。"""
    return t[0].isdigit() or (t[0] in "+-" and len(t) > 1 and t[1].isdigit())


def to_rpn(tokens):
    """调度场算法转逆波兰式，并检查括号与运算符配对。"""
    tokens = insert_implicit_mul(tokens)
    out, ops = [], []
    prev = None
    for t in tokens:
        if is_num(t):
            if prev is not None and is_num(prev):
                raise MathError()  # 数字紧贴数字，如 2 3
            out.append(t)
        elif t in PREC:
            if prev is None or prev == "(" or prev in PREC:
                raise MathError()  # 如 3+×、(+、(×
            while ops and ops[-1] != "(" and PREC[ops[-1]] >= PREC[t]:
                out.append(ops.pop())
            ops.append(t)
        elif t == "(":
            if prev is not None and (prev[0].isdigit() or prev == ")"):
                raise MathError()
            ops.append(t)
        elif t == ")":
            if prev is None or prev in ("(",) + tuple(PREC):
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
