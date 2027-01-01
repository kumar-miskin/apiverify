import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_resolve import make, verify_symbol

SRC = {"lib/__init__.py": """
    class Client:
        def __init__(self, a, session):
            self.x, self.y = a, a
            [self.p, *self.q] = a
            for self.i in a:
                pass
            with open(a) as self.fh:
                pass
            self.session = session
        def rename(me):
            me.z = 1
        async def start(self, ctx):
            async with ctx as (self.m, self.n):
                pass
        @staticmethod
        def copy(other):
            other.not_mine = 1
"""}


class InstanceAttributes(unittest.TestCase):
    def setUp(self):
        self.root = make(SRC)

    def v(self, sym):
        return verify_symbol("lib.Client." + sym, "1.0", "lib", _root=self.root)

    def test_every_assignment_form_is_found(self):
        for name in ["x", "y", "p", "q", "i", "fh", "z", "m", "n", "session"]:
            with self.subTest(name=name):
                r = self.v(name)
                self.assertEqual((r.status, r.kind), ("verified", "instance attribute"))

    def test_attribute_of_an_instance_attribute_abstains(self):
        self.assertEqual(self.v("session.get").status, "cannot_verify")

    def test_absent_names_stay_not_found(self):
        for name in ["nope", "nope.get", "not_mine"]:
            with self.subTest(name=name):
                self.assertEqual(self.v(name).status, "not_found")


if __name__ == "__main__":
    unittest.main()
