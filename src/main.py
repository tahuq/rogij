"""rogij: interp watch.

Reads an INI file and checks value interpolation. ``%(name)s`` and
``${name}`` / ``${section:name}`` references must resolve (in the same
section, DEFAULT, or the named section) and must not form a cycle: WARN
otherwise. A lone ``%`` (not ``%%`` or ``%(``) breaks configparser and is
FIXABLE by writing ``%%``. Everything else is OK.

>>> text = "[DEFAULT]\\nroot = /srv\\n[app]\\ndir = %(root)s/app\\nlog = ${dir}/log\\nbad = %(nope)s\\npct = 50%\\nplain = x\\n"
>>> [(s.key, s.status) for s in parse_settings(text)]
[('root', 'OK'), ('dir', 'OK'), ('log', 'OK'), ('bad', 'WARN'), ('pct', 'FIXABLE'), ('plain', 'OK')]
>>> [s.status for s in parse_settings("[a]\\nx = %(y)s\\ny = %(x)s\\n")]
['WARN', 'WARN']
>>> [s.status for s in parse_settings("[a]\\nx = ${b:y}\\n[b]\\ny = 1\\n")]
['OK', 'OK']
>>> [s.status for s in parse_settings("; c\\n[a]\\n# c\\nx = 1\\n")]
['OK']
>>> import tempfile, os
>>> p = os.path.join(tempfile.mkdtemp(), "c.ini")
>>> _ = open(p, "w").write(text)
>>> run([p])
[OK] rogij setting=1 [DEFAULT] root = /srv
[OK] rogij setting=2 [app] dir = %(root)s/app
[OK] rogij setting=3 [app] log = ${dir}/log
[WARN] rogij setting=4 [app] bad = %(nope)s
[FIXABLE] rogij setting=5 [app] pct = 50%
[OK] rogij setting=6 [app] plain = x
1
>>> run(["--stop", p])
[OK] rogij setting=1 [DEFAULT] root = /srv
[OK] rogij setting=2 [app] dir = %(root)s/app
[OK] rogij setting=3 [app] log = ${dir}/log
[WARN] rogij setting=4 [app] bad = %(nope)s
1
>>> run(["--json", "--first", "2", p])
[{"setting": 1, "status": "OK", "text": "[DEFAULT] root = /srv"}, {"setting": 2, "status": "OK", "text": "[app] dir = %(root)s/app"}]
0
>>> run([])
2
"""
import json
import re
import sys
from collections import namedtuple

VERSION = "0.3.6"
USAGE = "usage: rogij [--stop] [--json] [--no-output] [--first N] FILE"
Setting = namedtuple("Setting", "section key value status")
REF = re.compile(r"%\((\w[\w.-]*)\)s|\$\{(?:([\w.-]+):)?([\w.-]+)\}")


def _read(text):
    """Return (ordered [(section, key, value)], {section: {key_lower: value}})."""
    items, table, section = [], {}, "DEFAULT"
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        m = re.match(r"^\[(.+)\]$", line)
        if m:
            section = m.group(1)
            table.setdefault(section, {})
        elif "=" in line or ":" in line:
            key, value = re.split(r"\s*[=:]\s*", line, maxsplit=1)
            table.setdefault(section, {})[key.lower()] = value
            items.append((section, key, value))
    return items, table


def _lookup(table, section, name, target=None):
    for sec in (target or section, "DEFAULT"):
        if name.lower() in table.get(sec, {}):
            return sec, table[sec][name.lower()]
    return None


def _broken(table, section, key, value, stack):
    """True if value has an unresolved or circular reference."""
    for m in REF.finditer(value):
        name, target = (m.group(1), None) if m.group(1) else (m.group(3), m.group(2))
        hit = _lookup(table, section, name, target)
        if hit is None or (hit[0], name.lower()) in stack:
            return True
        if _broken(table, hit[0], name, hit[1], stack | {(hit[0], name.lower())}):
            return True
    return False


def parse_settings(text):
    """Return a Setting (with status) for every key in the file."""
    items, table = _read(text)
    out = []
    for section, key, value in items:
        if _broken(table, section, key, value, {(section, key.lower())}):
            status = "WARN"
        elif re.search(r"%(?!%|\()", REF.sub("", value)):
            status = "FIXABLE"
        else:
            status = "OK"
        out.append(Setting(section, key, value, status))
    return out


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    stop = as_json = quiet = False
    first, paths = None, []
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--stop":
            stop = True
        elif a == "--json":
            as_json = True
        elif a == "--no-output":
            quiet = True
        elif a == "--first":
            try:
                first = int(args.pop(0))
                assert first > 0
            except (IndexError, ValueError, AssertionError):
                print("rogij: --first needs a positive integer", file=sys.stderr)
                return 2
        elif a.startswith("--"):
            print("rogij: unknown option " + a, file=sys.stderr)
            return 2
        else:
            paths.append(a)
    if len(paths) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if paths[0] == "-" else open(paths[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError) as exc:
        print("rogij: cannot read input: %s" % exc, file=sys.stderr)
        return 2
    findings, failed = [], 0
    for n, s in enumerate(parse_settings(text)[:first], 1):
        label = "[%s] %s = %s" % (s.section, s.key, s.value)
        findings.append({"setting": n, "status": s.status, "text": label[:70]})
        failed += s.status != "OK"
        if not quiet and not as_json:
            print("[%s] rogij setting=%d %s" % (s.status, n, label[:70]))
        if stop and s.status != "OK":
            break
    if as_json and not quiet:
        print(json.dumps(findings))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
