"""Command line: esmond-clean thesis.docx [more files] [--check]"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .clean import clean_file, inspect_file


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="esmond-clean",
        description="Remove author, institution and editing history from .docx and .pdf files. "
                    "Writes <name>.clean.<ext> next to the original; the original is not changed.",
        epilog="Made by Esmond, academic review for theses and papers: https://www.esmondreview.com",
    )
    p.add_argument("files", nargs="+", help=".docx or .pdf files")
    p.add_argument("--check", action="store_true", help="only show the metadata, change nothing")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = p.parse_args(argv)

    status = 0
    for f in args.files:
        try:
            if args.check:
                found = inspect_file(f)
                print(f"{f}: " + ("no identifying metadata found" if not found else ""))
                for k, v in found.items():
                    print(f"  {k}: {v}")
            else:
                dst, changes = clean_file(f)
                print(f"{f} -> {dst}")
                for c in changes or ["nothing to remove"]:
                    print(f"  {c}")
        except (ValueError, OSError) as e:
            print(f"{f}: {e}", file=sys.stderr)
            status = 1
    if not args.check:
        print("\nNames or student numbers in the text itself are not removed. Read your file before you share it.")
    return status


if __name__ == "__main__":
    sys.exit(main())
