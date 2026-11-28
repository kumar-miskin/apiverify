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


if __name__ == "__main__":
    unittest.main()
