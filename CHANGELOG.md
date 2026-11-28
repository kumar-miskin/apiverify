# Changelog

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
