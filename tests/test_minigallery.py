"""Tests for mini-gallery parsing and API inventories."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from ansys_sphinx_theme.extension import minigallery


def test_inventory_name_matching(tmp_path: Path) -> None:
    """Disambiguate qualified names and collapse duplicate signatures."""
    inventory = tmp_path / "geometry.json"
    inventory.write_text(
        json.dumps(
            [
                {"name": "M:pkg.surfaces.Plane.project(point)"},
                {"name": "M:pkg.solids.Box.project(point)"},
                {"name": "M:pkg.tools.Tools.repair()"},
                {"name": "M:pkg.tools.Tools.repair(model)"},
                {"name": "F:pkg.tools.rebuild()"},
            ]
        ),
        encoding="utf-8",
    )
    example = tmp_path / "example.py"
    example.write_text(
        '"""Project a point."""\n'
        "import pkg as package\n"
        "package.explicit()\n"
        "pkg.surfaces.Plane.project(point)\n"
        "project(point)\n"
        "Box . project(point)\n"
        "repair()\n"
        "rebuild_all()\n",
        encoding="utf-8",
    )

    index = minigallery._build_library_index(minigallery._read_library_fqns(inventory))
    title, fqns = minigallery._parse_gallery_py(example, index)

    assert title == "Project a point."
    assert fqns == {
        "pkg",
        "pkg.explicit",
        "pkg.surfaces.Plane.project",
        "pkg.tools.Tools.repair",
    }


@pytest.mark.parametrize("suffix", [".ipynb", ".mystnb"])
def test_notebook_inventory_matches_code_only(tmp_path: Path, suffix: str) -> None:
    """Match raw code cells even when magics prevent AST parsing."""
    example = tmp_path / f"example{suffix}"
    code = "%%capture\nsession.repair()\n"
    if suffix == ".ipynb":
        example.write_text(
            json.dumps(
                {
                    "cells": [
                        {"cell_type": "markdown", "source": "# Example\nrebuild()"},
                        {"cell_type": "code", "source": code},
                    ]
                }
            ),
            encoding="utf-8",
        )
    else:
        example.write_text(
            f"# Example\nrebuild()\n\n```{{code-cell}} ipython3\n{code}```\n",
            encoding="utf-8",
        )

    index = {"repair": {"pkg.Tools.repair"}, "rebuild": {"pkg.rebuild"}}
    if suffix == ".ipynb":
        title, fqns, _ = minigallery._parse_notebook(example, index)
    else:
        title, fqns = minigallery._parse_mystnb(example, index)

    assert title == "Example"
    assert fqns == {"pkg.Tools.repair"}


def test_offline_extractor_round_trip(tmp_path: Path) -> None:
    """Generate both JSON files without importing the target package."""
    package = tmp_path / "geometry"
    package.mkdir()
    (package / "__init__.py").write_text(
        'from pathlib import Path\nPath("imported").touch()\nfrom .tools import Tools\n',
        encoding="utf-8",
    )
    (package / "tools.py").write_text(
        "class Tools:\n    async def repair(self): ...\n    def _private(self): ...\n",
        encoding="utf-8",
    )
    excluded = package / "generated"
    excluded.mkdir()
    (excluded / "invalid.py").write_text("not valid Python !", encoding="utf-8")

    examples = tmp_path / "examples"
    for section in ("first", "second"):
        (examples / section).mkdir(parents=True)
    (examples / "first/demo.py").write_text(
        "from geometry import Tools\nimport geometry.tools\ngeometry.tools.Tools().repair()\n",
        encoding="utf-8",
    )
    (examples / "second/demo.py").write_text("session.repair()\n", encoding="utf-8")
    (examples / "second/notebook.ipynb").write_text(
        json.dumps({"cells": [{"cell_type": "code", "source": "session.repair()"}]}),
        encoding="utf-8",
    )

    cli = [sys.executable, "-m", "ansys_sphinx_theme.extension.minigallery_extract"]
    inventory = tmp_path / "geometry.json"
    output = tmp_path / "examples.json"
    subprocess.run(
        [
            *cli,
            "library",
            package,
            "geometry",
            "--exclude-folder",
            "generated",
            "--output",
            inventory,
        ],
        cwd=tmp_path,
        check=True,
    )
    assert minigallery._read_library_fqns(inventory) == {
        "geometry",
        "geometry.tools",
        "geometry.tools.Tools",
        "geometry.tools.Tools.repair",
    }
    subprocess.run(
        [*cli, "examples", examples, "--library-json", inventory, "--output", output],
        cwd=tmp_path,
        check=True,
    )

    assert json.loads(output.read_text(encoding="utf-8")) == {
        "first/demo.py": [
            "geometry",
            "geometry.tools",
            "geometry.tools.Tools",
            "geometry.tools.Tools.repair",
        ],
        "second/demo.py": ["geometry.tools.Tools.repair"],
        "second/notebook.ipynb": ["geometry.tools.Tools.repair"],
    }
    assert not (tmp_path / "imported").exists()


def test_offline_extractor_reports_invalid_source(tmp_path: Path) -> None:
    """Report the invalid module and do not emit an inventory."""
    source = tmp_path / "broken.py"
    source.write_text("def broken(\n", encoding="utf-8")
    output = tmp_path / "library.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ansys_sphinx_theme.extension.minigallery_extract",
            "library",
            tmp_path,
            "pkg",
            "--output",
            output,
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert source.name in result.stderr
    assert not output.exists()


def test_theme_option_generates_gallery_json_before_rendering(tmp_path: Path) -> None:
    """Build both inventories from theme options and render an inventory-only match."""
    package = tmp_path / "src" / "geometry"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text(
        "class Tools:\n    def repair(self): ...\n", encoding="utf-8"
    )

    docs = tmp_path / "doc" / "source"
    examples = docs / "examples" / "nested"
    examples.mkdir(parents=True)
    (examples / "demo.py").write_text('"""Local demo."""\nsession.repair()\n', encoding="utf-8")
    (examples / "demo.rst").write_text("Local gallery page\n==================\n", encoding="utf-8")
    (docs / "conf.py").write_text(
        """
project = "Geometry Test"
html_theme = "ansys_sphinx_theme"
extensions = ["ansys_sphinx_theme.extension.autoapi"]
html_theme_options = {
    "ansys_sphinx_theme_autoapi": {
        "directory": "src/geometry",
        "examples_dirs": ["doc/source/examples"],
        "fqn_prefixes": ["geometry"],
        "generate_gallery_json": {"package": "geometry"},
        "gallery_default_thumbnail": "https://example.org/thumbnail.png",
        "add_toctree_entry": False,
    }
}
""",
        encoding="utf-8",
    )
    (docs / "index.rst").write_text(
        """Geometry Test
=============

.. toctree::

   api/geometry/index
   examples/nested/demo

.. ansys-minigallery:: geometry.Tools.repair
""",
        encoding="utf-8",
    )
    output = tmp_path / "html"
    subprocess.run(
        [sys.executable, "-m", "sphinx", "-q", "-W", "-b", "html", docs, output], check=True
    )

    static = output / "_static"
    assert minigallery._read_library_fqns(static / "geometry_test_library.json") == {
        "geometry",
        "geometry.Tools",
        "geometry.Tools.repair",
    }
    assert json.loads((static / "geometry_test_examples.json").read_text(encoding="utf-8")) == {
        "nested/demo.py": ["geometry.Tools.repair"]
    }
    html = (output / "index.html").read_text(encoding="utf-8")
    assert "Local demo." in html
    assert 'href="examples/nested/demo.html"' in html
