from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.sign_macos import signing_targets


class MacSigningTest(unittest.TestCase):
    def test_signs_nested_code_once_then_framework_and_app(self):
        with TemporaryDirectory() as tmp:
            app = Path(tmp).resolve() / 'Sceneit.app'
            launcher = app / 'Contents/MacOS/Sceneit'
            launcher.parent.mkdir(parents=True)
            framework = app / 'Contents/Resources/server/_internal/Python.framework'
            python = framework / 'Versions/3.13/Python'
            python.parent.mkdir(parents=True)
            engine = framework.parent / 'sceneit-server'
            for binary in (launcher, python, engine):
                binary.write_bytes(bytes.fromhex('cffaedfe'))
            (framework / 'Python').symlink_to('Versions/3.13/Python')
            (framework.parent / 'alias').symlink_to(engine.name)
            (framework.parent / 'README.md').write_text('license')
            self.assertEqual(list(signing_targets(app)), [engine, framework, app])
