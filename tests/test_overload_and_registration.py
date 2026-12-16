import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

from apiverify import verify_symbol


class OverloadAndRegistrationTests(unittest.TestCase):
    def fixture(self, files):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(content), encoding='utf-8')
        return root

    def verify(self, root, symbol):
        return verify_symbol(symbol, '1.0', 'lib', _root=root)

    def runtime(self, root, script):
        return subprocess.check_output([sys.executable, '-S', '-c', script], cwd=root,
                                       env={**os.environ, 'PYTHONPATH': str(root)}, text=True).strip()

    def test_overload_fallback_does_not_verify_the_tail(self):
        root = self.fixture({
            'lib/__init__.py': '''
                from typing import overload
                from .retry import policy

                @overload
                def retry(handler: str) -> str: ...
                @overload
                def retry(handler: int) -> int: ...
                def retry(handler, *, attempts=3): return handler

                @overload
                def declaration_only(): ...
            ''',
            'lib/retry.py': 'import re\ndef policy(): pass\n',
            'lib/real_child.py': 'def member(): pass\n',
        })
        self.assertEqual(self.runtime(root, '''
import importlib, lib
sub = importlib.import_module('lib.retry')
print(hasattr(lib.retry, 're'), hasattr(lib.retry, 'policy'), hasattr(sub, 're'), hasattr(sub, 'policy'))
'''), 'False False True True')
        for name in ('lib.retry.re', 'lib.retry.policy', 'lib.declaration_only.member'):
            with self.subTest(name=name):
                self.assertEqual(self.verify(root, name).status, 'cannot_verify')
        head = self.verify(root, 'lib.retry')
        self.assertEqual(head.status, 'verified')
        self.assertIn('attempts=3', head.signature)
        self.assertEqual(self.verify(root, 'lib.declaration_only').status, 'verified')
        self.assertEqual(self.verify(root, 'lib.real_child.member').status, 'verified')

    def test_module_registration_abstains_and_preserves_static_members(self):
        files = {
            'lib/__init__.py': 'from .builder import HTML\n',
            'lib/builder/__init__.py': '''
                import sys

                def register(module):
                    this_module = sys.modules[__name__]
                    for name in module.__all__:
                        setattr(this_module, name, getattr(module, name))

                from . import standard
                register(standard)
                try:
                    from . import optional
                except ImportError:
                    pass
                else:
                    register(optional)

                def explicit(): pass
            ''',
            'lib/builder/standard.py': '__all__ = ["HTML"]\nclass HTML:\n    features = []\n',
            'lib/ordinary.py': '''
                import sys
                def unrelated_scope():
                    target = sys.modules[__name__]
                    return target
                def configure(target):
                    setattr(target, 'count', 1)
                class Example:
                    def mount(self):
                        setattr(self, 'attached', True)
            ''',
        }
        for optional in (False, True):
            with self.subTest(optional=optional):
                active = dict(files)
                if optional:
                    active['lib/builder/optional.py'] = '__all__ = ["XML"]\nclass XML:\n    def feed(self): pass\n'
                root = self.fixture(active)
                self.assertEqual(self.runtime(root, "import lib; print(hasattr(lib.HTML, 'features'), hasattr(lib.builder, 'XML'))"),
                                 f'True {optional}')
                for name in ('lib.HTML.features', 'lib.builder.HTML.features', 'lib.builder.XML.feed'):
                    checked = self.verify(root, name)
                    self.assertEqual(checked.status, 'cannot_verify', (name, checked.reason))
                    self.assertIn('alias of its module object', checked.reason)
                for name in ('lib.builder.explicit', 'lib.builder.standard.HTML.features', 'lib.ordinary.Example.mount'):
                    self.assertEqual(self.verify(root, name).status, 'verified')
                self.assertEqual(self.verify(root, 'lib.ordinary.missing').status, 'not_found')
