from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from app.cli import main, run_smoke_test


class CliTests(unittest.TestCase):
    def test_run_smoke_test_completes_successfully(self) -> None:
        self.assertEqual(run_smoke_test(), 0)

    def test_empty_package_command_is_not_available(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "empty.npk"
            stderr = io.StringIO()

            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                main(["--empty", str(output)])

            self.assertNotEqual(raised.exception.code, 0)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
