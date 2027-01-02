import io, contextlib, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import zaatar

def run(source):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        zaatar.run_source(source)
    return out.getvalue().strip()

cases = [
    ('print 2 + 3 * 4', '14'),
    ('let x = 5\nprint "x={x}"', 'x=5'),
    ('let a = [3,1,2]\nprint sort(a)', '[1، 2، 3]'),
    ('func f(n):\n    if n == 0:\n        return 1\n    return n * f(n - 1)\nprint f(6)', '720'),
    ('let d = fn(x) => x * 2\nprint d(21)', '42'),
    ('for i from 1 to 3:\n    print i', '1\n2\n3'),
    ('match 2:\n    case 2:\n        print "two"\n    default:\n        print "other"', 'two'),
    ('class Box:\n    func init(v):\n        self.v = v\nlet b = Box(9)\nprint b.v', '9'),
    ('try:\n    print 1 / 0\ncatch error:\n    print "caught"', 'caught'),
    ('print true and not false', 'true'),
]
for source, expected in cases:
    got = run(source)
    assert got == expected, f"{source!r}: got {got!r}, expected {expected!r}"
print(f"All {len(cases)} ZaatarLang tests passed ✅")

# --- security tests (3.1.0) ---
def expect_blocked(source, needle):
    try:
        run(source)
    except zaatar.ZaatarError as e:
        assert needle in str(e), f"{source!r}: {e}"
        return
    raise AssertionError(f"expected block for {source!r}")

expect_blocked('print read_file("../secret.txt")', "escapes the project folder")
expect_blocked('write_file("../../evil.txt", "x")', "escapes the project folder")
expect_blocked('print fetch("file:///etc/passwd")', "only allows http")
expect_blocked('print fetch("http://127.0.0.1:8080/")', "private or local")
expect_blocked('print 10 ** 100000', "too large")
expect_blocked('repeat 999999999 times:\n    print 1', "too large")
assert 'javascript:' not in run('print link("x", "javascript:alert(1)")')
assert 'red;}body' not in run('print page("t", "b", "red;}body{display:none}")')
assert zaatar.scan_effects('serve(8080, h)\nprint read_file("a.txt")') == {"file": ["read_file"], "network": ["serve"]}
assert "syntax" in zaatar.GUIDE and "security" in zaatar.GUIDE
print("All ZaatarLang security tests passed")
