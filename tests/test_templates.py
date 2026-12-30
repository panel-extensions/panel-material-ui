import gc
import pathlib
import re
import weakref
from io import StringIO
from types import SimpleNamespace

import pytest

import panel_material_ui as pmui
from bokeh.document import Document
from panel.config import config
from panel.io.resources import CDN_DIST
from panel.io.state import state
from panel.util import edit_readonly
from panel_material_ui.base import _env
from panel_material_ui.template.base import Meta
from panel_material_ui.theme import PANEL_DESIGN_HOOKS

STATIC_PATH = pathlib.Path(__file__).parent.parent / "doc" / "_static"


def _to_html(page: pmui.Page):
    export = StringIO()
    with config.set(inline=False):
        page.save(export)
    export.seek(0)
    return export.read()


def _render_page(**kwargs) -> str:
    """
    Render the page with the given meta information.
    """
    page = pmui.Page(**kwargs)
    return _to_html(page)


def test_default_page_parameters():
    html = _render_page()

    # Panel's base template (Panel >= 1.10) also declares the icon sizes.
    assert re.search(f'<link rel="icon"[^>]* href="{CDN_DIST}images/favicon.ico">', html)
    assert re.search(f'<link rel="apple-touch-icon"[^>]* href="{CDN_DIST}images/apple-touch-icon.png">', html)
    assert not """<meta name="name" """ in html
    assert not """<meta name="description" """ in html
    assert not """<meta name="keywords" """ in html
    assert not """<meta name="author" """ in html
    assert """<meta name="viewport" content="width=device-width, initial-scale=1.0">""" in html
    assert not """<meta http-equiv="refresh" """ in html


@pytest.mark.parametrize(
    "key, value, expected",
    [
        (
            "meta_name", "My Name", """<meta name="name" content="My Name">"""
        ),
        (
            "meta_description", "My Description", """<meta name="description" content="My Description">"""
        ),
        (
            "meta_keywords", "kw1,kw2", """<meta name="keywords" content="kw1,kw2">"""
        ),
        (
            "meta_author", "My Author", """<meta name="author" content="My Author">"""
        ),
        (
            "meta_viewport", "width=device-width, initial-scale=1.5", """<meta name="viewport" content="width=device-width, initial-scale=1.5">"""
        ),
        (
            "meta_refresh", "30", """<meta http-equiv="refresh" content="30">"""
        ),
        (
        "meta_icon",
            "https://www.wikipedia.org/static/favicon/wikipedia.ico",
            """<link rel="icon" href="https://www.wikipedia.org/static/favicon/wikipedia.ico">""",
        ),
        (
            "meta_apple_touch_icon",
            "https://www.wikipedia.org/static/apple-touch/wikipedia.png",
            """<link rel="apple-touch-icon" href="https://www.wikipedia.org/static/apple-touch/wikipedia.png">""",
        ),
        (
            "raw_css", ["body { background-color: red; }"], """body { background-color: red; }"""
        ),
    ],
)
def test_custom_page_parameters(key, value, expected):
    html = _render_page(**{key: value})
    assert expected in html


def test_favicon():
    html = _render_page(favicon=STATIC_PATH / "icons" / "icon-16x16.png")
    assert """<link rel="icon" href="data:image/png;""" in html


@pytest.mark.skipif(not PANEL_DESIGN_HOOKS, reason='Requires Panel shared base template')
def test_custom_legacy_page_template():
    html = _render_page(
        template=_env.get_template('base.html'),
        favicon='https://example.com/favicon.ico',
        meta_apple_touch_icon='https://example.com/apple-touch.png',
    )
    assert '<link rel="icon" href="https://example.com/favicon.ico">' in html
    assert '<link rel="apple-touch-icon" href="https://example.com/apple-touch.png">' in html
    assert 'data-theme-managed="true"' in html
    assert f'<link rel="stylesheet" href="{CDN_DIST}bundled/theme/default.css">' not in html


def test_logo():
    page = pmui.Page(logo=STATIC_PATH / "logo_horizontal_light_theme.png")
    model = page.get_root()
    assert model.data.logo.startswith("data:image/png;")


def test_page_defaults_to_stretch_width():
    assert pmui.Page().sizing_mode == "stretch_width"


@pytest.mark.parametrize("kwargs", [{"width": 500}, {"sizing_mode": "fixed"}, {"max_width": 800}])
def test_page_explicit_width_keeps_sizing(kwargs):
    assert pmui.Page(**kwargs).sizing_mode != "stretch_width"


def test_page_app_bar_width_deprecated_alias():
    with pytest.warns(DeprecationWarning, match="app_bar_width"):
        page = pmui.Page(app_bar_width=900)
    assert page.header_width == 900
    with pytest.warns(DeprecationWarning, match="app_bar_width"):
        page.app_bar_width = 1200
    assert page.header_width == 1200
    assert not hasattr(page.get_root().data, "app_bar_width")


def test_page_header_width_syncs_to_app_bar_width(recwarn):
    page = pmui.Page(header_width=900)
    assert page.app_bar_width == 900
    page.header_width = 1200
    assert page.app_bar_width == 1200
    assert not [w for w in recwarn if issubclass(w.category, DeprecationWarning)]


def test_page_header_width_wins_over_app_bar_width():
    with pytest.warns(DeprecationWarning, match="app_bar_width"):
        page = pmui.Page(app_bar_width=900, header_width=1200)
    assert page.header_width == page.app_bar_width == 1200


def _document(served: bool) -> Document:
    doc = Document()
    if served:
        context = SimpleNamespace(server_context=object())
        doc._session_context = lambda: context
    return doc


@pytest.mark.parametrize(
    ("site_url", "served", "expected"),
    [
        ("/", False, ""),
        ("/", True, "/"),
        ("https://example.com", False, "https://example.com"),
        ("/app", False, "/app"),
        ("https://example.com", True, "https://example.com"),
    ],
    ids=["default-embedded", "default-served", "explicit-embedded", "relative-embedded", "explicit-served"],
)
def test_page_site_url_links_default_only_when_served(site_url, served, expected):
    """The default '/' points at whatever embeds the page (notebook, exported
    file) unless a Panel server serves it, so it is dropped there; explicit
    URLs are always kept."""
    page = pmui.Page(title="Atlas", site_url=site_url)
    doc = _document(served)
    root = page.get_root(doc)

    assert root.data.site_url == expected
    assert page.site_url == site_url
    assert not doc.session_callbacks


def test_page_busy_follows_state():
    page = pmui.Page()
    with edit_readonly(state):
        state.busy = True
    assert page.busy
    with edit_readonly(state):
        state.busy = False
    assert not page.busy


def _busy_watchers():
    return state.param.watchers.get('busy', {}).get('value', [])


def test_page_stops_following_busy_after_cleanup():
    page = pmui.Page()
    watcher = page._busy_watchers[0]
    assert watcher in _busy_watchers()
    root = page.get_root(Document())
    page._cleanup(root)
    assert watcher not in _busy_watchers()
    assert not page._busy_watchers
    with edit_readonly(state):
        state.busy = True
    try:
        assert not page.busy
        page.get_root(Document())
        assert page.busy
        assert page._busy_watchers[0] in _busy_watchers()
    finally:
        with edit_readonly(state):
            state.busy = False
    assert not page.busy


def test_page_does_not_leak_through_state_busy():
    gc.collect()
    n_watchers = len(state.param.watchers.get('busy', {}).get('value', []))
    refs = []
    for _ in range(5):
        page = pmui.Page()
        refs.append(weakref.ref(page))
        del page
    gc.collect()
    assert all(ref() is None for ref in refs)
    assert len(state.param.watchers.get('busy', {}).get('value', [])) == n_watchers


def test_page_header_color_and_rail_defaults():
    page = pmui.Page()
    assert page.header_color == "primary"
    assert page.rail == []
    assert page.rail_open is True
    assert page.rail_collapse_button is True
    assert page.rail_width == 80


def test_page_header_color_rejects_unknown_value():
    with pytest.raises(ValueError):
        pmui.Page(header_color="secondary")


def test_page_pending_scope_and_slots(document, comm):
    """A scoped swap is independent of the whole-page loading overlay."""
    nav = pmui.Button(label="Tables")
    retry = pmui.Button(label="Retry")
    page = pmui.Page(main_sidebar=[nav], pending_slow=[retry])
    model = page.get_root(document, comm=comm)
    assert model.data.pending is None
    assert model.data.pending_delay == 300
    assert model.data.pending_slow_delay == 15000
    assert model.data.main_sidebar == [nav._models[model.id][0]]
    assert model.data.pending_slow == [retry._models[model.id][0]]

    with page.param.update(pending="main"):
        with page.param.update(loading=True):
            assert model.data.pending == "main"
        assert model.data.pending == "main"
        page.pending = "section"
        assert model.data.pending == "section"
    assert model.data.pending is None


@pytest.mark.parametrize("delay", ["pending_delay", "pending_slow_delay"])
def test_page_pending_rejects_negative_delay(delay):
    with pytest.raises(ValueError, match=delay):
        pmui.Page(**{delay: -1})


def test_page_rail_children_synced(document, comm):
    nav = pmui.MenuList(items=[{"label": "Home", "icon": "home"}])
    page = pmui.Page(rail=[nav], rail_width=96, header_color="paper")
    model = page.get_root(document, comm=comm)
    assert model.data.rail == [nav._models[model.ref["id"]][0]]
    assert model.data.rail_width == 96
    assert model.data.header_color == "paper"
    assert model.data.sidebar == []

    page.rail = []
    assert model.data.rail == []


def test_page_rail_open_synced_both_ways(document, comm):
    page = pmui.Page(rail=[pmui.NavigationRail(items=["Home"])], rail_open=False)
    model = page.get_root(document, comm=comm)
    assert model.data.rail_open is False

    page.rail_open = True
    assert model.data.rail_open is True

    model.data.rail_open = False
    assert page.rail_open is False
    assert page.sidebar_open is True


def test_apple_touch_icon():
    html = _render_page(apple_touch_icon=STATIC_PATH / "icons" / "icon-16x16.png")
    assert """<link rel="apple-touch-icon" href="data:image/png;""" in html

    html_override = _render_page(
        apple_touch_icon="https://example.com/page-touch.png",
        meta_apple_touch_icon="https://example.com/meta-touch.png",
    )
    assert '<link rel="apple-touch-icon" href="https://example.com/page-touch.png">' in html_override


def test_favicon_and_apple_touch_icon_synced(document, comm):
    icon_path = STATIC_PATH / "icons" / "icon-16x16.png"
    page = pmui.Page(favicon=icon_path, apple_touch_icon="https://example.com/touch.png")
    model = page.get_root(document, comm=comm)
    assert model.data.favicon.startswith("data:image/png;")
    assert model.data.apple_touch_icon == "https://example.com/touch.png"

    page.favicon = "https://example.com/new.ico"
    assert model.data.favicon == "https://example.com/new.ico"

    page.apple_touch_icon = icon_path
    assert model.data.apple_touch_icon.startswith("data:image/png;")

    page.favicon = None
    page.apple_touch_icon = None
    assert model.data.favicon is None
    assert model.data.apple_touch_icon is None


def test_page_leave_confirmation_synced(document, comm):
    page = pmui.Page()
    assert page.leave_confirmation is False
    model = page.get_root(document, comm=comm)
    assert model.data.leave_confirmation is False

    page.leave_confirmation = True
    assert model.data.leave_confirmation is True

    page.leave_confirmation = False
    assert model.data.leave_confirmation is False


def test_page_breakpoint_readonly_and_watchable(document, comm):
    page = pmui.Page()
    assert page.breakpoint is None
    with pytest.raises(TypeError):
        page.breakpoint = "md"

    seen = []
    page.param.watch(lambda event: seen.append(event.new), "breakpoint")
    model = page.get_root(document, comm=comm)
    assert model.data.breakpoint is None

    page._process_events({"breakpoint": "lg"})
    assert page.breakpoint == "lg"
    assert seen == ["lg"]

    page._process_events({"breakpoint": "xs"})
    assert page.breakpoint == "xs"
    assert seen == ["lg", "xs"]


@pytest.mark.parametrize("icon_param", ["favicon", "apple_touch_icon", "logo"])
def test_page_icons_not_writable_from_client(document, comm, icon_param, tmp_path):
    icon_path = tmp_path / "secret.png"
    icon_path.write_bytes((STATIC_PATH / "icons" / "icon-16x16.png").read_bytes())
    page = pmui.Page(**{icon_param: "https://example.com/icon.png"})
    model = page.get_root(document, comm=comm)

    page._process_events({icon_param: str(icon_path)})

    assert getattr(page, icon_param) == "https://example.com/icon.png"
    assert getattr(model.data, icon_param) == "https://example.com/icon.png"


def test_page_cleared_icons_fall_back_to_meta(document, comm):
    page = pmui.Page(
        meta_icon="https://example.com/meta.ico",
        meta_apple_touch_icon="https://example.com/meta-touch.png",
    )
    model = page.get_root(document, comm=comm)
    assert model.data.favicon == "https://example.com/meta.ico"
    assert model.data.apple_touch_icon == "https://example.com/meta-touch.png"

    page.param.update(favicon="https://example.com/new.ico", apple_touch_icon="https://example.com/touch.png")
    assert model.data.favicon == "https://example.com/new.ico"
    assert model.data.apple_touch_icon == "https://example.com/touch.png"

    page.param.update(favicon=None, apple_touch_icon=None)
    assert model.data.favicon == "https://example.com/meta.ico"
    assert model.data.apple_touch_icon == "https://example.com/meta-touch.png"

    page.meta = Meta(icon="https://example.com/other.ico")
    assert model.data.favicon == "https://example.com/other.ico"
    assert model.data.apple_touch_icon is None
