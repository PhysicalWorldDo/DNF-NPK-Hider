from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from app.core import (
    build_minimal_transparent_img,
    create_same_name_transparent_npk,
    default_hidden_output_path,
    read_npk_entries,
    write_npk_with_entries,
)


class NpkHiderCoreTests(unittest.TestCase):
    def test_default_hidden_output_path_prefixes_original_filename(self) -> None:
        output = default_hidden_output_path(
            Path(r"E:\game\sprite_character.NPK"),
            Path(r"E:\exports"),
        )

        self.assertEqual(output, Path(r"E:\exports\%sprite_character.NPK"))

    def test_build_minimal_transparent_img_is_parseable(self) -> None:
        data = build_minimal_transparent_img()

        self.assertEqual(data[:16], b"Neople Img File\x00")
        self.assertEqual(struct.unpack_from("<i", data, 20)[0], 0)
        self.assertEqual(struct.unpack_from("<i", data, 24)[0], 2)
        self.assertEqual(struct.unpack_from("<i", data, 28)[0], 1)
        self.assertGreater(len(data), 32)

    def test_create_same_name_transparent_npk_preserves_entry_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source.npk"
            output = tmp_path / "hidden.npk"

            # Build a source package with known names through the public API
            # under test. This catches name encoding and NPK index handling.
            write_npk_with_entries(
                source,
                [
                    ("sprite/character/a.img", build_minimal_transparent_img()),
                    ("sprite/character/b.img", build_minimal_transparent_img()),
                ],
                overwrite=True,
            )

            result = create_same_name_transparent_npk(source, output)

            self.assertEqual(result.entry_count, 2)
            self.assertEqual(
                [entry.name for entry in read_npk_entries(output)],
                ["sprite/character/a.img", "sprite/character/b.img"],
            )

    def test_create_same_name_transparent_npk_rejects_same_source_and_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.npk"
            write_npk_with_entries(
                source,
                [("sprite/character/a.img", build_minimal_transparent_img())],
                overwrite=True,
            )

            with self.assertRaises(ValueError):
                create_same_name_transparent_npk(source, source)


if __name__ == "__main__":
    unittest.main()
