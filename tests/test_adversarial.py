import io, os, sys, unittest, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "eval"))
import adversarial


class AdversarialRuntime(unittest.TestCase):
    def test_no_wrong_decisive_answer_against_runtime(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            stats = adversarial.main()
        self.assertEqual(stats["wrong"], 0, buf.getvalue())
        self.assertGreater(stats["correct"], 50)

    def test_name_shadowing_submodule_abstains(self):
        # found on real pyparsing 3.1.2: `from .common import pyparsing_common as common` shadows submodule `common`
        sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
        from test_resolve import make
        from apiverify.resolve import verify_symbol
        root = make({
            "lib/__init__.py": "from .common import Thing as common\n",
            "lib/common.py": "class Thing:\n    x = 1\nclass Other:\n    pass\n",
        })
        r = verify_symbol("lib.common.Other", "1.0", "lib", _root=root)
        self.assertEqual(r.status, "cannot_verify", r.reason)

    def test_rebound_with_self_import_abstains(self):
        # evaluator gap 1: alias binding plus `from . import common` (either order)
        sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
        from test_resolve import make
        from apiverify.resolve import verify_symbol
        for body in ("from .common import Thing as common\nfrom . import common\n",
                     "from . import common\nfrom .common import Thing as common\n"):
            root = make({"lib/__init__.py": body,
                         "lib/common.py": "class Thing:\n    x = 1\nclass Other:\n    pass\n"})
            r = verify_symbol("lib.common.Other", "1.0", "lib", _root=root)
            self.assertEqual(r.status, "cannot_verify", (body, r.reason))
        root = make({"lib/__init__.py": "from . import common\n",
                     "lib/common.py": "class Other:\n    pass\n"})
        self.assertEqual(verify_symbol("lib.common.Other", "1.0", "lib", _root=root).status, "verified")

    def test_multiname_and_aliased_self_import_with_rebind(self):
        # evaluator micro-variant: `from . import common, other` / `common as common` plus an aliasing binding
        sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
        from test_resolve import make
        from apiverify.resolve import verify_symbol
        alias = "from .common import Thing as common\n"
        for imp in ("from . import common, other\n", "from . import other, common\n", "from . import common as common\n"):
            for body in (alias + imp, imp + alias):
                root = make({"lib/__init__.py": body, "lib/other.py": "y = 1\n",
                             "lib/common.py": "class Thing:\n    x = 1\nclass Other:\n    pass\n"})
                r = verify_symbol("lib.common.Other", "1.0", "lib", _root=root)
                self.assertEqual(r.status, "cannot_verify", (body, r.reason))
        for imp in ("from . import common, other\n", "from . import common as common\n"):
            root = make({"lib/__init__.py": imp, "lib/other.py": "y = 1\n", "lib/common.py": "class Other:\n    pass\n"})
            self.assertEqual(verify_symbol("lib.common.Other", "1.0", "lib", _root=root).status, "verified", imp)

    def test_import_of_own_top_package_binds_name(self):
        # found on pytz 2022.7.1/2024.1: pytz/tzinfo.py does `import pytz`, so `pytz.tzinfo.pytz` exists at runtime
        sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
        from test_resolve import make
        from apiverify.resolve import verify_symbol
        root = make({"lib/__init__.py": "", "lib/sub.py": "import lib\nimport lib.other\n", "lib/other.py": "x = 1\n"})
        r = verify_symbol("lib.sub.lib", "1.0", "lib", _root=root)
        self.assertEqual(r.status, "cannot_verify", r.reason)
        self.assertEqual(verify_symbol("lib.sub.nothing", "1.0", "lib", _root=root).status, "not_found")


if __name__ == "__main__":
    unittest.main()
