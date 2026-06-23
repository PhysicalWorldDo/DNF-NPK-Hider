from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from .core import (
    build_minimal_transparent_img,
    create_same_name_transparent_npk,
    read_npk_entries,
    write_npk_with_entries,
)


def run_smoke_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "source.npk"
        hidden = root / "hidden.npk"
        transparent_img = build_minimal_transparent_img()

        write_npk_with_entries(
            source,
            [
                ("sprite/test/a.img", transparent_img),
                ("sprite/test/b.img", transparent_img),
            ],
            overwrite=True,
        )
        hidden_result = create_same_name_transparent_npk(source, hidden)

        if hidden_result.entry_count != 2:
            return 1
        if [entry.name for entry in read_npk_entries(hidden)] != [
            "sprite/test/a.img",
            "sprite/test/b.img",
        ]:
            return 1
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="DNF NPK hide tool")
    parser.add_argument("--smoke-test", action="store_true")
    parser.add_argument("--same-name-transparent", nargs=2, metavar=("SOURCE_NPK", "OUTPUT_NPK"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.smoke_test:
        return run_smoke_test()
    if args.same_name_transparent:
        source, output = args.same_name_transparent
        create_same_name_transparent_npk(Path(source), Path(output))
        return 0

    from .gui import launch

    launch()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
