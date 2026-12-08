"""Integration and browser tests for search filters."""

import json
from pathlib import Path
from time import sleep

from playwright.sync_api import Page, Route, expect
import pytest
from sphinx.application import Sphinx


@pytest.mark.parametrize(
    ("options", "expected", "labels"),
    [
        (
            {},
            {
                "index.html",
                "guide.html",
                "guide/included.html",
                "guide/excluded.html",
                "guide-extra.html",
                "api/topic.html",
                "release.html",
                "release-extra.html",
            },
            None,
        ),
        (
            {
                "search_filters": {
                    "Guide": ["guide/"],
                    "API": ["api/*"],
                    "Release": ["release"],
                    "Later match": ["guide"],
                },
                "static_search": {"files_to_exclude": ["guide/excluded"]},
            },
            {"guide.html", "guide/included.html", "api/topic.html", "release.html"},
            {"Guide", "API", "Release"},
        ),
        ({"search_filters": {"Unmatched": ["missing/"]}}, set(), set()),
    ],
)
def test_generated_search_index(
    tmp_path: Path, options: dict[str, object], expected: set[str], labels: set[str] | None
) -> None:
    """Include all pages by default, or only matching and non-excluded pages."""
    source = tmp_path / "source"
    source.mkdir()
    (source / "conf.py").write_text(
        "extensions = ['ansys_sphinx_theme']\n"
        "html_theme = 'ansys_sphinx_theme'\n"
        f"html_theme_options = {options!r}\n",
        encoding="utf-8",
    )
    documents = (
        "guide",
        "guide/included",
        "guide/excluded",
        "guide-extra",
        "api/topic",
        "release",
        "release-extra",
    )
    (source / "index.rst").write_text(
        "Home\n====\n\n.. toctree::\n\n" + "".join(f"   {document}\n" for document in documents),
        encoding="utf-8",
    )
    for document in documents:
        path = source / f"{document}.rst"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"{document}\n{'=' * len(document)}\n\nSearchable text.\n", encoding="utf-8"
        )

    output = tmp_path / "html"
    app = Sphinx(source, source, output, tmp_path / "doctrees", "html", freshenv=True)
    app.build()
    assert app.statuscode == 0
    data = json.loads((output / "_static" / "search.json").read_text(encoding="utf-8"))
    assert {item["href"].split("#", 1)[0] for item in data} == expected
    if labels is not None:
        assert {item["objectID"] for item in data} == labels


def test_search_sidebar_uses_current_index(page: Page) -> None:
    """Ignore old cached labels and update the sidebar when the index changes."""
    page.goto("/")
    page.evaluate(
        """async () => {
            const db = await new Promise((resolve, reject) => {
                const request = indexedDB.open("search-cache", 1);
                request.onupgradeneeded = () => {
                    if (!request.result.objectStoreNames.contains("indexes"))
                        request.result.createObjectStore("indexes");
                };
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
            await new Promise((resolve, reject) => {
                const transaction = db.transaction("indexes", "readwrite");
                transaction.objectStore("indexes").put(
                    [{objectID: "Old page", title: "old", text: "uniquetoken",
                      section: "old", href: "old.html"}],
                    "main-search-index",
                );
                transaction.oncomplete = resolve;
                transaction.onerror = () => reject(transaction.error);
            });
            db.close();
        }"""
    )
    index = [
        {
            "objectID": "User Guide",
            "title": "Guide",
            "section": "Guide",
            "text": "x " * 100 + "uniquetoken",
            "href": "guide.html",
        },
        {
            "objectID": "API Reference",
            "title": "API",
            "section": "API",
            "text": "x " * 100 + "uniquetoken",
            "href": "api.html",
        },
    ]

    def serve_index(route: Route) -> None:
        sleep(0.6)
        route.fulfill(json=index)

    page.route("**/_static/search.json", serve_index)
    page.goto("/search.html?q=uniquetoken")
    labels = page.locator("#objectid-dropdown .checkbox-item label")
    expect(labels).to_have_text(["User Guide", "API Reference"])
    expect(page.locator("#search-results .result-item")).to_have_count(2)
    page.locator('#objectid-dropdown input[value="API Reference"]').check()
    expect(page.locator("#search-results .result-item")).to_have_count(1)
    expect(page.locator("#search-results .result-title")).to_have_attribute("href", "api.html")

    index[:] = [index[1]]
    page.reload()
    expect(labels).to_have_text(["API Reference"])
    expect(page.locator("#search-results .result-item")).to_have_count(1)
