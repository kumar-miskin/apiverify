"""Batch 3 runtime comparison across more popular pure-Python libraries.

Ground truth = Python's own getattr chain after importing the exact installed version.
Candidates: public names to depth 2 of the top module and its directly importable submodules,
the union across versions, plus typo decoys. apiverify never imports the package.
Usage: python eval/run_eval3.py [pkg ...]
Each candidate is probed in a fresh Python process. This measures existence only.
"""
import json, os, subprocess, sys, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from apiverify import verify_symbol

PLAN = {  # batch 3: popular libraries not covered in batches 1-2
 "typer": ("typer", ["0.9.0", "0.12.5"]),
 "marshmallow": ("marshmallow", ["3.20.2", "3.23.0"]),
 "tomlkit": ("tomlkit", ["0.12.5", "0.13.2"]),
 "python-dotenv": ("dotenv", ["1.0.0", "1.0.1"]),
 "watchdog": ("watchdog", ["3.0.0", "4.0.1"]),
 "semver": ("semver", ["3.0.2", "3.0.4"]),
 "platformdirs": ("platformdirs", ["3.11.0", "4.3.6"]),
 "pluggy": ("pluggy", ["1.3.0", "1.5.0"]),
 "more-itertools": ("more_itertools", ["10.3.0", "10.5.0"]),
 "blessed": ("blessed", ["1.20.0", "1.21.0"]),
 "pypdf": ("pypdf", ["4.2.0", "5.1.0"]),
 "boltons": ("boltons", ["23.1.1", "24.1.0"]),
 "validators": ("validators", ["0.28.3", "0.34.0"]),
 "faker": ("faker", ["25.9.2", "33.1.0"]),
 "humanize": ("humanize", ["4.9.0", "4.11.0"]),
}
ENV = "/tmp/apiverify-eval-env3"
CAP = int(os.environ.get("EVAL_CAP", "400"))

def install(pkg, ver):
    d = f"{ENV}/{pkg}-{ver}"
    if not os.path.isdir(d):
        extra = ["markupsafe==2.0.1"] if (pkg, ver) == ("jinja2", "2.11.3") else []
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", d, f"{pkg}=={ver}"] + extra,
                       check=True, capture_output=True, timeout=300)
    return d

ENUM = r'''
import sys, json, importlib, pkgutil
name = sys.argv[1]
m = importlib.import_module(name)
mods = {name: m}
if hasattr(m, "__path__"):
    for mi in pkgutil.iter_modules(m.__path__, name + "."):
        if mi.name.split(".")[-1].startswith("_") or ".tests" in mi.name or ".test" in mi.name: continue
        try: mods[mi.name] = importlib.import_module(mi.name)
        except BaseException: pass
out = set()
for mn, mod in mods.items():
    rel = mn[len(name):].lstrip(".")
    pre = (rel + ".") if rel else ""
    for n in dir(mod):
        if n.startswith("_"): continue
        out.add(pre + n)
        o = getattr(mod, n, None)
        if isinstance(o, type):
            for k in dir(o):
                if not k.startswith("_"): out.add(pre + n + "." + k)
print(json.dumps(sorted(out)))
'''
PROBE = r'''
import sys, json, importlib, inspect, types
name = sys.argv[1]; candidate = json.loads(sys.stdin.read())
o = importlib.import_module(name)
for part in candidate.split("."):
    try:
        o = getattr(o, part)
        continue
    except AttributeError:
        pass
    except Exception:
        try:
            o = inspect.getattr_static(o, part)
            continue
        except AttributeError:
            print("null")  # lookup failed for a reason other than absence
            break
    try:
        o = inspect.getattr_static(o, part)
        continue
    except AttributeError:
        pass
    if isinstance(o, types.ModuleType) and hasattr(o, "__path__"):
        path = o.__name__ + "." + part
        try:
            o = importlib.import_module(path)
            continue
        except ModuleNotFoundError as e:
            if e.name != path:
                print("null")  # existing module may have a missing dependency
                break
        except Exception:
            print("null")
            break
    print("false")
    break
else:
    print("true")
'''

def run(code, d, imp, arg=None):
    a = [sys.executable, "-W", "ignore", "-c", code, imp]
    try:
        r = subprocess.run(a, env={**os.environ, "PYTHONPATH": d}, capture_output=True,
                           text=True, input=arg, timeout=15)
        if r.returncode == 0:
            return json.loads(r.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        pass
    return None


def probe(d, imp, candidates):
    def one(candidate):
        value = run(PROBE, d, imp, json.dumps(candidate))
        return value if isinstance(value, bool) else None
    with ThreadPoolExecutor(max_workers=int(os.environ.get("EVAL_WORKERS", "6"))) as pool:
        return dict(zip(candidates, pool.map(one, candidates)))


def main():
    want = sys.argv[1:]
    stats = collections.Counter(); rows = []; verdicts = []
    for pkg, (imp, vers) in PLAN.items():
        if want and pkg not in want: continue
        dirs = {}
        for v in vers:
            try: dirs[v] = install(pkg, v)
            except Exception: print("skip install", pkg, v)
        cands = set()
        for v, d in dirs.items():
            e = run(ENUM, d, imp) or []
            cands |= set(e)
        cands |= {c[:-1] + ("x" if c[-1] != "x" else "y") for c in sorted(cands)[:40]}  # typo decoys
        cands = sorted(cands)
        if len(cands) > CAP:  # deterministic even sample so huge APIs finish; reported as sampled
            step = len(cands) / CAP
            cands = [cands[int(i * step)] for i in range(CAP)]
        for v, d in dirs.items():
            truth = probe(d, imp, cands)
            for c in cands:
                res = verify_symbol(f"{imp}.{c}", v, pkg)
                t = truth[c]
                if res.status == "cannot_verify": k = "abstained"
                elif res.status == "verified" and res.kind == "instance attribute": k = "instance_attr_unscored"
                elif t is None: k = "runtime_unscored"
                elif res.status == "verified": k = "correct" if t else "false_positive"
                else: k = "correct" if not t else "false_negative"
                stats[k] += 1; stats[f"{pkg}:{k}"] += 1
                verdicts.append((pkg, v, c, res.status, t, k))
                if k in ("false_positive", "false_negative"):
                    rows.append((pkg, v, c, res.status, t, res.reason))
        print(pkg, {k.split(":")[1]: n for k, n in stats.items() if k.startswith(pkg + ":")}, flush=True)
    print(json.dumps({k: n for k, n in stats.items() if ":" not in k}))
    for r in rows[:200]: print("MISS", r)
    json.dump({"python": sys.version.split()[0], "cap": CAP, "stats": dict(stats), "misses": rows, "verdicts": verdicts}, open(os.path.join(os.path.dirname(__file__), os.environ.get("EVAL_OUTPUT", "results3.json")), "x"), indent=2, default=str)
if __name__ == "__main__":
    main()
