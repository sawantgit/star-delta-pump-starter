"""Small Structured Text runner for this project.

It reads the .st files in codesys/, checks names and types, translates them to
Python and runs them scan by scan on a simulated clock.

Why it exists: CODESYS cannot be run from here. This gives early evidence that
the logic is right. It is NOT the CODESYS compiler: it supports only the part of
the language used in this project, and passing here does not prove that CODESYS
will compile the code or behave identically.
"""

import copy
import ctypes
import datetime
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTS = {"INT", "DINT", "UINT", "UDINT", "BYTE", "WORD", "DWORD"}
REALS = {"REAL", "LREAL"}
WIDEN = {("INT", "DINT"), ("INT", "REAL"), ("INT", "LREAL"), ("DINT", "LREAL"),
         ("UDINT", "LREAL"), ("REAL", "LREAL")}
KEYWORDS = set("""IF THEN ELSIF ELSE END_IF CASE OF END_CASE FOR TO BY DO END_FOR EXIT RETURN
AND OR NOT XOR MOD TRUE FALSE VAR VAR_INPUT VAR_OUTPUT VAR_IN_OUT VAR_GLOBAL CONSTANT RETAIN
PERSISTENT END_VAR TYPE END_TYPE STRUCT END_STRUCT FUNCTION FUNCTION_BLOCK PROGRAM ARRAY STRING
BOOL INT DINT UINT UDINT REAL LREAL TIME DT WHILE REPEAT UNTIL AT""".split())


# Words that must not be used as names: IEC 61131-3 keywords and instruction-list operators
RESERVED = set("""ACTION END_ACTION STEP END_STEP INITIAL_STEP TRANSITION END_TRANSITION CONFIGURATION
RESOURCE TASK PROGRAM INTERFACE METHOD PROPERTY EXTENDS IMPLEMENTS SUPER THIS UNION WITH READ_ONLY READ_WRITE
VAR_ACCESS VAR_EXTERNAL VAR_CONFIG VAR_TEMP VAR_STAT PARAMS LD LDN ST STN S R JMP CAL RET ADD SUB MUL DIV GT GE
EQ NE LE LT SEL MUX LIMIT MIN MAX ABS SQRT EXP LN LOG SIN COS TAN MOVE TRUNC ADR SIZEOF SHL SHR ROL ROR
LEN LEFT RIGHT MID CONCAT INSERT DELETE REPLACE FIND TON TOF TP CTU CTD CTUD R_TRIG F_TRIG SR RS DATE TOD
LTIME LWORD LINT ULINT SINT USINT WSTRING CHAR POINTER REFERENCE ON""".split())


class STError(Exception):
    pass


# --------------------------------------------------------------------- lexer
TOKEN = re.compile(r"""
    (?P<ws>\s+) | (?P<c1>//[^\n]*) | (?P<c2>\(\*.*?\*\)) | (?P<pragma>\{[^}]*\})
  | (?P<time>\bT\#[0-9a-zA-Z_.]+) | (?P<dt>\bDT\#[0-9:\-]+)
  | (?P<real>\d+\.\d+(?:[eE][+-]?\d+)?) | (?P<int>\d+)
  | (?P<str>'[^']*') | (?P<id>[A-Za-z_]\w*)
  | (?P<op>:=|=>|<=|>=|<>|\.\.|[-+*/()\[\],;:.<>=])
""", re.X | re.S)


def lex(text, name):
    pos, line, out = 0, 1, []
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise STError(f"{name}:{line}: cannot read {text[pos:pos + 20]!r}")
        kind, val = m.lastgroup, m.group()
        if kind not in ("ws", "c1", "c2", "pragma"):
            if kind == "id" and val.upper() in KEYWORDS:
                kind = "kw"
                if val != val.upper():
                    raise STError(f"{name}:{line}: keyword {val} should be upper case")
            out.append((kind, val, line))
        line += val.count("\n")
        pos = m.end()
    out.append(("eof", "", line))
    return out


def parse_time(lit):
    total = 0.0
    for num, unit in re.findall(r"([\d.]+)(MS|S|M|H)", lit[2:].upper()):
        total += float(num) * {"MS": 1, "S": 1000, "M": 60000, "H": 3600000}[unit]
    return int(round(total))


def parse_dt(lit):
    y, mo, d, h, mi, s = (int(x) for x in re.split(r"[-:]", lit[3:]))
    return int(datetime.datetime(y, mo, d, h, mi, s, tzinfo=datetime.timezone.utc).timestamp())


# ----------------------------------------------------- runtime: standard blocks
class Clock:
    ms = 1000


class TON:
    INPUTS, OUTPUTS = {"IN": "BOOL", "PT": "TIME"}, {"Q": "BOOL", "ET": "TIME"}

    def __init__(self):
        self.IN, self.PT, self.Q, self.ET, self._t0 = False, 0, False, 0, None

    def run(self):
        if not self.IN:
            self._t0, self.Q, self.ET = None, False, 0
            return
        if self._t0 is None:
            self._t0 = Clock.ms
        self.ET = min(Clock.ms - self._t0, self.PT)
        self.Q = Clock.ms - self._t0 >= self.PT


class TOF(TON):
    def run(self):
        if self.IN:
            self._t0, self.Q, self.ET = None, True, 0
            return
        if self.Q:
            if self._t0 is None:
                self._t0 = Clock.ms
            self.ET = min(Clock.ms - self._t0, self.PT)
            self.Q = Clock.ms - self._t0 < self.PT


class R_TRIG:
    INPUTS, OUTPUTS = {"CLK": "BOOL"}, {"Q": "BOOL"}

    def __init__(self):
        self.CLK, self.Q, self._m = False, False, False

    def run(self):
        self.Q = self.CLK and not self._m
        self._m = self.CLK


STD_FB = {"TON": TON, "TOF": TOF, "R_TRIG": R_TRIG}


def f32(x):
    return ctypes.c_float(x).value


def rnd(x):
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


def index(i, lo, hi):
    if not lo <= i <= hi:
        raise STError(f"array index {i} outside {lo}..{hi}")
    return i - lo


def idiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def dt_text(s):
    t = datetime.datetime.fromtimestamp(s, datetime.timezone.utc)
    return "DT#" + t.strftime("%Y-%m-%d-%H:%M:%S")


CONV = {  # name: (argument type, result type, python code)
    "REAL_TO_LREAL": ("REAL", "LREAL", "float({})"), "LREAL_TO_REAL": ("LREAL", "REAL", "f32({})"),
    "TIME_TO_LREAL": ("TIME", "LREAL", "float({})"), "LREAL_TO_UDINT": ("LREAL", "UDINT", "rnd({})"),
    "UDINT_TO_LREAL": ("UDINT", "LREAL", "float({})"), "INT_TO_UDINT": ("INT", "UDINT", "({})"),
    "REAL_TO_INT": ("REAL", "INT", "rnd({})"), "INT_TO_STRING": ("INT", "STRING", "str({})"),
    "DT_TO_UDINT": ("DT", "UDINT", "({})"), "UDINT_TO_DT": ("UDINT", "DT", "({})"),
    "DT_TO_STRING": ("DT", "STRING", "dt_text({})"),
}


# -------------------------------------------------------------------- parser
class Unit:
    """One parsed object: enum, struct, gvl or pou."""


class Parser:
    def __init__(self, text, name):
        self.t, self.p, self.name = lex(text, name), 0, name

    def err(self, msg):
        raise STError(f"{self.name}:{self.t[self.p][2]}: {msg}, found {self.t[self.p][1]!r}")

    def peek(self, *vals):
        return self.t[self.p][1] in vals and self.t[self.p][0] in ("kw", "op")

    def take(self, *vals):
        if self.peek(*vals):
            self.p += 1
            return self.t[self.p - 1][1]
        return None

    def need(self, *vals):
        v = self.take(*vals)
        if v is None:
            self.err("expected " + " or ".join(vals))
        return v

    def ident(self):
        kind, val, _ = self.t[self.p]
        if kind != "id":
            self.err("expected a name")
        self.p += 1
        return val

    def sint(self):
        neg = bool(self.take("-"))
        if self.t[self.p][0] != "int":
            self.err("expected a whole number")
        self.p += 1
        return -int(self.t[self.p - 1][1]) if neg else int(self.t[self.p - 1][1])

    # --- types and declarations
    def type_(self):
        if self.take("ARRAY"):
            self.need("[")
            lo = self.sint()
            self.need("..")
            hi = self.sint()
            self.need("]")
            self.need("OF")
            return ("ARRAY", lo, hi, self.type_())
        if self.take("STRING"):
            n = 80
            if self.take("("):
                n = self.sint()
                self.need(")")
            return ("STRING", n)
        kind, val, _ = self.t[self.p]
        if kind not in ("id", "kw"):
            self.err("expected a type")
        self.p += 1
        return val

    def init(self):
        if self.take("["):
            items = [self.expr()]
            while self.take(","):
                items.append(self.expr())
            self.need("]")
            return ("list", items)
        return self.expr()

    def new_name(self):
        name = self.ident()
        if name.upper() in RESERVED:
            self.p -= 1
            self.err("reserved word used as a name")
        return name

    def var_lines(self, end):
        out = []
        while not self.take(end):
            line = self.t[self.p][2]
            name = self.new_name()
            self.need(":")
            typ = self.type_()
            init = self.init() if self.take(":=") else None
            self.need(";")
            out.append((name, typ, init, line))
        return out

    def unit(self):
        u = Unit()
        u.file = self.name
        if self.take("TYPE"):
            u.name = self.ident()
            self.need(":")
            if self.take("STRUCT"):
                u.kind, u.vars = "struct", self.var_lines("END_STRUCT")
            else:
                u.kind, u.members = "enum", {}
                self.need("(")
                while True:
                    m = self.new_name()
                    self.need(":=")
                    u.members[m] = self.sint()
                    if not self.take(","):
                        break
                self.need(")")
                self.need("INT")
                self.need(";")
            self.need("END_TYPE")
        elif self.peek("VAR_GLOBAL"):
            self.p += 1
            u.kind, u.name = "gvl", Path(self.name).stem
            u.retain = bool(self.take("RETAIN"))
            u.vars = self.var_lines("END_VAR")
        else:
            u.kind = self.need("FUNCTION_BLOCK", "FUNCTION", "PROGRAM")
            u.name = self.ident()
            u.ret = None
            if u.kind == "FUNCTION":
                self.need(":")
                u.ret = self.type_()
            u.sections = {"VAR_INPUT": [], "VAR_OUTPUT": [], "VAR_IN_OUT": [], "VAR": [], "CONST": []}
            while self.peek("VAR", "VAR_INPUT", "VAR_OUTPUT", "VAR_IN_OUT"):
                sec = self.need("VAR", "VAR_INPUT", "VAR_OUTPUT", "VAR_IN_OUT")
                if self.take("CONSTANT"):
                    sec = "CONST"
                u.sections[sec] += self.var_lines("END_VAR")
            u.body = self.block("")
        if self.t[self.p][0] != "eof":
            self.err("unexpected text after the end")
        if u.name != Path(self.name).stem:
            raise STError(f"{self.name}: object {u.name} does not match the file name")
        return u

    # --- statements
    def block(self, *ends):
        out = []
        while True:
            if self.t[self.p][0] == "eof":
                if ends == ("",):
                    return out
                self.err("missing " + " or ".join(ends))
            if self.peek(*ends) or (("LABEL" in ends) and self.at_label()):
                return out
            out.append(self.statement())

    def at_label(self):
        """In a CASE body: is this the start of the next 'label:'?"""
        q = self.p
        while self.t[q][0] in ("int", "id") or self.t[q][1] in (".", ",", "..", "-"):
            q += 1
        return q > self.p and self.t[q][1] == ":"

    def statement(self):
        line = self.t[self.p][2]
        if self.take(";"):
            return ("empty", line)
        if self.take("IF"):
            arms = [(self.expr(), self.need("THEN") and self.block("ELSIF", "ELSE", "END_IF"))]
            other = []
            while True:
                w = self.need("ELSIF", "ELSE", "END_IF")
                if w == "ELSIF":
                    c = self.expr()
                    self.need("THEN")
                    arms.append((c, self.block("ELSIF", "ELSE", "END_IF")))
                elif w == "ELSE":
                    other = self.block("END_IF")
                else:
                    break
            self.take(";")
            return ("if", line, arms, other)
        if self.take("CASE"):
            sel = self.expr()
            self.need("OF")
            arms, other = [], []
            while not self.peek("ELSE", "END_CASE"):
                labels = [self.expr()]
                while self.take(","):
                    labels.append(self.expr())
                self.need(":")
                arms.append((labels, self.block("ELSE", "END_CASE", "LABEL")))
            if self.take("ELSE"):
                other = self.block("END_CASE")
            self.need("END_CASE")
            self.take(";")
            return ("case", line, sel, arms, other)
        if self.take("FOR"):
            var = self.postfix()
            self.need(":=")
            a = self.expr()
            self.need("TO")
            b = self.expr()
            self.need("DO")
            body = self.block("END_FOR")
            self.need("END_FOR")
            self.take(";")
            return ("for", line, var, a, b, body)
        if self.take("EXIT"):
            self.need(";")
            return ("exit", line)
        if self.take("RETURN"):
            self.need(";")
            return ("return", line)
        target = self.postfix()
        if self.take(":="):
            e = self.expr()
            self.need(";")
            return ("assign", line, target, e)
        self.need(";")
        if target[0] != "call":
            self.err("expected := or a call")
        return ("callstmt", line, target)

    # --- expressions, lowest priority first
    def binary(self, ops, sub):
        e = sub()
        while self.peek(*ops):
            line, op = self.t[self.p][2], self.need(*ops)
            e = ("bin", line, op, e, sub())
        return e

    def expr(self):
        return self.binary(("OR",), self.xor_)

    def xor_(self):
        return self.binary(("XOR",), self.and_)

    def and_(self):
        return self.binary(("AND",), self.equality)

    def equality(self):
        return self.binary(("=", "<>"), self.compare)

    def compare(self):
        return self.binary(("<", ">", "<=", ">="), self.sum_)

    def sum_(self):
        return self.binary(("+", "-"), self.term)

    def term(self):
        return self.binary(("*", "/", "MOD"), self.unary)

    def unary(self):
        line = self.t[self.p][2]
        if self.take("NOT"):
            return ("un", line, "NOT", self.unary())
        if self.take("-"):
            return ("un", line, "-", self.unary())
        return self.postfix()

    def postfix(self):
        kind, val, line = self.t[self.p]
        if self.take("("):
            e = self.expr()
            self.need(")")
            return ("paren", line, e)
        if self.take("TRUE", "FALSE"):
            return ("lit", line, "BOOL", val == "TRUE")
        lits = {"int": lambda: ("LITINT", int(val)), "real": lambda: ("LITREAL", float(val)),
                "str": lambda: ("STRING", val[1:-1]), "time": lambda: ("TIME", parse_time(val)),
                "dt": lambda: ("DT", parse_dt(val))}
        if kind in lits:
            self.p += 1
            return ("lit", line) + lits[kind]()
        if kind == "kw" and val == "TIME":
            self.p += 1
            e = ("name", line, val)
        else:
            e = ("name", line, self.ident())
        while True:
            if self.take("."):
                e = ("dot", line, e, self.ident())
            elif self.take("["):
                i = self.expr()
                self.need("]")
                e = ("idx", line, e, i)
            elif self.take("("):
                args = []
                while not self.take(")"):
                    n, mode = None, None
                    if self.t[self.p][0] == "id" and self.t[self.p + 1][1] in (":=", "=>"):
                        n = self.ident()
                        mode = self.need(":=", "=>")
                    args.append((n, mode, self.expr()))
                    if not self.peek(")"):
                        self.need(",")
                e = ("call", line, e, args)
            else:
                return e


# ---------------------------------------------------------- checker + translator
class Compiler:
    def __init__(self, units):
        self.units = {u.name: u for u in units}
        self.warnings = []
        lower = {}
        for n in self.units:
            if n.lower() in lower:
                raise STError(f"{n} and {lower[n.lower()]} are the same name in CODESYS")
            lower[n.lower()] = n
        self.src = []

    def err(self, line, msg):
        raise STError(f"{self.u.file}:{line}: {msg}")

    @staticmethod
    def base(t):
        return t[0] if isinstance(t, tuple) else t

    def is_enum(self, t):
        return isinstance(t, str) and t in self.units and self.units[t].kind == "enum"

    def is_fb(self, t):
        return isinstance(t, str) and (t in STD_FB or (
            t in self.units and self.units[t].kind == "FUNCTION_BLOCK"))

    def assignable(self, to, frm):
        a, b = self.base(to), self.base(frm)
        if to == frm or (a == b == "STRING"):
            return True
        if b == "LITINT":
            return a in INTS or a in REALS
        if b == "LITREAL":
            return a in REALS
        if self.is_enum(frm):
            return a == "INT"
        return (a, b) != (b, a) and (b, a) in WIDEN

    # --- default values
    def default(self, t, init=None):
        b = self.base(t)
        if b == "ARRAY":
            _, lo, hi, el = t
            if init is not None:
                items = [self.expr(x) for x in init[1]]
                if len(items) != hi - lo + 1:
                    raise STError(f"{self.u.file}: array needs {hi - lo + 1} values, has {len(items)}")
                for code, it in items:
                    if not self.assignable(el, it):
                        raise STError(f"{self.u.file}: wrong type {it} in array start values")
                return "[" + ", ".join(c for c, _ in items) + "]"
            return f"[{self.default(el)} for _ in range({hi - lo + 1})]"
        if init is not None:
            code, it = self.expr(init)
            if not self.assignable(t, it):
                raise STError(f"{self.u.file}: start value of type {it} does not fit {t}")
            self.check_len(t, init, 0)
            return f"f32({code})" if b == "REAL" else code
        if b == "BOOL":
            return "False"
        if b in REALS:
            return "0.0"
        if b == "STRING":
            return "''"
        if b in INTS or b in ("TIME", "DT") or self.is_enum(t):
            return "0"
        if t in STD_FB or (t in self.units and self.units[t].kind in ("struct", "FUNCTION_BLOCK")):
            return f"{t}()"
        raise STError(f"{self.u.file}: unknown type {t}")

    def check_len(self, t, e, line):
        if self.base(t) == "STRING" and e[0] == "lit" and len(e[3]) > t[1]:
            self.err(line or e[1], f"text of {len(e[3])} characters does not fit STRING({t[1]})")

    # --- names
    def lookup(self, name, line):
        if name in self.locals:
            self.used.add(name)
            t, sec = self.locals[name]
            return (f"v_{name}" if self.u.kind == "FUNCTION" else f"s.{name}"), t, sec
        for n in self.locals:
            if n.lower() == name.lower():
                self.err(line, f"{name} is written as {n} in the declaration")
        return None

    def members(self, t):
        if t in STD_FB:
            return {**STD_FB[t].INPUTS, **STD_FB[t].OUTPUTS}
        u = self.units[t]
        if u.kind == "struct":
            return {n: ty for n, ty, _, _ in u.vars}
        return {n: ty for sec in ("VAR_INPUT", "VAR_OUTPUT", "VAR_IN_OUT") for n, ty, _, _ in u.sections[sec]}

    # --- expressions: return (python code, type)
    def expr(self, e, target=False):
        k, line = e[0], e[1]
        if k == "lit":
            return repr(e[3]), e[2] if e[2] != "STRING" else ("STRING", len(e[3]))
        if k == "paren":
            c, t = self.expr(e[2])
            return f"({c})", t
        if k == "name":
            hit = self.lookup(e[2], line)
            if not hit:
                self.err(line, f"{e[2]} is not declared")
            if target and hit[2] in ("VAR_INPUT", "CONST"):
                self.err(line, f"{e[2]} is an input or constant and must not be written")
            return hit[0], hit[1]
        if k == "dot":
            if e[2][0] == "name" and not (e[2][2] in self.locals):
                owner = self.units.get(e[2][2])
                if owner is None:
                    self.err(line, f"{e[2][2]} is not declared")
                if owner.kind == "enum":
                    if e[3] not in owner.members:
                        self.err(line, f"{owner.name} has no member {e[3]}")
                    return str(owner.members[e[3]]), owner.name
                if owner.kind == "gvl":
                    types = {n: t for n, t, _, _ in owner.vars}
                    if e[3] not in types:
                        self.err(line, f"{owner.name} has no variable {e[3]}")
                    self.gused.add((owner.name, e[3]))
                    return f"{owner.name}.{e[3]}", types[e[3]]
                self.err(line, f"cannot use {owner.name} here")
            c, t = self.expr(e[2], target)
            if self.base(t) == "ARRAY" or t not in STD_FB and t not in self.units:
                self.err(line, f".{e[3]} used on type {t}")
            mem = self.members(t)
            if e[3] not in mem:
                self.err(line, f"{t} has no member {e[3]}")
            if target and self.is_fb(t):
                self.err(line, f"do not write {t}.{e[3]} from outside")
            return f"{c}.{e[3]}", mem[e[3]]
        if k == "idx":
            c, t = self.expr(e[2], target)
            if self.base(t) != "ARRAY":
                self.err(line, "index used on something that is not an array")
            i, it = self.expr(e[3])
            if not (self.base(it) in INTS or it == "LITINT" or self.is_enum(it)):
                self.err(line, f"array index has type {it}")
            return f"{c}[index({i}, {t[1]}, {t[2]})]", t[3]
        if k == "un":
            c, t = self.expr(e[3])
            if e[2] == "NOT":
                if t != "BOOL":
                    self.err(line, f"NOT used on {t}")
                return f"(not {c})", "BOOL"
            return f"(-{c})", t
        if k == "bin":
            return self.bin(e)
        if k == "call":
            return self.call(e, statement=False)
        raise AssertionError(k)

    def common(self, a, b):
        """Common type of two operands, or None."""
        if a == b:
            return a
        if self.assignable(a, b):
            return "INT" if self.is_enum(a) else a
        if self.assignable(b, a):
            return "INT" if self.is_enum(b) else b
        return None

    def bin(self, e):
        _, line, op, l, r = e
        (a, ta), (b, tb) = self.expr(l), self.expr(r)
        if op in ("AND", "OR", "XOR"):
            if ta != "BOOL" or tb != "BOOL":
                self.err(line, f"{op} used on {ta} and {tb}")
            return (f"({a} != {b})" if op == "XOR" else f"({a} {op.lower()} {b})"), "BOOL"
        t = self.common(ta, tb)
        if t is None:
            self.err(line, f"{op} mixes {ta} and {tb}")
        if op in ("=", "<>", "<", ">", "<=", ">="):
            if op in ("=", "<>") and self.base(t) in ("STRUCT", "ARRAY"):
                self.err(line, "cannot compare structures")
            return f"({a} {({'=': '==', '<>': '!='}).get(op, op)} {b})", "BOOL"
        if self.is_enum(ta) or self.is_enum(tb) or self.base(t) in ("BOOL", "STRING", "DT"):
            self.err(line, f"arithmetic on {ta} and {tb}")
        if op == "MOD":
            return f"({a} % {b})", t
        if op == "/" and (t in INTS or t == "LITINT"):
            return f"idiv({a}, {b})", t
        code = f"({a} {op} {b})"
        if t == "TIME":
            code = f"({code} & 0xFFFFFFFF)"
        return code, t

    def call(self, e, statement):
        _, line, fn, args = e
        if fn[0] == "name" and fn[2] not in self.locals:
            name = fn[2]
            if name in CONV:
                want, ret, py = CONV[name]
                c, t = self.expr(args[0][2])
                if len(args) != 1 or not self.assignable(want, t) and self.base(t) != want:
                    self.err(line, f"{name} given {t}")
                if self.base(t) != want and t not in ("LITINT", "LITREAL"):
                    self.err(line, f"{name} given {t}")
                return py.format(c), ("STRING", 80) if ret == "STRING" else ret
            if name == "TIME":
                return "Clock.ms", "TIME"
            if name in ("MIN", "MAX"):
                (a, ta), (b, tb) = (self.expr(x[2]) for x in args)
                t = self.common(ta, tb)
                if t is None:
                    self.err(line, f"{name} mixes {ta} and {tb}")
                return f"{name.lower()}({a}, {b})", t
            if name == "CONCAT":
                (a, ta), (b, tb) = (self.expr(x[2]) for x in args)
                if self.base(ta) != "STRING" or self.base(tb) != "STRING":
                    self.err(line, "CONCAT needs two strings")
                return f"({a} + {b})", ("STRING", 255)
            u = self.units.get(name)
            if u is None:
                self.err(line, f"{name} is not declared")
            if u.kind == "FUNCTION":
                want = {n: t for n, t, _, _ in u.sections["VAR_INPUT"]}
                got = {}
                for n, mode, x in args:
                    if n not in want:
                        self.err(line, f"{name} has no input {n}")
                    c, t = self.expr(x)
                    if not self.assignable(want[n], t):
                        self.err(line, f"{name}.{n} needs {want[n]}, given {t}")
                    got[n] = c
                if set(got) != set(want):
                    self.err(line, f"{name} is missing {sorted(set(want) - set(got))}")
                return f"{name}({', '.join(f'{n}={c}' for n, c in got.items())})", u.ret
            if u.kind == "PROGRAM" and statement:
                return self.invoke(line, f"_prg['{name}']", name, args), None
            self.err(line, f"{name} cannot be called here")
        c, t = self.expr(fn)
        if not (statement and self.is_fb(t)):
            self.err(line, "only function block instances can be called")
        return self.invoke(line, c, t, args), None

    def invoke(self, line, inst, typ, args):
        """Set inputs, run the block, copy in-outs back. Returns a list of lines."""
        if typ in STD_FB:
            ins, inout, outs = STD_FB[typ].INPUTS, {}, STD_FB[typ].OUTPUTS
        else:
            s = self.units[typ].sections
            ins, inout, outs = ({n: t for n, t, _, _ in s[x]} for x in ("VAR_INPUT", "VAR_IN_OUT", "VAR_OUTPUT"))
        pre, post, seen = [f"_i = {inst}"], [], set()
        for n, mode, x in args:
            if n is None:
                self.err(line, f"{typ}: name every parameter")
            if mode == "=>":
                self.err(line, "=> is not used in this project")
            want = ins.get(n, inout.get(n))
            if want is None:
                self.err(line, f"{typ} has no input {n}")
            if n in seen:
                self.err(line, f"{n} is given twice")
            seen.add(n)
            c, t = self.expr(x, target=n in inout)
            if n in inout and t != want or not self.assignable(want, t):
                self.err(line, f"{typ}.{n} needs {want}, given {t}")
            pre.append(f"_v_{n} = {f'f32({c})' if want == 'REAL' else c}")
            if n in inout and not (isinstance(want, str) and want in self.units):
                post.append(f"{c} = _i.{n}")
        missing = set(inout) - seen
        if missing:
            self.err(line, f"{typ}: VAR_IN_OUT {sorted(missing)} not connected")
        skipped = [n for n in ins if n not in seen]
        if skipped and typ not in STD_FB:
            self.warnings.append(f"{self.u.file}:{line}: {typ} input {skipped} not connected")
        return pre + [f"_i.{n} = _v_{n}" for n, _, _ in args] + ["_i.run()"] + post

    # --- statements
    def stmts(self, body, ind):
        out = []
        pad = "    " * ind
        for s in body:
            k, line = s[0], s[1]
            if k == "empty":
                out.append(pad + "pass")
            elif k == "assign":
                c, t = self.expr(s[2], target=True)
                v, vt = self.expr(s[3])
                if not self.assignable(t, vt):
                    self.err(line, f"cannot assign {vt} to {t}")
                self.check_len(t, s[3], line)
                b = self.base(t)
                if b == "REAL":
                    v = f"f32({v})"
                elif b == "STRING":
                    v = f"({v})[:{t[1]}]"
                elif b == "ARRAY" or (t in self.units and self.units[t].kind == "struct"):
                    v = f"copy.deepcopy({v})" if b != "ARRAY" else f"list({v})"
                out.append(f"{pad}{c} = {v}")
            elif k == "callstmt":
                lines, _ = self.call(s[2], statement=True)
                if isinstance(lines, str):
                    self.err(line, "function result is not used")
                out += [pad + x for x in lines]
            elif k == "if":
                for i, (cond, blk) in enumerate(s[2]):
                    c, t = self.expr(cond)
                    if t != "BOOL":
                        self.err(line, f"IF needs BOOL, given {t}")
                    out.append(f"{pad}{'if' if i == 0 else 'elif'} {c}:")
                    out += self.stmts(blk, ind + 1) or [pad + "    pass"]
                if s[3]:
                    out.append(pad + "else:")
                    out += self.stmts(s[3], ind + 1)
            elif k == "case":
                sel, st = self.expr(s[2])
                out.append(f"{pad}_sel = {sel}")
                seen = set()
                for i, (labels, blk) in enumerate(s[3]):
                    vals = []
                    for lab in labels:
                        c, t = self.expr(lab)
                        if not (t == st or self.assignable(st, t)):
                            self.err(line, f"CASE label {t} does not fit {st}")
                        if c in seen:
                            self.err(line, f"CASE label {c} appears twice")
                        seen.add(c)
                        vals.append(c)
                    out.append(f"{pad}{'if' if i == 0 else 'elif'} _sel in ({', '.join(vals)},):")
                    out += self.stmts(blk, ind + 1) or [pad + "    pass"]
                if self.is_enum(st) and not s[4]:
                    missing = {str(v) for v in self.units[st].members.values()} - seen
                    if missing:
                        self.err(line, f"CASE does not cover {st} values {sorted(missing)}")
                if s[4]:
                    out.append(pad + "else:")
                    out += self.stmts(s[4], ind + 1)
            elif k == "for":
                v, vt = self.expr(s[2], target=True)
                (a, ta), (b, tb) = self.expr(s[3]), self.expr(s[4])
                if vt != "INT" or not self.assignable("INT", ta) or not self.assignable("INT", tb):
                    self.err(line, "FOR needs INT")
                out.append(f"{pad}for {v} in range({a}, {b} + 1):")
                out += self.stmts(s[5], ind + 1) or [pad + "    pass"]
            elif k == "exit":
                out.append(pad + "break")
            elif k == "return":
                out.append(pad + ("return v_" + self.u.name if self.u.kind == "FUNCTION" else "return"))
        return out

    # --- whole objects
    def compile(self):
        self.gused = set()
        self.locals, self.used = {}, set()
        L = self.src
        order = [u for u in self.units.values() if u.kind == "struct"]
        order += [u for u in self.units.values() if u.kind in ("FUNCTION_BLOCK", "PROGRAM", "FUNCTION")]
        order += [u for u in self.units.values() if u.kind == "gvl"]
        for u in order:
            self.u, self.locals, self.used = u, {}, set()
            if u.kind in ("struct", "gvl"):
                L.append(f"class {'_T_' if u.kind == 'gvl' else ''}{u.name}:")
                L.append("    def __init__(s):")
                L += [f"        s.{n} = {self.default(t, i)}" for n, t, i, _ in u.vars]
                self.unique([v[0] for v in u.vars])
                if u.kind == "gvl":
                    L.append(f"{u.name} = _T_{u.name}()")
                continue
            for sec, vs in u.sections.items():
                for n, t, i, line in vs:
                    self.locals[n] = (t, sec)
            self.unique([v[0] for vs in u.sections.values() for v in vs])
            allv = [v for sec, vs in u.sections.items() if sec != "VAR_IN_OUT" for v in vs]
            if u.kind == "FUNCTION":
                self.locals[u.name] = (u.ret, "VAR")
                ins = [v[0] for v in u.sections["VAR_INPUT"]]
                L.append(f"def {u.name}({', '.join(ins)}):")
                L += [f"    v_{n} = {n}" for n in ins]
                L += [f"    v_{n} = {self.default(t, i)}" for n, t, i, _ in allv if n not in ins]
                L.append(f"    v_{u.name} = {self.default(u.ret)}")
                L += self.stmts(u.body, 1)
                L.append(f"    return v_{u.name}")
                self.used.add(u.name)
            else:
                L.append(f"class {u.name}:")
                L.append("    def __init__(s):")
                L += [f"        s.{n} = {self.default(t, i)}" for n, t, i, _ in allv]
                L += [f"        s.{n} = None" for n, _, _, _ in u.sections["VAR_IN_OUT"]] or ["        pass"]
                L.append("    def run(s):")
                L += self.stmts(u.body, 2) or ["        pass"]
            for n, (t, sec) in self.locals.items():
                if n not in self.used and sec != "VAR_OUTPUT":
                    self.warnings.append(f"{u.file}: {n} is declared but never used")
        for u in order:
            if u.kind == "gvl":
                for n, _, _, _ in u.vars:
                    if (u.name, n) not in self.gused:
                        self.warnings.append(f"{u.file}: {n} is declared but no code uses it")
        return "\n".join(L)

    def unique(self, names):
        low = [n.lower() for n in names]
        dup = {n for n in names if low.count(n.lower()) > 1}
        if dup:
            raise STError(f"{self.u.file}: duplicate names {sorted(dup)}")


# ------------------------------------------------------------------- simulated PLC
class PLC:
    """Loads the project and runs PRG_Main once per scan."""

    def __init__(self, patch=None):
        from build_ladder import ladder_as_st
        units, texts = [], {}
        for f in sorted((ROOT / "codesys").rglob("*.st")):
            texts[f.name] = f.read_text(encoding="utf-8")
        texts.update(ladder_as_st())
        for name, (old, new) in (patch or {}).items():
            if texts[name].count(old) != 1:
                raise STError(f"patch text not found exactly once in {name}")
            texts[name] = texts[name].replace(old, new)
        for name, text in texts.items():
            units.append(Parser(text, name).unit())
        comp = Compiler(units)
        self.python = comp.compile()
        self.warnings = comp.warnings
        self.units = comp.units
        self._code = compile(self.python, "generated", "exec")
        self.scan_ms = 10
        self._start(retained=None)

    def _start(self, retained):
        env = {"copy": copy, "Clock": Clock, "f32": f32, "rnd": rnd, "index": index,
               "idiv": idiv, "dt_text": dt_text, "STError": STError, "_prg": {}, **STD_FB}
        exec(self._code, env)
        for u in self.units.values():
            if u.kind == "PROGRAM":
                env["_prg"][u.name] = env[u.name]()
        self.env = env
        if retained is not None:
            env["GVL_Retain"].__dict__.update(retained.__dict__)

    def __getattr__(self, name):
        env = self.__dict__.get("env", {})
        if name in env.get("_prg", {}):
            return env["_prg"][name]
        if name in env:
            return env[name]
        raise AttributeError(name)

    def scan(self):
        Clock.ms = (Clock.ms + self.scan_ms) & 0xFFFFFFFF
        self.env["_prg"]["PRG_Main"].run()

    def warm_reset(self):
        """PLC power cycle: everything restarts except RETAIN variables."""
        self._start(retained=self.env["GVL_Retain"])


if __name__ == "__main__":
    plc = PLC()
    print(f"{len(plc.units)} objects read, names and types consistent.")
    for w in plc.warnings:
        print("note:", w)
