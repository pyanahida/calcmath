"""命令行计算器：支持 + - × ÷ * / ( ) 与小数，精确十进制运算，无浮点误差。"""

import re
from decimal import Decimal, DivisionUndefined, DivisionByZero, InvalidOperation


class MathError(Exception):
    """表达式不合法或无解。"""


TOKEN_RE = re.compile(r"\s*(\d+(?:\.\d+)?|[+\-×÷*/()])")
VALID_CHARS_RE = re.compile(r"^[\d+\-×÷*/().\s]+$")


def tokenize(s):
    """把字符串切成 token 列表，遇到非法字符直接报错。"""
    if not VALID_CHARS_RE.match(s):
        raise MathError()
    pos = 0
    tokens = []
    while pos < len(s):
        if s[pos].isspace():
            pos += 1
            continue
        m = TOKEN_RE.match(s, pos)
        if not m:
            raise MathError()
        tokens.append(m.group(1))
        pos = m.end()
    if not tokens:
        raise MathError()
    return tokens


# 一个「值」的结束 token：后面不能再紧跟一元正负号
_VALUE_END = {"NUM", ")"}


def insert_implicit_mul(tokens):
    """插入省略的乘号：2(3+4) -> 2*(3+4)，(1)(2) -> (1)*(2)。"""
    out = []
    for i, t in enumerate(tokens):
        if t in "(+-×÷*/" or t == ")":
            prev = out[-1] if out else None
            prev_kind = "NUM" if prev is not None and prev[0].isdigit() else prev
            if prev_kind in _VALUE_END and t == "(":
                out.append("*")
            elif prev_kind in _VALUE_END and t in "+-":
                # 2-3 是减法；只有前一个也是运算符时才是一元符号，此处不需插乘号
                pass
            if t in "+-":
                prev_is_op = prev in ("+", "-", "×", "÷", "*", "/", "(", None)
                if prev_is_op:
                    out.append("u+" if t == "+" else "u-")
                    continue
        if t[0].isdigit() and (out and (out[-1] == ")" or out[-1][0].isdigit())):
            out.append("*")
        out.append(t)
    return out


PREC = {"+": 1, "-": 1, "×": 2, "÷": 2, "*": 2, "/": 2, "u+": 3, "u-": 3}


def to_rpn(tokens):
    """调度场算法转逆波兰式，顺便检查括号与运算符配对。"""
    tokens = insert_implicit_mul(tokens)
    out, ops = [], []
    prev = None  # 上一个输出/运算符，用来判断合法性
    for t in tokens:
        if t[0].isdigit():
            if prev is not None and prev[0].isdigit():
                raise MathError()
            out.append(t)
        elif t in PREC:
            if prev is None or prev == "(" or prev in PREC:
                if t not in ("u+", "u-"):
                    raise MathError()  # 如 3+×、(+、*/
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
        raise MathError()  # 以运算符结尾
    while ops:
        if ops[-1] == "(":
            raise MathError()  # 左括号没有匹配
        out.append(ops.pop())
    if not out:
        raise MathError()
    return out


def apply_op(op, a, b=None):
    try:
        if op == "u+":
            return +a
        if op == "u-":
            return -a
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
    """Decimal 转字符串：去掉末尾多余的 0 和小数点，必要时用普通记法。"""
    s = format(d, "f").rstrip("0").rstrip(".")
    if s in ("", "-", "+", "-0"):
        return "0"
    return s


def evaluate(expr):
    tokens = tokenize(expr)
    rpn = to_rpn(tokens)
    stack = []
    for t in rpn:
        if t[0].isdigit():
            stack.append(Decimal(t))
        else:
            need = 1 if t in ("u+", "u-") else 2
            if len(stack) < need:
                raise MathError()
            if need == 1:
                stack.append(apply_op(t, stack.pop()))
            else:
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
