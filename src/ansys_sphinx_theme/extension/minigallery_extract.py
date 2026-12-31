# Copyright (C) 2021 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Generate mini-gallery JSON from local API and example sources."""

import argparse
import ast
from collections.abc import Iterator, Sequence
import json
import logging
from pathlib import Path
import tokenize

from ansys_sphinx_theme.extension.minigallery import (
    _build_library_index,
    _parse_gallery_py,
    _parse_mystnb,
    _parse_notebook,
    _read_library_fqns,
)


def _raise_walk_error(error: OSError) -> None:
    raise error


def _source_files(root: Path, excluded: set[str]) -> Iterator[Path]:
    if not root.is_dir():
        raise ValueError(f"source directory does not exist: {root}")
    for directory, dirs, files in root.walk(on_error=_raise_walk_error):
        dirs[:] = sorted(
            name for name in dirs if not name.startswith((".", "_")) and name not in excluded
        )
        for name in sorted(files):
            path = directory / name
            if not name.startswith(".") and path.is_file() and not path.is_symlink():
                yield path


def _api_names(body: list[ast.stmt], namespace: str, *, in_class: bool = False) -> Iterator[str]:
    for node in body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            name = f"{namespace}.{node.name}"
            yield f"T:{name}"
            yield from _api_names(node.body, name, in_class=True)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                kind = "M" if in_class else "F"
                yield f"{kind}:{namespace}.{node.name}"
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and not target.id.startswith("_"):
                    yield f"P:{namespace}.{target.id}"


def _extract_library(root: Path, package: str, excluded: set[str]) -> list[dict[str, str]]:
    if not all(part.isidentifier() for part in package.split(".")):
        raise ValueError(f"invalid dotted package name: {package!r}")
    names: set[str] = set()
    for path in _source_files(root, excluded):
        if path.suffix != ".py" or (path.stem.startswith("_") and path.stem != "__init__"):
            continue
        parts = path.relative_to(root).with_suffix("").parts
        if path.stem == "__init__":
            parts = parts[:-1]
        if not all(part.isidentifier() for part in parts):
            continue
        module = ".".join((package, *parts))
        with tokenize.open(path) as source:
            tree = ast.parse(source.read(), filename=str(path))
        names.add(f"MOD:{module}")
        names.update(_api_names(tree.body, module))
    if not names:
        raise ValueError(f"no public Python modules found in {root}")
    return [{"name": name} for name in sorted(names)]


def _extract_examples(root: Path, library_json: Path) -> dict[str, list[str]]:
    known_fqns = _read_library_fqns(library_json)
    if not known_fqns:
        raise ValueError(f"no API names found in {library_json}")
    index = _build_library_index(known_fqns)
    result: dict[str, list[str]] = {}
    for path in _source_files(root, set()):
        if path.suffix == ".py" and not path.name.startswith("_") and path.name != "conf.py":
            _, refs = _parse_gallery_py(path, index, resolve_imports=False)
        elif path.suffix == ".ipynb":
            _, refs, _ = _parse_notebook(path, index, resolve_imports=False)
        elif path.suffix == ".mystnb":
            _, refs = _parse_mystnb(path, index, resolve_imports=False)
        else:
            continue
        matches = refs & known_fqns
        if matches:
            result[path.relative_to(root).as_posix()] = sorted(matches)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    """Run the offline library or example extractor."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    library = commands.add_parser("library", help="inventory public Python declarations")
    library.add_argument("source_dir", type=Path, help="directory corresponding to the package")
    library.add_argument("package", help="dotted import name of the package")
    library.add_argument("--exclude-folder", action="append", default=[], help="folder to skip")
    examples = commands.add_parser("examples", help="index example references against an inventory")
    examples.add_argument("source_dir", type=Path, help="root of the example source files")
    examples.add_argument("--library-json", required=True, type=Path)
    for command in (library, examples):
        command.add_argument("--output", required=True, type=Path, help="path to the output JSON")

    args = parser.parse_args(argv)
    logging.basicConfig()
    try:
        if args.command == "library":
            data = _extract_library(args.source_dir, args.package, set(args.exclude_folder))
        else:
            data = _extract_examples(args.source_dir, args.library_json)
        args.output.write_text(json.dumps(data, indent=4, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError, SyntaxError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
