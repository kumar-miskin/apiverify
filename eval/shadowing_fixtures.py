# Independent regression fixtures for the submodule-shadowing fix (originally written by a separate evaluator).
# Usage: python eval/shadowing_fixtures.py /path/to/repo   (put the package under test on PYTHONPATH after REPO)
# Each case is checked against ACTUAL runtime behavior in a subprocess (runtime_probe at bottom).
# Expected static verdicts after the fix are marked; runtime_exists is ground truth.
import sys, os, json, subprocess, tempfile

REPO = sys.argv[1] if len(sys.argv) > 1 else "."
sys.path.insert(0, os.path.join(REPO, "tests"))
sys.path.insert(0, REPO) if os.environ.get("USE_REPO_PKG","1")=="1" else None
from test_resolve import make
from apiverify.resolve import verify_symbol

CASES = {
 # --- false-certainty cases: must be cannot_verify after the fix (runtime: absent) ---
 "alias_shadows_submodule": (
   {"lib/__init__.py": "from .common import Thing as common\n",
    "lib/common.py": "class Thing:\n    x = 1\nclass Other:\n    pass\n"}, "lib.common.Other"),
 "plain_assignment_shadows": (
   {"lib/__init__.py": "common = 42\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 "function_def_shadows_submodule": (
   {"lib/__init__.py": "def common():\n    pass\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 "subpackage_alias_shadow": (
   {"lib/__init__.py": "from .util import Helper as util\n",
    "lib/util/__init__.py": "class Helper: pass\ndef g(): pass\n"}, "lib.util.g"),
 "rebound_alias_then_selfimport": (
   {"lib/__init__.py": "from .common import Thing as common\nfrom . import common\n",
    "lib/common.py": "class Thing: pass\ndef f(): pass\n"}, "lib.common.f"),
 "rebound_selfimport_then_alias": (
   {"lib/__init__.py": "from . import common\nfrom .common import Thing as common\n",
    "lib/common.py": "class Thing: pass\ndef f(): pass\n"}, "lib.common.f"),
 "multiname_import_plus_alias": (
   {"lib/__init__.py": "from . import common, other\nfrom .common import Thing as common\n",
    "lib/common.py": "class Thing: pass\ndef f(): pass\n", "lib/other.py": "x=1\n"}, "lib.common.f"),
 "assignment_plus_selfimport": (
   {"lib/__init__.py": "common = 42\nfrom . import common\n",
    "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 # --- legitimate forms: must stay verified (runtime: present) ---
 "self_submodule_import": (
   {"lib/__init__.py": "from . import common\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 "selfimport_asname_same": (
   {"lib/__init__.py": "from . import common as common\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 "selfimport_aliased_other_name": (
   {"lib/__init__.py": "from . import common as c\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 "multiname_import_alone": (
   {"lib/__init__.py": "from . import common, other\n",
    "lib/common.py": "def f(): pass\n", "lib/other.py": "x=1\n"}, "lib.common.f"),
 "import_pkg_sub": (
   {"lib/__init__.py": "import lib.common\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 "star_import_no_shadow": (
   {"lib/__init__.py": "from .common import *\n", "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
 # --- documented gray zone (verified; absent after plain import, importable): kept for awareness ---
 "type_checking_binding": (
   {"lib/__init__.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from .common import Thing as common\n",
    "lib/common.py": "def f(): pass\n"}, "lib.common.f"),
}
EXPECT = {"type_checking_binding": "verified"}  # gray zone, documented limit
for k in list(CASES):
    EXPECT.setdefault(k, "verified" if k in
        {"self_submodule_import","selfimport_asname_same","selfimport_aliased_other_name",
         "multiname_import_alone","import_pkg_sub","star_import_no_shadow"} else "cannot_verify")

PROBE = '''
import importlib, sys, json
root, pkg, symbol = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, root)
try:
    pkgmod = importlib.import_module(pkg)
    obj = pkgmod; ok = True
    for part in symbol.split(".")[1:]:
        if hasattr(obj, part): obj = getattr(obj, part)
        else: ok = False; break
    print(json.dumps({"exists": ok}))
except Exception as e:
    print(json.dumps({"exists": None, "err": str(e)[:100]}))
'''
pf = os.path.join(tempfile.mkdtemp(), "probe.py"); open(pf, "w").write(PROBE)

fails = 0
for name, (files, symbol) in CASES.items():
    root = make(files)
    r = verify_symbol(symbol, "1.0", "lib", _root=root)
    tp = subprocess.run([sys.executable, pf, root, "lib", symbol], capture_output=True, text=True)
    truth = json.loads(tp.stdout.strip() or "{}")
    wrong = (r.status == "verified" and truth.get("exists") is False) or \
            (r.status == "not_found" and truth.get("exists") is True)
    gray = name == "type_checking_binding"  # documented limit: importable but absent after plain import
    ok = (r.status == EXPECT[name]) and (not wrong or gray)
    fails += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'} {name}: static={r.status} expected={EXPECT[name]} runtime_exists={truth.get('exists')}")
print(f"\n{len(CASES)-fails}/{len(CASES)} fixture cases pass")
sys.exit(1 if fails else 0)
