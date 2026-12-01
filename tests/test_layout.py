import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_resolve import make
from apiverify.resolve import verify_symbol


class LibLayout(unittest.TestCase):
    def test_lib_layout_resolves(self):
        root = make({"lib/pkg/__init__.py": "def f(): pass\n"})
        self.assertEqual(verify_symbol("pkg.f", "1", "pkg", _root=root).status, "verified")
        self.assertEqual(verify_symbol("pkg.g", "1", "pkg", _root=root).status, "not_found")

    def test_lib_with_lib3_sibling_abstains(self):
        # old PyYAML: py2 code in lib/, py3 code in lib3/. Ambiguous layout, so abstain.
        root = make({"lib/pkg/__init__.py": "def f(): pass\n", "lib3/pkg/__init__.py": "def h(): pass\n"})
        for s in ("pkg.f", "pkg.h", "pkg.g"):
            self.assertEqual(verify_symbol(s, "1", "pkg", _root=root).status, "cannot_verify", s)


if __name__ == "__main__":
    unittest.main()
