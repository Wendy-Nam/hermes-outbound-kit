"""A pinned Hermes runtime can use a versioned POSIX Python executable."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import unittest

import src  # noqa: F401
import paths


@unittest.skipUnless(os.name == "posix", "POSIX managed interpreter layout")
class ScopedPythonTest(unittest.TestCase):
    def test_versioned_python_with_symlink_aliases(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            home = root / "home"
            entry = "python-3.14.7+20260901-darwin-arm64"
            directory = home / "tools" / entry / "bin"
            directory.mkdir(parents=True)
            (home / "tools/facts.json").write_text(
                json.dumps({"packages": {"python": {
                    "entry": entry, "version": "3.14.7+20260901",
                }}}),
                encoding="utf-8",
            )
            executable = directory / "python3.14"
            executable.touch(mode=0o700)
            (directory / "python3").symlink_to(executable.name)
            (directory / "python").symlink_to(executable.name)

            self.assertEqual(paths.resolve_python(home, "posix"), executable)

            outside = root / "external-python"
            executable.rename(outside)
            executable.symlink_to(outside)
            self.assertIsNone(paths.resolve_python(home, "posix", required=False))
