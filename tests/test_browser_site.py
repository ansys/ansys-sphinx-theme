"""Playwright coverage for site navigation and rendered components."""

import re

from playwright.sync_api import Page, expect
import pytest
from test_common.common import open_page

CONFIGURATION_PAGE = "user-guide/configuration.html"
SPHINX_DESIGN_PAGE = "examples/sphinx-design.html"
NAVBAR_LINKS = (
    ("Home", "#"),
    ("Getting started", "getting-started.html"),
    ("User guide", "user-guide.html"),
    ("Examples", "examples.html"),
    ("Release notes", "changelog.html"),
)
MORE_MENU_LINKS = (
    ("Contribute", "contribute.html"),
    ("API reference", "examples/api/index.html"),
)
SPHINX_DESIGN_COMPONENTS = (
    pytest.param(".sd-card", id="card"),
    pytest.param(".sd-row, .sd-grid", id="grid"),
    pytest.param(".sd-badge", id="badge"),
)


def test_homepage_loads(page: Page) -> None:
    """Verify the home page renders its main heading.

    Opens index.html and checks the first h1 exists and mentions the theme name or 'Welcome'.
    """
    open_page(page, "index.html")
    heading = page.locator("h1").first
    expect(heading).to_be_attached()
    expect(heading).to_contain_text(re.compile("Ansys Sphinx Theme|Welcome", re.I))


@pytest.mark.parametrize(("text", "href"), NAVBAR_LINKS)
def test_navbar_link(page: Page, text: str, href: str) -> None:
    """Verify each primary navbar link exists and targets the expected page."""
    open_page(page)
    link = page.locator("nav a.nav-link").filter(has_text=text).first
    expect(link).to_be_attached()
    expect(link).to_have_attribute("href", re.compile(re.escape(href)))


@pytest.mark.parametrize(("text", "href"), MORE_MENU_LINKS)
def test_more_menu_link(page: Page, text: str, href: str) -> None:
    """Verify the 'More' dropdown lists each entry with the expected target."""
    open_page(page)
    page.get_by_role("button", name=re.compile("More")).click()
    link = page.locator(".dropdown-menu a").filter(has_text=text).first
    expect(link).to_be_visible()
    expect(link).to_have_attribute("href", re.compile(re.escape(href)))


def test_navbar_end_components(page: Page) -> None:
    """Verify the components at the end of the navbar are present.

    Checks the search bar input, version switcher button, color mode button and GitHub
    repository link are attached. Only the first match of each is used, since some
    components render in more than one place (e.g. desktop and mobile).
    """
    open_page(page)
    expect(page.locator('.search-bar input[type="search"]').first).to_be_attached()
    expect(page.locator("button.version-switcher__button").first).to_be_attached()
    expect(page.locator("button.theme-switch-button").first).to_be_attached()
    expect(page.locator('a[href*="github.com/ansys/ansys-sphinx-theme"]').first).to_be_attached()


def test_navigation_bar_is_present(page: Page) -> None:
    """Verify the page renders a navigation landmark."""
    open_page(page)
    expect(page.locator('nav, [role="navigation"]').first).to_be_attached()


def test_desktop_navigation_bar_height(page: Page) -> None:
    """Keep the desktop navigation and article headers at their original heights."""
    page.set_viewport_size({"width": 1440, "height": 900})
    open_page(page)
    header = page.locator(".bd-header").bounding_box()
    assert header is not None
    assert header["height"] == pytest.approx(80, abs=1)
    article_header = page.locator(".bd-header-article").bounding_box()
    assert article_header is not None
    assert article_header["height"] == pytest.approx(128 / 3, abs=1)


@pytest.mark.parametrize("path", ("", "user-guide.html"))
def test_sidebar_has_links(page: Page, path: str) -> None:
    """Verify the primary sidebar is rendered and contains links.

    Opens the home page and the user guide, and checks the primary sidebar has links.
    """
    open_page(page, path)
    sidebar = page.locator(".bd-sidebar-primary").first
    expect(sidebar).to_be_attached()
    expect(sidebar.locator("a").first).to_be_attached()


def test_version_switcher_exists(page: Page) -> None:
    """Verify the version switcher is rendered.

    Checks the switcher button is attached and shows a non-empty active version.
    """
    open_page(page)
    button = page.locator("button.version-switcher__button").first
    expect(button).to_be_attached()
    expect(button).not_to_be_empty()


def test_version_switcher_opens_dropdown(page: Page) -> None:
    """Verify clicking the version switcher opens its menu.

    Clicks the first switcher button and checks it is expanded and controls a visible menu.
    """
    open_page(page)
    button = page.locator("button.version-switcher__button").first
    expect(button).to_be_visible()
    button.click()
    expect(button).to_have_attribute("aria-expanded", "true")
    menu_id = button.get_attribute("aria-controls")
    expect(page.locator(f"[id='{menu_id}']")).to_be_visible()


def test_theme_switcher_options(page: Page) -> None:
    """Verify the color mode switcher offers all modes and applies one.

    Opens the color mode menu, checks the light, dark and auto buttons exist, selects dark
    and checks the html element gets data-mode='dark'.
    """
    open_page(page)
    switcher = page.locator('button.theme-switch-button[aria-label="Color mode"]').first
    expect(switcher).to_be_attached()
    switcher.click()
    menu = page.locator(".theme-switch-container .dropdown-menu").first
    expect(menu).to_be_visible()
    for mode in ("light", "dark", "auto"):
        expect(
            page.locator(f'button.theme-change-button[data-mode="{mode}"]').first
        ).to_be_attached()
    page.locator('button.theme-change-button[data-mode="dark"]').first.click(force=True)
    expect(page.locator("html")).to_have_attribute("data-mode", "dark")


def test_dark_mode_css_variables_are_defined(page: Page) -> None:
    """Verify dark mode CSS variables resolve to usable colors.

    Forces data-mode='dark' on the html element and checks the search bar CSS variables are
    defined and that the background and body text color are not pure black.
    """
    open_page(page)
    styles = page.evaluate(
        """() => {
            document.documentElement.removeAttribute('data-theme');
            document.documentElement.setAttribute('data-mode', 'dark');
            const computed = getComputedStyle(document.documentElement);
            return {
                background: computed.getPropertyValue('--ast-search-bar-enable-background').trim(),
                text: computed.getPropertyValue('--ast-search-bar-enable-text').trim(),
                bodyColor: getComputedStyle(document.body).color,
            };
        }"""
    )
    assert styles["background"]
    assert styles["text"]
    assert styles["background"] != "rgb(0, 0, 0)"
    assert styles["bodyColor"] != "rgb(0, 0, 0)"


def test_breadcrumbs_exist(page: Page) -> None:
    """Verify breadcrumbs render on a nested page.

    Opens the configuration page and checks the breadcrumb navigation is attached.
    """
    open_page(page, CONFIGURATION_PAGE)
    expect(page.locator('.bd-breadcrumb, nav[aria-label="Breadcrumb"]').first).to_be_attached()


def test_logo_links_to_company_site(page: Page) -> None:
    """Verify the navbar logo is wrapped in a link to the Ansys website."""
    open_page(page)
    logo = page.locator('img[alt*="logo" i], .navbar-brand img, .logo').first
    expect(logo).to_be_attached()
    href = logo.evaluate("element => element.closest('a')?.href")
    assert href is not None, "logo is not wrapped in a link"
    assert re.fullmatch(r"https://www\.ansys\.com/?", href)


def test_edit_this_page_button_exists(page: Page) -> None:
    """Verify the 'Edit on GitHub' button is present on a content page.

    Opens the configuration page and checks the edit button is attached.
    Skipped when the button is not rendered.
    """
    open_page(page, CONFIGURATION_PAGE)
    button = page.locator('.tocsection.editthispage, a:has-text("Edit on GitHub")').first
    assert button is not None, "Edit this page button not found"
    expect(button).to_be_attached()


def test_show_source_button_exists(page: Page) -> None:
    """Verify the 'Show Source' button is present on a content page.

    Opens the configuration page and checks the show source button is attached.
    Skipped when the button is not rendered.
    """
    open_page(page, CONFIGURATION_PAGE)
    button = page.locator('.bd-sidebar-secondary .this-page-menu, a:has-text("Show Source")').first
    assert button is not None, "Show Source button not found"
    expect(button).to_be_attached()


def test_footer_links_and_version(page: Page) -> None:
    """Verify the footer shows copyright, links and the theme version.

    Checks the footer contains a copyright element, at least one link and a theme version
    element with text.
    """
    open_page(page)
    footer = page.locator(".bd-footer")
    expect(footer).to_be_attached()
    expect(footer.locator(".copyright")).to_be_attached()
    assert footer.locator("a").count() > 0
    expect(footer.locator(".theme-version")).to_be_attached()
    expect(footer.locator(".theme-version")).not_to_be_empty()


def test_code_block_and_copy_button(page: Page) -> None:
    """Verify code blocks are highlighted and have a working copy button.

    Opens user-guide/configuration.html, checks a highlighted block and a copy button are
    attached, then clicks the copy button and checks it reports success.
    """
    open_page(page, CONFIGURATION_PAGE)
    expect(page.locator(".highlight").first).to_be_attached()
    copy_button = page.locator("button.copybtn").first
    expect(copy_button).to_be_attached()
    copy_button.click(force=True)
    expect(copy_button).to_have_class(re.compile(r"\bsuccess\b"))


def test_sphinx_tabs(page: Page) -> None:
    """Verify tab sets render and can be switched.

    Opens user-guide/configuration.html, checks a tab set is attached and, when it has more
    than one tab, clicks the second tab label and checks its input becomes checked.
    """
    open_page(page, CONFIGURATION_PAGE)
    tab_set = page.locator(".sd-tab-set").first
    expect(tab_set).to_be_attached()
    labels = tab_set.locator("> label.sd-tab-label")
    assert labels.count() > 1
    labels.nth(1).click()
    expect(tab_set.locator("> input").nth(1)).to_be_checked()


def test_tables(page: Page) -> None:
    """Verify tables render inside the scrollable container.

    Opens examples/table.html and checks the table container has header cells and body rows.
    """
    open_page(page, "examples/table.html")
    table = page.locator(".pst-scrollable-table-container").first
    expect(table).to_be_attached()
    assert table.locator("th").count() > 0
    assert table.locator("tbody tr").count() > 0


def test_admonitions(page: Page) -> None:
    """Verify admonitions render.

    Opens examples/admonitions.html and checks at least one admonition element is attached.
    """
    open_page(page, "examples/admonitions.html")
    expect(
        page.locator(".admonition, .note, .warning, .caution, .tip, .important").first
    ).to_be_attached()


@pytest.mark.parametrize("selector", SPHINX_DESIGN_COMPONENTS)
def test_sphinx_design_component_renders(page: Page, selector: str) -> None:
    """Verify sphinx-design cards, grids and badges render on the example page."""
    open_page(page, SPHINX_DESIGN_PAGE)
    expect(page.locator(selector).first).to_be_attached()


def _contrast_ratio(first: str, second: str) -> float:
    def luminance(color: str) -> float:
        channels = [int(value) / 255 for value in re.findall(r"\d+", color)[:3]]
        assert len(channels) == 3, f"Expected an RGB color, got {color!r}"
        linear = [
            value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
            for value in channels
        ]
        return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("attribute", ("data-theme", "data-mode"))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_sphinx_design_badge_contrast(page: Page, attribute: str, theme: str) -> None:
    """Check all badge colors on page and card surfaces, including linked states."""
    open_page(page, SPHINX_DESIGN_PAGE)
    expect(page.locator(".sd-badge").first).to_be_attached()
    expect(page.locator("a.sd-badge").first).to_be_attached()
    page.evaluate(
        """({attribute, theme}) => {
            const root = document.documentElement;
            root.removeAttribute('data-theme');
            root.removeAttribute('data-mode');
            root.setAttribute(attribute, theme);
            const content = document.querySelector('.bd-content');
            const colors = [
                'primary', 'secondary', 'success', 'info', 'warning', 'danger',
                'light', 'muted', 'dark', 'white', 'black'
            ];
            for (const surface of ['page', 'card']) {
                const container = document.createElement('div');
                container.className = surface === 'card' ? 'sd-card' : '';
                container.style.backgroundColor = surface === 'card'
                    ? 'var(--ast-color-sphinx-design-background)'
                    : 'var(--pst-color-background)';
                for (const color of colors) {
                    for (const variant of ['fill', 'outline']) {
                        const badge = document.createElement('a');
                        badge.className = variant === 'fill'
                            ? `sd-sphinx-override sd-badge sd-bg-${color} sd-bg-text-${color}`
                            : `sd-sphinx-override sd-badge sd-outline-${color} sd-text-${color}`;
                        badge.href = '#';
                        badge.textContent = color;
                        badge.dataset.badge = `${surface}-${color}-${variant}`;
                        container.append(badge);
                    }
                }
                content.append(container);
            }
        }""",
        {"attribute": attribute, "theme": theme},
    )
    results = page.locator("[data-badge]").evaluate_all(
        """badges => badges.map(badge => {
            const style = getComputedStyle(badge);
            return {
                name: badge.dataset.badge,
                color: style.color,
                background: style.backgroundColor,
                border: style.borderColor,
                surface: getComputedStyle(badge.parentElement).backgroundColor,
                shadow: style.boxShadow,
            };
        })"""
    )
    for result in results:
        background = result["background"]
        if background == "rgba(0, 0, 0, 0)":
            background = result["surface"]
        ratio = _contrast_ratio(result["color"], background)
        assert ratio >= 4.5, f"{theme}/{attribute}/{result['name']}: {ratio:.2f}"
        if theme == "light" and result["name"].endswith("-white-fill"):
            assert "rgb(255, 255, 255)" in result["shadow"]
        elif result["shadow"] != "none":
            edge = re.search(r"rgba?\([^)]*\)", result["shadow"])
            assert edge is not None
            assert _contrast_ratio(edge.group(), result["surface"]) >= 3
        if result["name"].endswith("-white-outline"):
            assert result["border"] == "rgb(255, 255, 255)"

    white_outline = page.locator('[data-badge="card-white-outline"]')
    white_outline.hover()
    assert white_outline.evaluate("badge => getComputedStyle(badge).borderColor") == (
        "rgb(255, 255, 255)"
    )

    admonition_colors = page.evaluate(
        """() => {
            const probe = document.createElement('span');
            document.body.append(probe);
            const colors = {};
            for (const name of ['success', 'info', 'warning', 'danger', 'neutral']) {
                probe.style.color = `var(--ast-admonition-${name}-icon)`;
                const icon = getComputedStyle(probe).color;
                probe.style.color = `var(--ast-admonition-${name}-border)`;
                colors[name] = {icon, border: getComputedStyle(probe).color};
            }
            probe.remove();
            return colors;
        }"""
    )
    muted = next(result for result in results if result["name"] == "page-muted-fill")
    assert muted["background"] == admonition_colors.pop("neutral")["icon"]
    for name, colors in admonition_colors.items():
        filled = next(result for result in results if result["name"] == f"page-{name}-fill")
        outlined = next(result for result in results if result["name"] == f"page-{name}-outline")
        assert filled["background"] == colors["icon"]
        assert outlined["border"] == colors["border"]
        assert outlined["shadow"] == "none"

    for color in ("secondary", "success", "info", "warning", "danger", "muted"):
        for variant in ("fill", "outline"):
            badge = page.locator(f'[data-badge="card-{color}-{variant}"]')
            badge.hover()
            assert "underline" in badge.evaluate(
                "badge => getComputedStyle(badge).textDecorationLine"
            )
            colors = badge.evaluate(
                """badge => {
                    const style = getComputedStyle(badge);
                    return [style.color, style.backgroundColor,
                            getComputedStyle(badge.parentElement).backgroundColor];
                }"""
            )
            background = colors[2] if colors[1] == "rgba(0, 0, 0, 0)" else colors[1]
            assert _contrast_ratio(colors[0], background) >= 4.5, (
                f"{theme}/{attribute}/{color}/{variant} hover"
            )
            previous_shadow = badge.evaluate("badge => getComputedStyle(badge).boxShadow")
            badge.focus()
            assert badge.evaluate("badge => badge.matches(':focus-visible')")
            focus_shadow, foreground, background, surface = badge.evaluate(
                """badge => {
                    const style = getComputedStyle(badge);
                    return [style.boxShadow, style.color, style.backgroundColor,
                            getComputedStyle(badge.parentElement).backgroundColor];
                }"""
            )
            assert focus_shadow != "none" and focus_shadow != previous_shadow
            ring_colors = re.findall(r"rgba?\([^)]*\)", focus_shadow)
            assert ring_colors and _contrast_ratio(ring_colors[-1], surface) >= 3
            if background == "rgba(0, 0, 0, 0)":
                background = surface
            assert _contrast_ratio(foreground, background) >= 4.5


def test_clickable_card_navigation(page: Page) -> None:
    """Verify a clickable sphinx-design card navigates to its link.

    Finds the stretched link of the external clickable card and clicks it. Follows a popup
    when the link opens in a new tab, otherwise follows the in-page navigation, and checks
    the resulting URL contains the link's href.
    """
    open_page(page, SPHINX_DESIGN_PAGE)
    link = page.locator(
        '.sd-card:has(.sd-card-title:has-text("Clickable Card (external)")) a.sd-stretched-link'
    ).first
    expect(link).to_be_attached()
    href = link.get_attribute("href") or ""
    target = link.get_attribute("target")
    if target == "_blank":
        with page.expect_popup() as popup_info:
            link.click()
        popup = popup_info.value
        popup.wait_for_load_state()
        assert href in popup.url
    else:
        with page.expect_navigation():
            link.click()
        assert href in page.url


def test_sphinx_design_dropdown(page: Page) -> None:
    """Verify a sphinx-design dropdown opens and shows its content.

    Makes sure the dropdown is closed, clicks its summary, then checks it is open and
    shows the expected content.
    """
    open_page(page, SPHINX_DESIGN_PAGE)
    dropdown = page.locator("details.sd-dropdown").filter(
        has=page.get_by_text("Dropdown title", exact=True)
    )
    expect(dropdown).to_be_attached()
    summary = dropdown.locator("summary.sd-summary-title")
    expect(summary).to_be_attached()
    if dropdown.get_attribute("open") is not None:
        summary.click()
    summary.click()
    expect(dropdown).to_have_attribute("open", "")
    expect(dropdown.locator(".sd-summary-content")).to_be_visible()
    expect(dropdown.locator(".sd-summary-content")).to_contain_text("Dropdown content")
