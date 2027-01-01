# Changelog

## Unreleased
- Fixes false `not_found` results for instance attributes assigned by tuple or list unpacking (`self.x, self.y = ...`), `for` or `with` targets, or through a first parameter not named `self`.
- A name looked up on an instance attribute's value (for example `Client.session.get`) now returns `cannot_verify` instead of `not_found`.
- Not covered: attributes a classmethod sets on `cls`.

## 0.1.9
- Module lookup uses overload declarations only as evidence for the queried function itself. They can no longer yield `verified` for an unresolved attribute of that function. Reproduced with `tenacity.retry` in Tenacity 8.5.0 and 9.1.2.
- The resolver recognizes a direct same-scope alias of `sys.modules[__name__]` passed to `setattr` and abstains on unresolved names that may be registered at runtime. This covers the tested Beautiful Soup builder re-exports, including the optional lxml builder. Cross-scope receiver aliases and aliased imports of `sys` are not covered by this detection.

## 0.1.8
- Fixes false `verified` results when a re-export shadows a same-named submodule and the verifier would otherwise answer from the submodule. Regressions cover the three affected `validators` 0.34.0 probes, mixed import clauses, and the tested star-export cases (including an assignment expression). A type-only definition does not hide the legitimate runtime submodule in the tested control.
- The scoped resolver fix was independently reviewed at `a5ef201`; 45 unit tests pass. In our corrected batch on Python 3.10.12, across 30 pinned versions of 15 libraries, 6,506 scored samples matched the existence probe (0 false positives, 0 false negatives), 3,738 abstained, and 102 instance attributes were unscored. The probe uses a fresh interpreter per candidate and a static descriptor fallback. This does not test signatures or keywords or guarantee runtime access. Exact versions: `eval/run_eval3.py`.

## 0.1.7
Independently evaluated at c69fec5 (separate evaluator: 1,220 queries over 9 real packages against runtime ground truth, 0 wrong; 40 unit tests).
- Coverage: packages whose sdist keeps source under `lib/` now resolve (PyYAML 6.0.1 and 6.0.2 previously returned `cannot_verify` for every name). In the evaluator's run 126 verdicts changed, all PyYAML 6.0.2 `cannot_verify` to `verified`, all correct. Nothing else changed.
- Packages with both `lib/` and `lib3/` (PyYAML 5.x and 3.x ship Python 2 code in `lib/`) return `cannot_verify` with a reason, because the tool cannot tell which tree applies.
- Limits: this is a coverage change, not a reliability claim. In PyYAML 6.0.2 a name that does not exist (for example `yaml.nope`) returns `cannot_verify`, not `not_found`, because `yaml/__init__.py` uses conditional star imports. Other `lib/`-layout packages were not sampled beyond this evaluation.

## 0.1.6
Independently evaluated at 5d4e9a5 (separate evaluator, runtime ground truth: 3,034 sampled verdicts on pytz, six, click and requests with zero differences from 0.1.5 and zero wrong, 28 binding-order cases, 10 targeted cases).
- Fixed: a module that defines a name with `def` or `class` and also binds it with an unconditional import (for example `def pkg` then `import pkg`, or `from pkg import pkg` next to a submodule `pkg/pkg.py`) could answer `verified` with the wrong kind, or `verified` for a name that does not exist at runtime (`pkg.pkg.x`). Now `cannot_verify`. Every change from 0.1.5 is `verified` to `cannot_verify`.
- Coverage cost: names in the common `try: from x import N` / `except ImportError: def N` fallback pattern now abstain too, because both branches look unconditional to the reader. Measured on requests.adapters.SOCKSProxyManager (2.28.2 and 2.32.3) and click._compat._get_windows_console_stream (8.1.7), which went from `verified` to `cannot_verify`. The sampled harness caps symbols per library, so the full real-world cost is not measured.
- Still open, not fixed here: wrong kind through external-import order, star imports and assignment rebinding; one-way conditional imports; packages whose sdist keeps source under `lib/` (for example PyYAML). Binding order is not resolved in general.


## 0.1.5
Independently evaluated at 5eb109f (separate evaluator, own runs: reproduced the 0.1.4 bug on pytz 2022.7.1 and 2024.1, 18 synthetic probes checked against real imports, 0 wrong).
- Fixed a wrong `not_found` in 0.1.4: a module inside a package that runs `import pkg` (or `import pkg.sub`) binds the top-level name there (for example `pytz.tzinfo.pytz`). Now `cannot_verify`.
- Coverage cost: such names abstain instead of being resolved. Aliased imports (`import pkg as x`), function-local imports and missing attributes are unchanged.
- Known open items, not fixed here: a def of the package name followed by `import package` can report the wrong kind (function instead of module); packages whose sdist keeps source under `lib/` (for example PyYAML) get `cannot_verify` for every name. Neither is a new wrong existence answer. The TYPE_CHECKING alias gray zone from 0.1.4 remains.

## 0.1.4
Independently evaluated at 048be30 (own runs by a separate evaluator; synthetic packages checked against Python itself plus 41 pyparsing.common probes: 0 wrong).
- Fixed `verified` answers under a package name that is both a submodule and a name the package binds itself (found on pyparsing 3.1.2: `from .common import pyparsing_common as common` hides submodule `common`). Now `cannot_verify`. Also covers the case where the package additionally has `from . import common` before or after the alias (the runtime attribute is the alias target).
- Known limits of this fix: a plain `from . import common` (also multi-name or `as common`) alone stays `verified` (correct). A `TYPE_CHECKING`-guarded alias import of a name that is also a submodule can still resolve through the submodule (gray zone: the name is importable but not necessarily an attribute after `import pkg`). The guard abstains on every name under an affected alias, so it over-abstains on real names (e.g. most of `pyparsing.common.*`).

## 0.1.3
Found by `eval/adversarial.py`, which imports small synthetic packages and compares apiverify with Python itself. 0.1.2 gave wrong decisive answers on these constructs, all now fixed with regression coverage (`tests/test_adversarial.py`):
- `verified` for a name defined in a `try:` body that only runs if the import before it works (try bodies are now conditional unless every handler also binds the name).
- `not_found` for names bound by an assignment expression (`:=`), nested tuple unpacking (`a, (b, c) = ...`), `for`/`while` bodies, `with ... as`, `except ... as`, `match` captures, `global` in a function, and class-body loops/walrus.
- `not_found` for metaclass members of a class (`A.mro`), and for subclass members added by `__init_subclass__`.
- `verified` for names that a star import does not export (underscore names, or names outside the source's literal `__all__`), and for annotation-only names (`x: int` with no value).
- `not_found`/`verified` mix-up for a `global` statement in a class body (assignment binds a module name, not a class attribute); now `cannot_verify`. Found by the independent evaluator.
Cost: more `cannot_verify` answers (about 2% more abstentions on rich in our own run). Runtime comparison on 13 popular libraries (own run, `eval/last_run2.txt`): no wrong answers found before or after.
