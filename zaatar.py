#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
لغة زعتر ZaatarLang 3.1 - لغة برمجة عربية بسيطة من Crowworx
مفسّر صغير: يقرأ ملفات .zt وينفّذها.
"""
import sys, re, os, io, contextlib, math, random, time, json, html, sqlite3, urllib.request, urllib.parse, ipaddress, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime

KEYWORDS = {"اطبع","خلي","لو","وإلا","طالما","كرر","مرات","دالة","ارجع","صح","غلط","و","أو","مش","فاضي"}
VERSION = "3.1.0"
sys.setrecursionlimit(10000)
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
MAX_FILE_BYTES = 10_000_000
MAX_FETCH_BYTES = 2_000_000
MAX_BODY_BYTES = 1_000_000
MAX_REPEAT = 1_000_000

def safe_path(base_dir, path):
    """Resolve path inside base_dir; block ../ traversal and symlink escapes."""
    base = os.path.realpath(base_dir)
    full = os.path.realpath(os.path.join(base, str(path)))
    if os.path.commonpath([base, full]) != base:
        raise ZaatarError("blocked: file path escapes the project folder")
    return full

def safe_link(url):
    text = str(url).strip()
    scheme = urllib.parse.urlparse(text).scheme.lower()
    if scheme and scheme not in ("http", "https", "mailto"):
        return "#blocked"
    return text

def safe_color(color):
    text = str(color).strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3,8}", text) or re.fullmatch(r"[a-zA-Z]{3,20}", text):
        return text
    return "#1d5c38"

class ZaatarError(Exception): pass
class ReturnSignal(Exception):
    def __init__(self, value): self.value = value
class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass
class ZaatarFunction:
    def __init__(self, name, params, body, env, expr_body=None):
        self.name, self.params, self.body, self.env = name, params, body, env
        self.expr_body = expr_body
class ZaatarClass:
    def __init__(self, name, methods):
        self.name, self.methods = name, methods
class ZaatarObject:
    def __init__(self, cls):
        self.cls, self.fields = cls, {}

# ---------- المحلّل اللفظي ----------
TOKEN_RE = re.compile(r"""
    (?P<space>[ \t]+)
  | (?P<comment>\#.*|//.*)
  | (?P<string>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
  | (?P<number>[0-9٠-٩]+(?:\.[0-9٠-٩]+)?)
  | (?P<op>=>|\*\*|==|!=|>=|<=|\+=|-=|\*=|/=|\+|-|\*|/|%|>|<|=|\(|\)|\[|\]|\{|\}|,|:|\.|;)
  | (?P<name>[^\s\(\)\[\]\{\}\,\:\.\;\/\+\-\*\/%><=!\"'#]+)
""", re.VERBOSE)

class Token:
    def __init__(self, kind, value, line):
        self.kind, self.value, self.line = kind, value, line
    def __repr__(self): return f"Token({self.kind},{self.value!r})"

def tokenize_line(text, line_no):
    tokens, pos = [], 0
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        if not m:
            raise ZaatarError(f"سطر {line_no}: رمز مش مفهوم عند: {text[pos:pos+10]}")
        pos = m.end()
        kind = m.lastgroup
        if kind in ("space", "comment"):
            if kind == "comment": break
            continue
        value = m.group()
        if kind == "number":
            value = value.translate(AR_DIGITS)
            value = float(value) if "." in value else int(value)
        elif kind == "string":
            value = value[1:-1].replace("\\\\", "\0").replace("\\n", "\n").replace("\\t", "\t").replace("\\r", "\r").replace('\\"', '"').replace("\\'", "'").replace("\0", "\\")
        tokens.append(Token(kind, value, line_no))
    return tokens

# ---------- بناء الشجرة من الأسطر والمسافات ----------
class Line:
    def __init__(self, indent, tokens, no):
        self.indent, self.tokens, self.no = indent, tokens, no

def read_lines(source):
    lines = []
    for no, raw in enumerate(source.splitlines(), 1):
        if not raw.strip() or raw.strip().startswith("#") or raw.strip().startswith("//"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        lines.append(Line(indent, tokenize_line(raw.strip(), no), no))
    return lines

# ---------- محلّل التعبيرات ----------
class ExprParser:
    def __init__(self, tokens, line_no):
        self.toks, self.i, self.line_no = tokens, 0, line_no
    def peek(self): return self.toks[self.i] if self.i < len(self.toks) else None
    def next(self):
        t = self.peek(); self.i += 1; return t
    def expect_op(self, op):
        t = self.next()
        if not t or t.value != op:
            raise ZaatarError(f"سطر {self.line_no}: كنت متوقع '{op}'")
    def parse(self):
        node = self.parse_or()
        if self.i < len(self.toks):
            raise ZaatarError(f"سطر {self.line_no}: زيادة مش مفهومة: {self.toks[self.i].value}")
        return node
    def parse_or(self):
        node = self.parse_and()
        while self.peek() and self.peek().value in ("أو", "or"):
            self.next(); node = ("or", node, self.parse_and())
        return node
    def parse_and(self):
        node = self.parse_cmp()
        while self.peek() and self.peek().value in ("و", "and"):
            self.next(); node = ("and", node, self.parse_cmp())
        return node
    def parse_cmp(self):
        node = self.parse_add()
        while self.peek() and self.peek().value in ("==","!=" ,">","<",">=","<="):
            op = self.next().value; node = ("bin", op, node, self.parse_add())
        return node
    def parse_add(self):
        node = self.parse_mul()
        while self.peek() and self.peek().value in ("+","-"):
            op = self.next().value; node = ("bin", op, node, self.parse_mul())
        return node
    def parse_mul(self):
        node = self.parse_unary()
        while self.peek() and self.peek().value in ("*","/","%"):
            op = self.next().value; node = ("bin", op, node, self.parse_unary())
        return node
    def parse_args(self):
        self.expect_op("("); args = []
        if not (self.peek() and self.peek().value == ")"):
            while True:
                args.append(self.parse_or())
                if self.peek() and self.peek().value == ",":
                    self.next(); continue
                break
        self.expect_op(")")
        return args
    def parse_unary(self):
        t = self.peek()
        if t and t.value == "-":
            self.next(); return ("neg", self.parse_unary())
        if t and t.value in ("مش", "not"):
            self.next(); return ("not", self.parse_unary())
        node = self.parse_postfix()
        if self.peek() and self.peek().value == "**":
            self.next(); return ("bin", "**", node, self.parse_unary())
        return node
    def parse_postfix(self):
        node = self.parse_atom()
        while True:
            t = self.peek()
            if t and t.value == "[":
                self.next(); idx = self.parse_or(); self.expect_op("]")
                node = ("index", node, idx)
            elif t and t.value == ".":
                self.next(); name = self.next()
                if not name or name.kind != "name":
                    raise ZaatarError(f"سطر {self.line_no}: اسم ناقص بعد النقطة")
                node = ("attr", node, name.value)
            elif t and t.value == "(":
                node = ("callx", node, self.parse_args())
            else:
                return node
    def parse_atom(self):
        t = self.next()
        if t is None:
            raise ZaatarError(f"سطر {self.line_no}: تعبير ناقص")
        if t.kind in ("number", "string"):
            return ("lit", t.value)
        if t.value == "(":
            node = self.parse_or(); self.expect_op(")"); return node
        if t.value in ("صح", "true"): return ("lit", True)
        if t.value in ("غلط", "false"): return ("lit", False)
        if t.value in ("فاضي", "null", "none"): return ("lit", None)
        if t.value in ("fn", "lambda"):
            self.expect_op("(")
            params = []
            while self.peek() and self.peek().value != ")":
                param = self.next()
                if param.kind != "name":
                    raise ZaatarError(f"line {self.line_no}: parameter name expected")
                params.append(param.value)
                if self.peek() and self.peek().value == ",":
                    self.next()
            self.expect_op(")")
            self.expect_op("=>")
            return ("lambda", params, self.parse_or())
        if t.value == "[":
            items = []
            if not (self.peek() and self.peek().value == "]"):
                while True:
                    items.append(self.parse_or())
                    if self.peek() and self.peek().value == ",":
                        self.next(); continue
                    break
            self.expect_op("]")
            return ("list", items)
        if t.value == "{":
            pairs = []
            if not (self.peek() and self.peek().value == "}"):
                while True:
                    key = self.next()
                    if not key or key.kind not in ("name", "string"):
                        raise ZaatarError(f"سطر {self.line_no}: مفتاح الخريطة لازم يكون اسم أو نص")
                    self.expect_op(":")
                    pairs.append((key.value, self.parse_or()))
                    if self.peek() and self.peek().value == ",":
                        self.next(); continue
                    break
            self.expect_op("}")
            return ("dict", pairs)
        if t.kind == "name":
            return ("var", t.value)
        raise ZaatarError(f"سطر {self.line_no}: رمز مش متوقع: {t.value}")

def parse_expr(tokens, line_no):
    return ExprParser(tokens, line_no).parse()

# ---------- محلّل الجمل ----------
class Parser:
    def __init__(self, lines):
        self.lines, self.i = lines, 0
    def parse_block(self, indent):
        stmts = []
        while self.i < len(self.lines) and self.lines[self.i].indent >= indent:
            if self.lines[self.i].indent > indent:
                raise ZaatarError(f"سطر {self.lines[self.i].no}: مسافات زيادة من غير سبب")
            stmts.append(self.parse_stmt(indent))
        return stmts
    def child_block(self, parent_indent, header_no):
        if self.i >= len(self.lines) or self.lines[self.i].indent <= parent_indent:
            raise ZaatarError(f"سطر {header_no}: لازم جمل تحتها بمسافات أكبر")
        return self.parse_block(self.lines[self.i].indent)
    def parse_stmt(self, indent):
        line = self.lines[self.i]; self.i += 1
        toks = [t for t in line.tokens if t.value != ";"]
        aliases = {"print":"اطبع","let":"خلي","var":"خلي","const":"خلي","if":"لو","else":"وإلا",
                   "elif":"elif","while":"طالما","repeat":"كرر","times":"مرات","for":"لكل",
                   "func":"دالة","function":"دالة","def":"دالة","return":"ارجع","break":"اكسر",
                   "continue":"كمل","import":"استورد","try":"جرب","catch":"امسك","class":"صنف",
                   "match":"match","switch":"match"}
        head = aliases.get(toks[0].value, toks[0].value) if toks else None
        def strip_colon(ts):
            return ts[:-1] if ts and ts[-1].value == ":" else ts
        if head == "اطبع":
            return ("print", parse_expr(toks[1:], line.no), line.no)
        if head == "خلي":
            if len(toks) < 4 or toks[2].value != "=":
                raise ZaatarError(f"سطر {line.no}: الصيغة: خلي الاسم = القيمة")
            return ("let", toks[1].value, parse_expr(toks[3:], line.no), line.no)
        if head == "اكسر":
            return ("break", line.no)
        if head == "كمل":
            return ("continue", line.no)
        if head == "استورد":
            return ("import", parse_expr(toks[1:], line.no), line.no)
        if head == "جرب":
            body = self.child_block(indent, line.no)
            catch_body = []
            if self.i < len(self.lines) and self.lines[self.i].indent == indent \
               and self.lines[self.i].tokens[0].value in ("امسك", "catch"):
                self.i += 1
                catch_body = self.child_block(indent, line.no)
            return ("try", body, catch_body, line.no)
        if head == "لكل":
            # لكل عنصر في قائمة:  /  لكل عداد من 1 ل 10:
            rest = strip_colon(toks[1:])
            names = [t.value for t in rest]
            if "في" in names or "in" in names:
                at = names.index("في") if "في" in names else names.index("in")
                var = rest[0].value
                iterable = parse_expr(rest[at+1:], line.no)
                return ("foreach", var, iterable, self.child_block(indent, line.no), line.no)
            if ("من" in names or "from" in names) and ("ل" in names or "to" in names):
                at_from = names.index("من") if "من" in names else names.index("from")
                at_to = names.index("ل") if "ل" in names else names.index("to")
                var = rest[0].value
                start = parse_expr(rest[at_from+1:at_to], line.no)
                end = parse_expr(rest[at_to+1:], line.no)
                return ("forrange", var, start, end, self.child_block(indent, line.no), line.no)
            raise ZaatarError(f"line {line.no}: use: for item in list:  or  for i from 1 to 10:")
        if head == "صنف":
            name = toks[1].value
            body = self.child_block(indent, line.no)
            methods = {}
            for st in body:
                if st[0] != "func":
                    raise ZaatarError(f"سطر {line.no}: جوه الصنف حط دوال بس")
                methods[st[1]] = st
            return ("class", name, methods, line.no)
        if head == "ارجع":
            return ("return", parse_expr(toks[1:], line.no) if len(toks) > 1 else ("lit", None), line.no)
        if head == "لو":
            cond = parse_expr(strip_colon(toks[1:]), line.no)
            body = self.child_block(indent, line.no)
            else_body = []
            if self.i < len(self.lines) and self.lines[self.i].indent == indent:
                nxt = [t for t in self.lines[self.i].tokens if t.value != ";"]
                nxt_head = nxt[0].value if nxt else None
                if nxt_head in ("وإلا", "else", "elif"):
                    self.i += 1
                    if nxt_head == "elif" or (len(nxt) > 1 and nxt[1].value in ("لو", "if")):
                        start = 1 if nxt_head == "elif" else 2
                        elif_cond = parse_expr(strip_colon(nxt[start:]), line.no)
                        elif_body = self.child_block(indent, line.no)
                        rest = []
                        if self.i < len(self.lines) and self.lines[self.i].indent == indent \
                           and self.lines[self.i].tokens[0].value in ("وإلا", "else"):
                            self.i += 1
                            rest = self.child_block(indent, line.no)
                        else_body = [("if", elif_cond, elif_body, rest, line.no)]
                    else:
                        else_body = self.child_block(indent, line.no)
            return ("if", cond, body, else_body, line.no)
        if head == "match":
            subject = parse_expr(strip_colon(toks[1:]), line.no)
            cases = []
            if self.i >= len(self.lines) or self.lines[self.i].indent <= indent:
                raise ZaatarError(f"line {line.no}: match needs case blocks")
            case_indent = self.lines[self.i].indent
            while self.i < len(self.lines) and self.lines[self.i].indent == case_indent:
                case_line = self.lines[self.i]; self.i += 1
                ctoks = [t for t in case_line.tokens if t.value != ";"]
                if ctoks[0].value in ("default", "غير_كده"):
                    value = None
                elif ctoks[0].value in ("case", "حالة"):
                    value = parse_expr(strip_colon(ctoks[1:]), case_line.no)
                else:
                    raise ZaatarError(f"line {case_line.no}: use case value: or default:")
                cases.append((value, self.child_block(case_indent, case_line.no)))
            return ("match", subject, cases, line.no)
        if head == "طالما":
            cond = parse_expr(strip_colon(toks[1:]), line.no)
            return ("while", cond, self.child_block(indent, line.no), line.no)
        if head == "كرر":
            body_toks = strip_colon(toks[1:])
            if body_toks and body_toks[-1].value in ("مرات", "times"):
                body_toks = body_toks[:-1]
            count = parse_expr(body_toks, line.no)
            return ("repeat", count, self.child_block(indent, line.no), line.no)
        if head == "دالة":
            if len(toks) < 4 or toks[2].value != "(":
                raise ZaatarError(f"سطر {line.no}: الصيغة: دالة الاسم(أ، ب):")
            name = toks[1].value
            params = [t.value for t in toks[3:] if t.kind == "name"]
            return ("func", name, params, self.child_block(indent, line.no), line.no)
        # إسناد لهدف: اسم / قائمة[0] / كائن.خاصية ، مع += وأخواتها
        for at, t in enumerate(toks):
            if t.value in ("=", "+=", "-=", "*=", "/=") and at > 0:
                target = parse_expr(toks[:at], line.no)
                value = parse_expr(toks[at+1:], line.no)
                if t.value != "=":
                    value = ("bin", t.value[0], target, value)
                return ("assign", target, value, line.no)
        return ("expr", parse_expr(toks, line.no), line.no)

# ---------- التنفيذ ----------
class Env:
    def __init__(self, parent=None):
        self.vars, self.parent = {}, parent
    def get(self, name, line_no):
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        raise ZaatarError(f"line {line_no}: variable '{name}' is not defined. Define it with: let {name} = ...")
    def set(self, name, value):
        env = self
        while env:
            if name in env.vars:
                env.vars[name] = value; return
            env = env.parent
        self.vars[name] = value

def show(value):
    if value is True: return "true"
    if value is False: return "false"
    if value is None: return "null"
    if isinstance(value, float) and value.is_integer(): return str(int(value))
    if isinstance(value, list):
        return "[" + "، ".join(show(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + "، ".join(f"{k}: {show(v)}" for k, v in value.items()) + "}"
    if isinstance(value, ZaatarObject):
        return f"<{value.cls.name}>"
    if isinstance(value, ZaatarFunction):
        return f"<func {value.name}>"
    return str(value)

class Interpreter:
    def __init__(self):
        self.globals = Env()
        self.functions = {}
        self.base_dir = os.getcwd()
        self.gui = None
        self.keys = set()
        self.app = None
        self.widgets = {}
        self.widget_seq = 0
        self.db = None
        def _append(lst, value):
            lst.append(value); return lst
        def _pop(lst, index=-1):
            return lst.pop(index)
        def _sort(lst):
            return sorted(lst)
        def _read(path):
            with open(safe_path(self.base_dir, path), encoding="utf-8") as f:
                return f.read(MAX_FILE_BYTES)
        def _write(path, text):
            with open(safe_path(self.base_dir, path), "w", encoding="utf-8") as f:
                f.write(show(text))
            return True
        def _append_file(path, text):
            with open(safe_path(self.base_dir, path), "a", encoding="utf-8") as f:
                f.write(show(text))
            return True
        self.builtins = {
            "طول": lambda x: len(x),
            "نص": lambda x: show(x),
            "رقم": lambda x: float(x) if "." in str(x) else int(x),
            "اسأل": lambda prompt="": input(str(prompt)),
            "ضيف": _append,
            "شيل": _pop,
            "رتب": _sort,
            "رتّب": _sort,
            "فيه": lambda lst, v: v in lst,
            "عشوائي": lambda a, b: random.randint(int(a), int(b)),
            "اختر": lambda lst: random.choice(lst),
            "جذر": lambda x: math.sqrt(x),
            "أس": lambda a, b: a ** b,
            "مطلق": lambda x: abs(x),
            "تقريب": lambda x: round(x),
            "أكبر": lambda *a: max(a),
            "أصغر": lambda *a: min(a),
            "نوع": lambda x: {int:"رقم",float:"رقم",str:"نص",bool:"صح/غلط",list:"قائمة",dict:"خريطة",type(None):"فاضي"}.get(type(x), "كائن"),
            "وقت": lambda: time.time(),
            "انتظر": lambda sec: time.sleep(max(0.0, min(float(sec), 3600.0))),
            "اقرأ_ملف": _read,
            "اكتب_ملف": _write,
            "ضيف_لملف": _append_file,
            "ملف_موجود": lambda path: os.path.exists(safe_path(self.base_dir, path)),
            # رسوم وألعاب
            "نافذة": self._gui_window,
            "لون_الخلفية": self._gui_bg,
            "ارسم_مستطيل": self._gui_rect,
            "ارسم_دائرة": self._gui_circle,
            "ارسم_نص": self._gui_text,
            "امسح_الشاشة": self._gui_clear,
            "مضغوط": self._gui_key,
            "حلقة_لعبة": self._gui_loop,
            # مواقع ويب
            "شغّل_موقع": self._web_serve,
            "شغل_موقع": self._web_serve,
            "صفحة": self._html_page,
            "عنوان": lambda text, level=1: f"<h{max(1, min(6, int(level)))}>{html.escape(show(text))}</h{max(1, min(6, int(level)))}>",
            "فقرة": lambda text: f"<p>{html.escape(show(text))}</p>",
            "بطاقة": lambda title, text: f'<div class="card"><h2>{html.escape(show(title))}</h2><p>{html.escape(show(text))}</p></div>',
            "زر_رابط": lambda text, url: f'<a class="btn" href="{html.escape(safe_link(url), quote=True)}">{html.escape(show(text))}</a>',
            "رابط": lambda text, url: f'<a href="{html.escape(safe_link(url), quote=True)}">{html.escape(show(text))}</a>',
            "صورة": lambda url, alt="": f'<img src="{html.escape(safe_link(url), quote=True)}" alt="{html.escape(show(alt), quote=True)}">',
            "خانة_بحث": lambda name="q", label="ابحث": f'<form method="get"><input name="{html.escape(str(name), quote=True)}" placeholder="{html.escape(show(label), quote=True)}"><button>ابحث</button></form>',
            "جيسون": lambda data: json.dumps(data, ensure_ascii=False),
            "من_جيسون": lambda text: json.loads(str(text)),
            "اجلب": self._http_get,
            "الآن": lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "تاريخ": lambda: datetime.now().strftime("%Y-%m-%d"),
            "ساعة": lambda: datetime.now().strftime("%H:%M:%S"),
            # قواعد بيانات
            "افتح_قاعدة": self._db_open,
            "نفذ_قاعدة": self._db_exec,
            "نفّذ_قاعدة": self._db_exec,
            "استعلم": self._db_query,
            # برامج سطح مكتب
            "تطبيق": self._app_window,
            "عنوان_واجهة": self._app_label,
            "زر_واجهة": self._app_button,
            "خانة": self._app_entry,
            "قيمة": self._app_value,
            "حط_قيمة": self._app_set_value,
            "غيّر_نص": self._app_set_text,
            "غير_نص": self._app_set_text,
            "شغّل_التطبيق": self._app_run,
            "شغل_التطبيق": self._app_run,
        }
        english = {
            "len":"طول","str":"نص","num":"رقم","input":"اسأل","push":"ضيف","append":"ضيف","pop":"شيل",
            "sort":"رتب","contains":"فيه","random":"عشوائي","randint":"عشوائي","choice":"اختر",
            "sqrt":"جذر","pow":"أس","abs":"مطلق","round":"تقريب","max":"أكبر","min":"أصغر",
            "type":"نوع","time":"وقت","sleep":"انتظر","read_file":"اقرأ_ملف","write_file":"اكتب_ملف",
            "append_file":"ضيف_لملف","file_exists":"ملف_موجود","window":"نافذة","set_background":"لون_الخلفية",
            "rect":"ارسم_مستطيل","circle":"ارسم_دائرة","draw_text":"ارسم_نص","clear":"امسح_الشاشة",
            "key":"مضغوط","game_loop":"حلقة_لعبة","serve":"شغّل_موقع","page":"صفحة","heading":"عنوان",
            "paragraph":"فقرة","card":"بطاقة","link_button":"زر_رابط","link":"رابط","image":"صورة",
            "search_box":"خانة_بحث","to_json":"جيسون","parse_json":"من_جيسون","fetch":"اجلب",
            "now":"الآن","today":"تاريخ","clock":"ساعة","db_open":"افتح_قاعدة","db_exec":"نفذ_قاعدة",
            "query":"استعلم","app":"تطبيق","label":"عنوان_واجهة","button":"زر_واجهة","entry":"خانة",
            "value":"قيمة","set_value":"حط_قيمة","set_text":"غيّر_نص","run_app":"شغّل_التطبيق",
        }
        for en, ar in english.items():
            self.builtins[en] = self.builtins[ar]
        self.builtins["int"] = lambda x: int(float(x)) if isinstance(x, str) and "." in x else int(x)
        self.builtins["float"] = lambda x: float(x)
        self.builtins["range_list"] = lambda a, b: list(range(int(a), int(b) + 1))

    # ---------- رسوم وألعاب (tkinter) ----------
    def _ensure_gui(self):
        if self.gui is None:
            raise ZaatarError("افتح نافذة الأول بـ: نافذة(\"لعبة زعتر\", 800, 600)")
        return self.gui
    def _gui_window(self, title="لعبة زعتر", width=800, height=600):
        import tkinter as tk
        root = tk.Tk(); root.title(str(title)); root.resizable(False, False)
        canvas = tk.Canvas(root, width=int(width), height=int(height), bg="#10231a", highlightthickness=0)
        canvas.pack()
        self.gui = (root, canvas)
        def press(e): self.keys.add(e.keysym)
        def release(e): self.keys.discard(e.keysym)
        root.bind("<KeyPress>", press); root.bind("<KeyRelease>", release)
        return True
    def _gui_bg(self, color):
        root, canvas = self._ensure_gui(); canvas.configure(bg=str(color)); return True
    def _gui_rect(self, x, y, w, h, color="#7ac74f"):
        root, canvas = self._ensure_gui()
        canvas.create_rectangle(x, y, x + w, y + h, fill=str(color), outline="")
        return True
    def _gui_circle(self, x, y, r, color="#ffd166"):
        root, canvas = self._ensure_gui()
        canvas.create_oval(x - r, y - r, x + r, y + r, fill=str(color), outline="")
        return True
    def _gui_text(self, x, y, text, color="white", size=20):
        root, canvas = self._ensure_gui()
        canvas.create_text(x, y, text=show(text), fill=str(color), font=("Arial", int(size), "bold"))
        return True
    def _gui_clear(self):
        root, canvas = self._ensure_gui(); canvas.delete("all"); return True
    def _gui_key(self, name):
        names = {"يسار":"Left","يمين":"Right","فوق":"Up","تحت":"Down","مسافة":"space","خروج":"Escape","left":"Left","right":"Right","up":"Up","down":"Down","space":"space","escape":"Escape"}
        return names.get(str(name), str(name)) in self.keys
    def _gui_loop(self, fn):
        root, canvas = self._ensure_gui()
        def frame():
            try:
                self.call_value(fn, [], 0)
            except ZaatarError as e:
                print(f"غلطة في لغة زعتر: {e}"); root.destroy(); return
            root.after(16, frame)
        root.after(16, frame)
        root.mainloop()
        return True

    # ---------- مواقع ويب ----------
    def _html_page(self, title, body, color="#1d5c38"):
        color = safe_color(color)
        return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(show(title))}</title>
<style>body{{font-family:Arial,sans-serif;margin:0;background:#f4fbf5;color:#17351f}}
header{{background:{color};color:white;padding:28px;text-align:center}}main{{max-width:900px;margin:auto;padding:24px}}
.card{{background:white;border-radius:16px;padding:20px;margin:16px 0;box-shadow:0 4px 18px #0001}}
.btn,button{{display:inline-block;background:{color};color:white;border:0;border-radius:999px;padding:10px 18px;text-decoration:none;cursor:pointer;margin:4px}}
input{{padding:11px;border:1px solid #bbb;border-radius:10px;margin:4px;min-width:220px}}img{{max-width:100%;border-radius:14px}}
footer{{text-align:center;color:#5b7563;padding:24px}}</style></head>
<body><header><h1>{html.escape(show(title))}</h1></header><main>{body}</main>
<footer>صُنع بلغة زعتر 🌿 بواسطة Crowworx</footer></body></html>"""
    def _web_serve(self, port, handler, host="127.0.0.1"):
        interp = self
        class Handler(BaseHTTPRequestHandler):
            server_version = "ZaatarLang"
            sys_version = ""
            def log_message(self, *args):
                pass
            def _handle(self, method):
                parsed = urllib.parse.urlparse(self.path)
                query = dict(urllib.parse.parse_qsl(parsed.query))
                length = int(self.headers.get("Content-Length") or 0)
                if length > MAX_BODY_BYTES:
                    self.send_response(413); self.end_headers(); return
                raw = self.rfile.read(length).decode("utf-8", "replace") if length else ""
                form = dict(urllib.parse.parse_qsl(raw)) if raw else {}
                data = {**query, **form}
                request = {"المسار": urllib.parse.unquote(parsed.path), "الطريقة": method,
                           "البيانات": data, "النص": raw, "الرابط": self.path,
                           "path": urllib.parse.unquote(parsed.path), "method": method,
                           "data": data, "body": raw, "url": self.path}
                try:
                    result = interp.call_value(handler, [request], 0)
                    status, content_type = 200, "text/html; charset=utf-8"
                    if isinstance(result, dict) and ("محتوى" in result or "content" in result):
                        status = int(result.get("حالة", result.get("status", 200)))
                        content_type = str(result.get("نوع", result.get("type", content_type)))
                        result = result.get("محتوى", result.get("content"))
                    if isinstance(result, (dict, list)):
                        body = json.dumps(result, ensure_ascii=False)
                        content_type = "application/json; charset=utf-8"
                    else:
                        body = show(result)
                except Exception as e:
                    status, content_type = 500, "text/html; charset=utf-8"
                    print(f"ZaatarLang web error: {e}")
                    body = interp._html_page("غلطة في الموقع", "<div class='card'><p>Something went wrong.</p></div>")
                data = body.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", "default-src 'self'; img-src https: data:; style-src 'unsafe-inline'")
                self.end_headers()
                self.wfile.write(data)
            def do_GET(self): self._handle("GET")
            def do_POST(self): self._handle("POST")
        if str(host) not in ("127.0.0.1", "localhost", "::1"):
            print("WARNING: site is exposed beyond this computer. Put it behind HTTPS and a real server for production.")
        server = ThreadingHTTPServer((str(host), int(port)), Handler)
        print(f"🌿 موقع زعتر شغال على http://{host}:{int(port)}")
        print("اقفله بـ Ctrl+C")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("اتقفل الموقع")
        return True
    def _http_get(self, url):
        def validate(target):
            parsed = urllib.parse.urlparse(str(target))
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                raise ZaatarError("fetch only allows http:// and https:// URLs")
            for info in socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)):
                ip = ipaddress.ip_address(info[4][0])
                if not ip.is_global:
                    raise ZaatarError("fetch blocked: address points to a private or local network")
            return str(target)
        class GuardedRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                validate(newurl)
                return super().redirect_request(req, fp, code, msg, headers, newurl)
        opener = urllib.request.build_opener(GuardedRedirect())
        req = urllib.request.Request(validate(url), headers={"User-Agent": "ZaatarLang/" + VERSION})
        with opener.open(req, timeout=20) as response:
            return response.read(MAX_FETCH_BYTES).decode("utf-8", "replace")
    # ---------- قواعد بيانات ----------
    def _db_open(self, path="zaatar.db"):
        self.db = sqlite3.connect(safe_path(self.base_dir, path))
        self.db.row_factory = sqlite3.Row
        return True
    def _ensure_db(self):
        if self.db is None:
            self._db_open()
        return self.db
    def _db_exec(self, sql, params=None):
        db = self._ensure_db()
        cur = db.execute(str(sql), list(params or []))
        db.commit()
        return cur.rowcount
    def _db_query(self, sql, params=None):
        db = self._ensure_db()
        return [dict(row) for row in db.execute(str(sql), list(params or [])).fetchall()]
    # ---------- برامج سطح مكتب ----------
    def _next_widget(self, widget):
        self.widget_seq += 1
        wid = f"عنصر{self.widget_seq}"
        self.widgets[wid] = widget
        return wid
    def _ensure_app(self):
        if self.app is None:
            raise ZaatarError("افتح تطبيق الأول بـ: تطبيق(\"برنامجي\")")
        return self.app
    def _app_window(self, title="برنامج زعتر", width=520, height=420):
        import tkinter as tk
        root = tk.Tk(); root.title(str(title)); root.geometry(f"{int(width)}x{int(height)}")
        root.configure(bg="#f4fbf5")
        self.app = root
        return True
    def _app_label(self, text, size=16):
        import tkinter as tk
        root = self._ensure_app()
        label = tk.Label(root, text=show(text), font=("Arial", int(size), "bold"), bg="#f4fbf5", fg="#17351f", wraplength=470)
        label.pack(pady=10)
        return self._next_widget(label)
    def _app_button(self, text, fn):
        import tkinter as tk
        root = self._ensure_app()
        def clicked():
            try:
                self.call_value(fn, [], 0)
            except ZaatarError as e:
                print(f"غلطة في لغة زعتر: {e}")
        button = tk.Button(root, text=show(text), command=clicked, font=("Arial", 14, "bold"),
                           bg="#1d5c38", fg="white", padx=18, pady=8, relief="flat")
        button.pack(pady=8)
        return self._next_widget(button)
    def _app_entry(self, placeholder=""):
        import tkinter as tk
        root = self._ensure_app()
        entry = tk.Entry(root, font=("Arial", 14), width=32, justify="right")
        if placeholder:
            entry.insert(0, str(placeholder))
        entry.pack(pady=8)
        return self._next_widget(entry)
    def _app_value(self, wid):
        return self.widgets[wid].get()
    def _app_set_value(self, wid, text):
        entry = self.widgets[wid]
        entry.delete(0, "end"); entry.insert(0, show(text)); return True
    def _app_set_text(self, wid, text):
        self.widgets[wid].configure(text=show(text)); return True
    def _app_run(self):
        self._ensure_app().mainloop(); return True
    def run(self, stmts, env=None):
        env = env or self.globals
        for stmt in stmts:
            self.exec_stmt(stmt, env)
    def exec_stmt(self, stmt, env):
        kind = stmt[0]
        if kind == "print":
            print(show(self.eval(stmt[1], env, stmt[2])))
        elif kind == "let":
            env.set(stmt[1], self.eval(stmt[2], env, stmt[3]))
        elif kind == "expr":
            self.eval(stmt[1], env, stmt[2])
        elif kind == "return":
            raise ReturnSignal(self.eval(stmt[1], env, stmt[2]))
        elif kind == "if":
            branch = stmt[2] if self.eval(stmt[1], env, stmt[4]) else stmt[3]
            self.run(branch, env)
        elif kind == "break":
            raise BreakSignal()
        elif kind == "continue":
            raise ContinueSignal()
        elif kind == "assign":
            self.assign(stmt[1], self.eval(stmt[2], env, stmt[3]), env, stmt[3])
        elif kind == "foreach":
            for item in self.eval(stmt[2], env, stmt[4]):
                env.set(stmt[1], item)
                try:
                    self.run(stmt[3], env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "forrange":
            start = int(self.eval(stmt[2], env, stmt[5]))
            end = int(self.eval(stmt[3], env, stmt[5]))
            if abs(end - start) > MAX_REPEAT:
                raise ZaatarError(f"line {stmt[5]}: range is too large (max {MAX_REPEAT})")
            step = 1 if end >= start else -1
            for i in range(start, end + step, step):
                env.set(stmt[1], i)
                try:
                    self.run(stmt[4], env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "try":
            try:
                self.run(stmt[1], env)
            except ZaatarError as e:
                env.set("الخطأ", str(e)); env.set("error", str(e))
                self.run(stmt[2], env)
        elif kind == "import":
            path = str(self.eval(stmt[1], env, stmt[2]))
            full = safe_path(self.base_dir, path)
            if not os.path.exists(full):
                raise ZaatarError(f"سطر {stmt[2]}: مش لاقي ملف الاستيراد {path}")
            old_dir = self.base_dir
            self.base_dir = os.path.dirname(os.path.abspath(full))
            try:
                with open(full, encoding="utf-8") as f:
                    lines = read_lines(f.read())
                self.run(Parser(lines).parse_block(lines[0].indent if lines else 0), self.globals)
            finally:
                self.base_dir = old_dir
        elif kind == "class":
            methods = {}
            for mname, mstmt in stmt[2].items():
                methods[mname] = ZaatarFunction(mname, mstmt[2], mstmt[3], env)
            env.set(stmt[1], ZaatarClass(stmt[1], methods))
        elif kind == "match":
            subject = self.eval(stmt[1], env, stmt[3])
            default_body = None
            for value_node, body in stmt[2]:
                if value_node is None:
                    default_body = body
                elif subject == self.eval(value_node, env, stmt[3]):
                    self.run(body, env)
                    break
            else:
                if default_body is not None:
                    self.run(default_body, env)
        elif kind == "while":
            guard = 0
            while self.eval(stmt[1], env, stmt[3]):
                try:
                    self.run(stmt[2], env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                guard += 1
                if guard > 100000:
                    raise ZaatarError(f"سطر {stmt[3]}: الحلقة طولت قوي، وقفناها عشان ما تعلّقش")
        elif kind == "repeat":
            count = int(self.eval(stmt[1], env, stmt[3]))
            if count > MAX_REPEAT:
                raise ZaatarError(f"line {stmt[3]}: repeat count is too large (max {MAX_REPEAT})")
            for _ in range(max(0, count)):
                try:
                    self.run(stmt[2], env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "func":
            fn = ZaatarFunction(stmt[1], stmt[2], stmt[3], env)
            self.functions[stmt[1]] = fn
            env.set(stmt[1], fn)

    def assign(self, target, value, env, line_no):
        if target[0] == "var":
            env.set(target[1], value); return
        if target[0] == "index":
            obj = self.eval(target[1], env, line_no)
            idx = self.eval(target[2], env, line_no)
            try:
                obj[idx] = value
            except Exception:
                raise ZaatarError(f"سطر {line_no}: ما قدرتش أحط قيمة في المكان ده")
            return
        if target[0] == "attr":
            obj = self.eval(target[1], env, line_no)
            if isinstance(obj, ZaatarObject):
                obj.fields[target[2]] = value; return
            if isinstance(obj, dict):
                obj[target[2]] = value; return
            raise ZaatarError(f"سطر {line_no}: ده مش كائن عشان يكون له خاصية")
        raise ZaatarError(f"سطر {line_no}: الإسناد ده مش مفهوم")
    def call_value(self, fn, args, line_no, this=None):
        if isinstance(fn, ZaatarClass):
            obj = ZaatarObject(fn)
            init = fn.methods.get("جهز") or fn.methods.get("ابني") or fn.methods.get("init") or fn.methods.get("constructor")
            if init:
                self.call_value(init, args, line_no, this=obj)
            return obj
        if isinstance(fn, ZaatarFunction):
            if len(args) != len(fn.params):
                raise ZaatarError(f"سطر {line_no}: الدالة '{fn.name}' عايزة {len(fn.params)} قيمة، وصلها {len(args)}")
            local = Env(fn.env)
            for param, arg in zip(fn.params, args):
                local.vars[param] = arg
            if this is not None:
                local.vars["أنا"] = this; local.vars["self"] = this
            if fn.expr_body is not None:
                return self.eval(fn.expr_body, local, line_no)
            try:
                self.run(fn.body, local)
            except ReturnSignal as r:
                return r.value
            return None
        if callable(fn):
            return fn(*args)
        raise ZaatarError(f"سطر {line_no}: ده مش دالة عشان تتنادى")
    def eval(self, node, env, line_no):
        kind = node[0]
        if kind == "lit":
            value = node[1]
            if isinstance(value, str) and "{" in value:
                def repl(m):
                    try:
                        return show(env.get(m.group(1).strip(), line_no))
                    except ZaatarError:
                        return m.group(0)
                value = re.sub(r"\{([^{}]+)\}", repl, value)
            return value
        if kind == "var":
            try:
                return env.get(node[1], line_no)
            except ZaatarError:
                if node[1] in self.builtins:
                    return self.builtins[node[1]]
                raise
        if kind == "lambda":
            return ZaatarFunction("lambda", node[1], [], env, expr_body=node[2])
        if kind == "list":
            return [self.eval(item, env, line_no) for item in node[1]]
        if kind == "dict":
            return {k: self.eval(v, env, line_no) for k, v in node[1]}
        if kind == "index":
            obj = self.eval(node[1], env, line_no)
            idx = self.eval(node[2], env, line_no)
            try:
                return obj[idx]
            except Exception:
                raise ZaatarError(f"سطر {line_no}: المكان {show(idx)} مش موجود")
        if kind == "attr":
            obj = self.eval(node[1], env, line_no)
            if isinstance(obj, ZaatarObject):
                if node[2] in obj.fields:
                    return obj.fields[node[2]]
                if node[2] in obj.cls.methods:
                    method = obj.cls.methods[node[2]]
                    return lambda *a: self.call_value(method, list(a), line_no, this=obj)
                raise ZaatarError(f"سطر {line_no}: الكائن ما عندوش '{node[2]}'")
            if isinstance(obj, dict) and node[2] in obj:
                return obj[node[2]]
            raise ZaatarError(f"سطر {line_no}: ما لقيتش '{node[2]}'")
        if kind == "callx":
            fn = self.eval(node[1], env, line_no)
            args = [self.eval(a, env, line_no) for a in node[2]]
            try:
                return self.call_value(fn, args, line_no)
            except ZaatarError:
                raise
            except Exception as e:
                raise ZaatarError(f"سطر {line_no}: {e}")
        if kind == "neg": return -self.eval(node[1], env, line_no)
        if kind == "not": return not self.eval(node[1], env, line_no)
        if kind == "and":
            return bool(self.eval(node[1], env, line_no)) and bool(self.eval(node[2], env, line_no))
        if kind == "or":
            return bool(self.eval(node[1], env, line_no)) or bool(self.eval(node[2], env, line_no))
        if kind == "bin":
            op = node[1]
            left = self.eval(node[2], env, line_no)
            right = self.eval(node[3], env, line_no)
            try:
                if op == "+":
                    if isinstance(left, str) or isinstance(right, str):
                        return show(left) + show(right)
                    return left + right
                if op == "-": return left - right
                if op == "*":
                    if isinstance(left, (str, list)) and isinstance(right, int) and len(left) * max(right, 0) > 1_000_000:
                        raise ZaatarError(f"line {line_no}: result is too large")
                    if isinstance(right, (str, list)) and isinstance(left, int) and len(right) * max(left, 0) > 1_000_000:
                        raise ZaatarError(f"line {line_no}: result is too large")
                    return left * right
                if op == "/":
                    if right == 0: raise ZaatarError(f"سطر {line_no}: القسمة على صفر ممنوعة")
                    return left / right
                if op == "%": return left % right
                if op == "**":
                    if abs(right) > 1000 or (abs(left) > 1 and abs(right) * math.log10(abs(left)) > 10000):
                        raise ZaatarError(f"line {line_no}: power result is too large")
                    return left ** right
                if op == "==": return left == right
                if op == "!=": return left != right
                if op == ">": return left > right
                if op == "<": return left < right
                if op == ">=": return left >= right
                if op == "<=": return left <= right
            except TypeError:
                raise ZaatarError(f"سطر {line_no}: العملية '{op}' مش نافعة بين {show(left)} و {show(right)}")
        raise ZaatarError(f"سطر {line_no}: حاجة مش مفهومة")

def run_source(source, base_dir=None):
    lines = read_lines(source)
    stmts = Parser(lines).parse_block(lines[0].indent if lines else 0)
    interp = Interpreter()
    if base_dir:
        interp.base_dir = base_dir
    interp.run(stmts)

def parse_source(source):
    lines = read_lines(source)
    return Parser(lines).parse_block(lines[0].indent if lines else 0)

def repl():
    print("ZaatarLang " + VERSION + " REPL 🌿  type exit to quit")
    interp = Interpreter()
    buffer = []
    while True:
        try:
            prompt = "... " if buffer else "zaatar> "
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not buffer and line.strip() in ("exit", "quit"):
            return
        if line.strip().endswith(":") or (buffer and (line.startswith(" ") or line.strip() == "")):
            buffer.append(line)
            if line.strip() != "":
                continue
            source = "\n".join(buffer); buffer = []
        else:
            source = line
        if not source.strip():
            continue
        try:
            interp.run(parse_source(source))
        except ZaatarError as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Error: {e}")

# ---------- AI-agent tooling (like Blood: docs in the tool, JSON errors, effects) ----------
GUIDE = {
 "ai": """ZaatarLang for AI agents:
1. Run: zaatar guide syntax   (offline docs, no web needed)
2. Write main.zt, then: zaatar check main.zt --json
3. Fix errors using the JSON fields: line, message, hint.
4. Run: zaatar effects main.zt --json   to see file/network/db/gui use before running.
5. Run: zaatar run main.zt
New project: zaatar new my-app  (creates main.zt + AGENTS.md)""",
 "syntax": """print "Hello"
let name = "Crowworx"
print "Hi {name}"
let games = ["Zaatar Race"]
push(games, "Snow Sniper")
for game in games:
    print "- " + game
func double(x):
    return x * 2
let triple = fn(x) => x * 3
if double(2) == 4:
    print "ok"
elif false:
    print "no"
else:
    print "?"
while false:
    print "loop"
repeat 3 times:
    print "again"
match 2:
    case 2:
        print "two"
    default:
        print "other"
class Car:
    func init(name):
        self.name = name
let car = Car("Zaatar")
print car.name
try:
    print 1 / 0
catch error:
    print "caught"
Arabic syntax also works: اطبع / خلي / لو / دالة / ارجع""",
 "web": """func home(request):
    if request.path == "/api":
        return {"ok": true, "lang": "ZaatarLang"}
    return page("My Site", card("Hello", "Built with ZaatarLang") + link_button("API", "/api"))
serve(8080, home)
Request fields: path, method, data, body, url. Returning a map/list sends JSON.
Helpers: page, heading, paragraph, card, link_button, link, image, search_box.
fetch(url) reads a public http/https page. Local/private addresses are blocked.""",
 "app": """app("My App")
label("Hello")
let name = entry("Your name")
func greet():
    set_text(result, "Hi " + value(name))
let result = label("")
button("Greet", greet)
run_app()""",
 "game": """window("Zaatar Game", 800, 600)
let x = 100
func frame():
    clear()
    if key("right"):
        x += 5
    rect(x, 300, 60, 30, "#7ac74f")
    draw_text(400, 60, "Zaatar", "white", 28)
game_loop(frame)""",
 "data": """write_file("notes.txt", "hello")
print read_file("notes.txt")
db_open("app.db")
db_exec("CREATE TABLE IF NOT EXISTS games (name TEXT)")
db_exec("INSERT INTO games VALUES (?)", ["Zaatar Race"])
print query("SELECT * FROM games")
print to_json({"ok": true})
print parse_json("{\"a\": 1}")
Files and databases must stay inside the project folder.""",
 "security": """ZaatarLang security defaults:
- File read/write/import/database paths cannot escape the project folder (../ is blocked).
- fetch() allows only public http/https; private/local addresses and redirects to them are blocked.
- Web server binds 127.0.0.1 by default, caps request bodies at 1 MB, sends security headers, and hides error details.
- HTML helpers escape text and block javascript: links and CSS color injection.
- Loop/repeat/power/string-size guards stop runaway programs.
- SQL: always pass values as parameters: db_exec("... WHERE name = ?", [name])
A .zt program is still code: only run programs you trust, like any language.""",
}
EFFECTS = {
 "file": ["read_file","write_file","append_file","file_exists","اقرأ_ملف","اكتب_ملف","ضيف_لملف","ملف_موجود","import","استورد"],
 "network": ["fetch","اجلب","serve","شغّل_موقع","شغل_موقع"],
 "database": ["db_open","db_exec","query","افتح_قاعدة","نفذ_قاعدة","استعلم"],
 "gui": ["window","game_loop","app","run_app","نافذة","حلقة_لعبة","تطبيق","شغّل_التطبيق"],
 "input": ["input","اسأل"],
 "time": ["sleep","انتظر"],
}
def scan_effects(source):
    found = {}
    for effect, names in EFFECTS.items():
        hits = sorted({n for n in names if re.search(r"(?<![\w])" + re.escape(n) + r"\s*\(", source) or (n in ("import","استورد") and re.search(r"^\s*" + n + r"\s", source, re.M))})
        if hits:
            found[effect] = hits
    return found

def error_hint(message):
    if "not defined" in message: return "Define the variable first with: let name = value"
    if "escapes the project folder" in message: return "Keep files inside the project folder; ../ paths are blocked."
    if "private or local" in message: return "fetch() only reaches public internet addresses."
    if "مسافات" in message or "indent" in message.lower(): return "Indent block lines with 4 spaces under if/for/func headers."
    if "expected" in message or "متوقع" in message: return "Check brackets and the colon at the end of block headers."
    return "Run: zaatar guide syntax"

def new_project(name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}", name or ""):
        print("Error: project name must use letters, numbers, - or _"); return 2
    if os.path.exists(name) and os.listdir(name):
        print(f"Error: folder {name} already exists and is not empty"); return 2
    os.makedirs(name, exist_ok=True)
    with open(os.path.join(name, "main.zt"), "w", encoding="utf-8") as f:
        f.write('print "Hello from ZaatarLang"\nlet games = ["Zaatar Race"]\nfor game in games:\n    print "- " + game\n')
    with open(os.path.join(name, "AGENTS.md"), "w", encoding="utf-8") as f:
        f.write("# ZaatarLang project\n\nAI agents: run `zaatar guide ai`, write .zt code, verify with `zaatar check main.zt --json`, inspect `zaatar effects main.zt --json`, then `zaatar run main.zt`.\n")
    print(f"Created {name}/main.zt and {name}/AGENTS.md")
    print(f"Run it: zaatar run {name}/main.zt")
    return 0


def main():
    args = sys.argv[1:]
    json_mode = "--json" in args
    args = [a for a in args if a != "--json"]
    if not args or args[0] in ("repl", "--repl"):
        repl(); return
    if args[0] in ("--version", "-v", "version"):
        print(json.dumps({"name": "ZaatarLang", "version": VERSION}) if json_mode else "ZaatarLang " + VERSION); return
    if args[0] in ("--help", "-h", "help"):
        print("ZaatarLang " + VERSION + " 🌿")
        print("Usage:")
        print("  zaatar run <file.zt> [--json]     run a program")
        print("  zaatar check <file.zt> [--json]   check syntax (JSON errors for AI agents)")
        print("  zaatar effects <file.zt> [--json] list file/network/db/gui effects")
        print("  zaatar guide [ai|syntax|web|app|game|data|security]")
        print("  zaatar new <name>                 create a project with AGENTS.md")
        print("  zaatar doctor                     check this install")
        print("  zaatar repl                       interactive shell")
        print("  zaatar <file.zt>                  run a program")
        return
    if args[0] == "guide":
        topic = args[1] if len(args) > 1 else "ai"
        if topic == "all":
            print("\n\n".join(GUIDE.values())); return
        if topic not in GUIDE:
            print("Topics: " + ", ".join(GUIDE) + ", all"); sys.exit(2)
        print(GUIDE[topic]); return
    if args[0] == "new":
        sys.exit(new_project(args[1] if len(args) > 1 else ""))
    if args[0] == "doctor":
        info = {"name": "ZaatarLang", "version": VERSION, "python": sys.version.split()[0],
                "platform": sys.platform, "ok": True}
        print(json.dumps(info) if json_mode else f"ZaatarLang {VERSION} OK (Python {info['python']}, {sys.platform})")
        return
    command = "run"
    if args[0] in ("run", "check", "effects"):
        command = args[0]; args = args[1:]
    if not args:
        print("Usage: zaatar run <file.zt>"); sys.exit(2)
    path = args[0]
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
        if command == "effects":
            effects = scan_effects(source)
            if json_mode:
                print(json.dumps({"ok": True, "file": path, "effects": effects}, ensure_ascii=False))
            else:
                print("Effects in " + path + ": " + (", ".join(effects) if effects else "none (pure computation)"))
            return
        if command == "check":
            parse_source(source)
            print(json.dumps({"ok": True, "file": path, "effects": scan_effects(source)}, ensure_ascii=False)
                  if json_mode else f"OK: {path} syntax is valid")
            return
        run_source(source, os.path.dirname(os.path.abspath(path)))
    except FileNotFoundError:
        if json_mode:
            print(json.dumps({"ok": False, "error": {"message": f"file not found: {path}", "hint": "Check the file path."}}))
        else:
            print(f"Error: file not found: {path}")
        sys.exit(1)
    except ZaatarError as e:
        message = str(e)
        line_match = re.search(r"(?:line|سطر) (\d+)", message)
        if json_mode:
            print(json.dumps({"ok": False, "error": {"line": int(line_match.group(1)) if line_match else None,
                               "message": message, "hint": error_hint(message)}}, ensure_ascii=False))
        else:
            print(f"ZaatarLang error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
