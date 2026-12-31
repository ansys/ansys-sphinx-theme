"""Sphinx documentation configuration file."""

from importlib.metadata import version as distribution_version
import os
from pathlib import Path
import subprocess
from typing import Any, Dict, List

from github import Github
import plotly.graph_objects as go
import plotly.io as pio
import pyvista
import requests
from sphinx.application import Sphinx
from sphinx.builders.latex import LaTeXBuilder

from ansys_sphinx_theme import (
    __version__,
    ansys_favicon,
    ansys_logo_white,
    ansys_logo_white_cropped,
    generate_404,
    get_version_match,
    latex,
    watermark,
)

pio.renderers.default = "sphinx_gallery"


def _plotly_static_export_available() -> bool:
    """Return ``True`` when Plotly static image export is available."""
    try:
        go.Figure().to_image(format="png")
    except Exception:
        return False
    return True


PLOTLY_STATIC_EXPORT_AVAILABLE = _plotly_static_export_available()

THIS_PATH = Path(__file__).parent.resolve()
PYANSYS_LIGHT_SQUARE = (THIS_PATH / "_static" / "pyansys_light_square.png").resolve()
EXAMPLE_PATH = (THIS_PATH / "examples" / "sphinx_examples").resolve()

# Project information
project = "ansys_sphinx_theme"
author = "Synopsys, Inc. and ANSYS, Inc."
release = version = __version__
cname = os.getenv("DOCUMENTATION_CNAME", "sphinxdocs.ansys.com")
switcher_version = get_version_match(__version__)

# HTML configuration
html_favicon = ansys_favicon
html_theme = "ansys_sphinx_theme"
html_short_title = html_title = "Ansys Sphinx Theme"
html_static_path = ["_static"]
templates_path = ["_templates"]

html_context = {
    "github_user": "ansys",
    "github_repo": "ansys-sphinx-theme",
    "github_version": "main",
    "doc_path": "doc/source",
    "page_assets": {
        "examples/table": {
            "needs_datatables": True,
        },
    },
}

html_theme_options: dict[str, Any] = {
    "github_url": "https://github.com/ansys/ansys-sphinx-theme",
    "contact_mail": "pyansys.core@ansys.com",
    "use_edit_page_button": True,
    "additional_breadcrumbs": [
        ("PyAnsys", "https://docs.pyansys.com/"),
    ],
    "switcher": {
        "json_url": f"https://{cname}/versions.json",
        "version_match": get_version_match(__version__),
    },
    "logo": "ansys",
    "search_extra_sources": {
        "PyAnsys": "https://docs.pyansys.com/version/stable/",
        "Actions": "https://actions.docs.ansys.com/version/stable/",
    },
    "search_filters": {
        "User guide": [
            "user-guide/",
            "getting-started/",
            "index/",
        ],
        "Release notes": ["changelog"],
        "Examples": ["examples/"],
        "Contributing": ["contribute/"],
    },
    "cheatsheet": {
        "file": "cheat_sheet/cheat_sheet.qmd",
        "title": "Ansys Sphinx Theme cheat sheet",
        "version": f"{version}",
        "pages": ["index"],
    },
    "announcement_banner": [
        {
            "message": "From version `1.10.0`, the ansys_sphinx_theme package supports new "
            "announcement banner features.",
            "type": "info",
            "link": "https://sphinxdocs.ansys.com/version/dev/user-guide/options.html#announcement-banner",
        },
    ],
}


html_js_files = ["https://cdn.plot.ly/plotly-3.0.1.min.js"]


# Sphinx extensions
extensions = [
    "ansys_sphinx_theme",
    "numpydoc",
    "sphinx_design",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.intersphinx",
    "sphinx.ext.todo",
    "sphinx_copybutton",
    "notfound.extension",
    "sphinx_jinja",
    "sphinx.ext.mathjax",
]

# Intersphinx mapping
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "sphinx": ("https://www.sphinx-doc.org/en/master", None),
}

# numpydoc configuration
numpydoc_show_class_members = False
numpydoc_xref_param_type = True
numpydoc_validate = True
numpydoc_validation_checks = {
    "GL06",  # Found unknown section
    "GL07",  # Sections are in the wrong order.
    "GL09",  # Deprecation warning should precede extended summary
    "GL10",  # reST directives {directives} must be followed by two colons
    "SS01",  # No summary found
    "SS02",  # Summary does not start with a capital letter
    "SS04",  # Summary contains heading whitespaces
    "RT02",  # The first line of the Returns section should contain only the type
}

suppress_warnings = ["config.cache", "design.fa-build"]

# The suffix(es) of source filenames.
source_suffix = ".rst"

# The master toctree document.
master_doc = "index"

# additional logos for the latex coverpage
LaTeXBuilder.supported_image_types = ["image/png", "image/pdf", "image/svg+xml"]
latex_additional_files = [watermark, ansys_logo_white, ansys_logo_white_cropped]
latex_elements = {"preamble": latex.generate_preamble(html_title)}

# Not found page
notfound_context = {
    "body": generate_404(),
}
notfound_no_urls_prefix = True

# ONLY FOR ANSYS-SPHINX-THEME
exclude_patterns = [
    "links.rst",
    "examples/sphinx-gallery/README.rst",
    "sg_execution_times.rst",
    "examples/gallery-examples/*.ipynb",
]
rst_epilog = ""
with Path.open(THIS_PATH / "links.rst", "r") as f:
    rst_epilog += f.read()


linkcheck_exclude_documents = ["changelog"]
linkcheck_ignore = [
    r"https://sphinxdocs.ansys.com/version/*",
    r"https://example.com/*",
    r"https://www.fusejs.io/api/*",
]
if switcher_version != "dev":
    linkcheck_ignore.append(
        f"https://github.com/ansys/ansys-sphinx-theme/releases/tag/v{__version__}"
    )

latex_engine = "xelatex"

# Configure the Jinja contexts

jinja_contexts: dict[str, dict[str, Any]] = {
    "install_guide": {
        "version": f"v{version}" if not version.endswith("dev0") else "main",
    },
    "pdf_guide": {"version": get_version_match(__version__)},  # noqa: E501
    "toxenvs": {
        "envs": subprocess.run(
            ["tox", "list", "-d", "-q"], capture_output=True, text=True
        ).stdout.splitlines()[1:],
    },
}


def extract_example_links(
    repo_fullname: str,
    path_relative_to_root: str,
    exclude_files: List[str] = [],
    ref: str = "",
) -> List[str]:
    """
    Extract example links from a specific GitHub repository.

    Parameters
    ----------
    repo_fullname : str
        Fullname of the repository to extract example links from.
    path_relative_to_root : str
        Path relative to the root of the repository to extract example links from.
    exclude_files : list of str
        A list of files to exclude from the returned example links.
    ref : str, optional
        Git reference to read from. Defaults to the repository's default branch.

    Returns
    -------
    list
        List of example links.
    """
    token = os.getenv("GITHUB_TOKEN", "")
    g = Github(token) if token else Github()
    repo = g.get_repo(repo_fullname)
    contents = repo.get_contents(path_relative_to_root, ref=ref)
    if not isinstance(contents, list):
        contents = [contents]
    example_links = []
    for content in contents:
        if content.type == "dir":
            example_links.extend(
                extract_example_links(repo_fullname, content.path, exclude_files, ref=ref)
            )
        elif content.type == "file":
            if content.name not in exclude_files:
                example_links.append(content.download_url)

    return example_links


def download_and_process_files(example_links: List[str]) -> List[str]:
    """Download and process a series of example files.

    This function downloads a series of example files using a
    list of links and processes each file.

    Parameters
    ----------
    example_links : List[str]
        List of links to the example files to be downloaded.

    Returns
    -------
    list
        List of the names of the processed files.
    """
    file_names = []
    for link in example_links:
        file_name = link.split("/")[-1]
        file_path = str((EXAMPLE_PATH / file_name).absolute())
        with open(file_path, "wb") as f:  # noqa: PTH123
            response = requests.get(link)
            content = response.content.decode()
            # Replace the "target" string with the file name in the example files
            processed_content = "\n".join(
                line.replace("target", file_name) for line in content.splitlines()
            )
            f.write(f"{processed_content}\n\n".encode())
        file_names.append(file_name)

    return file_names


# Skip building examples if desired
BUILD_EXAMPLES = True if os.environ.get("BUILD_EXAMPLES", "true") == "true" else False
jinja_contexts["main_toctree"] = {"build_examples": BUILD_EXAMPLES}

if not BUILD_EXAMPLES:
    exclude_patterns.extend(["examples.rst", "examples/**", "examples/api/**"])
else:
    # Autoapi examples
    extensions.append("ansys_sphinx_theme.extension.autoapi")
    html_theme_options["ansys_sphinx_theme_autoapi"] = {
        "project": project,
        "directory": "src/ansys_sphinx_theme/examples",
        "output": "examples/api",
        "own_page_level": "function",
        "package_depth": 1,
        # Minigallery: scan these directories for .py and .ipynb examples
        "examples_dirs": [
            "doc/source/examples/sphinx-gallery",
            "doc/source/examples/nbsphinx",
        ],
        "gallery_default_thumbnail": "_static/pyansys_light_square.png",
        "fqn_prefixes": ["ansys_sphinx_theme"],
        "generate_gallery_json": {
            "package": "ansys_sphinx_theme.examples",
        },
        # Demo: consume a pre-built JSON from the published stable docs.
        # In a real project this JSON would come from another library's CI build.
        # Each entry maps bare filenames in the JSON to a base URL or docdir.
        # Two entries are needed because .py (gallery) and .ipynb (nbsphinx)
        # live at different URL paths in the published site.
        # "examples_json": [
        #     {
        #         "file": "demo_external_examples.json",
        #         "base_url": (
        #             "https://sphinxdocs.ansys.com/version/stable/examples/gallery-examples"
        #         ),
        #         "fqn_prefixes": ["ansys_sphinx_theme"],
        #     },
        #     {
        #         "file": "demo_external_examples.json",
        #         "base_url": ("https://sphinxdocs.ansys.com/version/stable/examples/nbsphinx"),
        #         "fqn_prefixes": ["ansys_sphinx_theme"],
        #     },
        # ],
    }

    # Gallery of examples
    extensions.extend(["nbsphinx", "sphinx_gallery.gen_gallery"])
    image_scrapers: tuple[str, ...] = ("pyvista", "matplotlib")
    if PLOTLY_STATIC_EXPORT_AVAILABLE:
        image_scrapers += ("plotly.io._sg_scraper.plotly_sg_scraper",)

    sphinx_gallery_conf = {
        # path to your examples scripts
        "examples_dirs": ["examples/sphinx-gallery/"],
        # path where to save gallery generated examples
        "gallery_dirs": ["examples/gallery-examples/"],
        # Pattern to search for example files
        "filename_pattern": r"\.py",
        # Remove the "Download all examples" button from the top level gallery
        "download_all_examples": False,
        # Modules for which function level galleries are created.  In
        "image_scrapers": image_scrapers,
        "default_thumb_file": str(PYANSYS_LIGHT_SQUARE),
    }
    pyvista.BUILDING_GALLERY = True
    pyvista.OFF_SCREEN = True
    nbsphinx_custom_formats = {
        ".mystnb": ["jupytext.reads", {"fmt": "ipynb"}],
    }

    nbsphinx_prolog = """
Download this example as a :download:`Jupyter notebook </{{ env.docname }}.ipynb>`.

----
"""
    nbsphinx_thumbnails = {
        "examples/nbsphinx/jupyter-notebook": "_static/pyansys_light_square.png",
        "examples/nbsphinx/minigallery-demo": "_static/pyansys_light_square.png",
    }

    # Third party examples
    example_links = extract_example_links(
        "executablebooks/sphinx-design",
        "docs/snippets/rst",
        exclude_files=["article-info.txt"],
        ref=f"v{distribution_version('sphinx-design')}",
    )
    file_names = download_and_process_files(example_links)

    admonitions_links = extract_example_links(
        "pydata/pydata-sphinx-theme",
        "docs/examples/kitchen-sink/admonitions.rst",
    )

    admonitions_links = download_and_process_files(admonitions_links)
    todo_include_todos = True  # admonition todo needs this to be True

    jinja_contexts["examples"] = {"inputs_examples": file_names}
    jinja_contexts["admonitions"] = {"inputs_admonitions": admonitions_links}


jinja_globals = {
    "ANSYS_SPHINX_THEME_VERSION": version,
}


def revert_exclude_patterns(app, env):
    """Revert the exclude patterns.

    Parameters
    ----------
    app : Sphinx
        Sphinx application instance.
    env : BuildEnvironment
        The build environment.

    Notes
    -----
    Remove the examples/gallery-examples/*.ipynb pattern from the exclude patterns.
    When the nbsphinx extension is enabled, the exclude patterns are modified
    to exclude the examples/gallery-examples/*.ipynb pattern. This function reverts
    the exclude patterns to their original state.
    """
    excluded_pattern = env.config.exclude_patterns
    excluded_pattern.remove("examples/gallery-examples/*.ipynb")
    env.config.exclude_patterns = excluded_pattern


def setup(app: Sphinx) -> Dict[str, str | bool]:
    """Sphinx hooks to add to the setup."""
    app.connect("env-updated", revert_exclude_patterns)
    return {
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
