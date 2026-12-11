import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from panel_material_ui import Page
from panel_material_ui.widgets import RadioBoxGroup
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.mark.parametrize('color', ["primary", "secondary", "error", "info", "success", "warning"])
def test_radio_box_group_color(page, color):
    widget = RadioBoxGroup(label='RadioBoxGroup test', options=["Option 1", "Option 2", "Option 3"], color=color)
    serve_component(page, widget)

    expect(page.locator(".radio-box-group")).to_have_count(1)
    expect(page.locator(f".MuiRadio-color{color.capitalize()}")).to_have_count(len(widget.options))


@pytest.mark.parametrize('inline', [True, False])
def test_radio_box_group_orientation(page, inline):
    widget = RadioBoxGroup(label='RadioBoxGroup test', options=["Option 1", "Option 2", "Option 3"], inline=inline)
    serve_component(page, widget)

    expect(page.locator(".radio-box-group")).to_have_count(1)
    if inline:
        rbg_orient = page.locator(".MuiRadioGroup-row")
        expect(rbg_orient).to_have_count(1)


def test_radio_box_group_card_variant_selection_and_keyboard(page):
    widget = RadioBoxGroup(
        label="Start from",
        options={"Blank": "blank", "Sales": "sales", "Locked": "locked", "Report": "report"},
        descriptions={
            "Blank": "An empty canvas",
            "sales": "Revenue KPIs and trend",
            "Locked": "Unavailable option",
            "Report": "Narrative summary",
        },
        icons={"Blank": "add", "Sales": "dashboard", "Locked": "lock", "Report": "article"},
        disabled_options=["locked"],
        value="blank",
        variant="card",
    )
    serve_component(page, widget)

    group = page.get_by_role("radiogroup", name="Start from")
    expect(group).to_be_visible()

    cards = group.get_by_role("radio")
    expect(cards).to_have_count(4)
    expect(cards.nth(0)).to_have_attribute("aria-checked", "true")
    expect(cards.nth(0)).to_have_attribute("tabindex", "0")
    expect(cards.nth(1)).to_have_attribute("tabindex", "-1")
    expect(cards.nth(2)).to_have_attribute("aria-disabled", "true")
    expect(cards.nth(0)).to_contain_text("Blank")
    expect(cards.nth(0)).to_contain_text("An empty canvas")
    expect(cards.nth(1)).to_contain_text("Revenue KPIs and trend")

    # Click selects and updates Python dict value
    cards.nth(1).click()
    wait_until(lambda: widget.value == "sales", page)
    expect(cards.nth(1)).to_have_attribute("aria-checked", "true")
    expect(cards.nth(0)).to_have_attribute("aria-checked", "false")

    # Clicking disabled card does not change value: the next change seen is the ArrowDown below
    seen = []
    widget.param.watch(lambda event: seen.append(event.new), "value")
    cards.nth(2).click(force=True)
    expect(cards.nth(1)).to_have_attribute("aria-checked", "true")

    # ArrowDown skips disabled card (index 2) to index 3 ("report")
    cards.nth(1).press("ArrowDown")
    wait_until(lambda: widget.value == "report", page)
    assert seen == ["report"]
    expect(cards.nth(3)).to_have_attribute("aria-checked", "true")

    # ArrowDown wraps around to index 0 ("blank")
    cards.nth(3).press("ArrowDown")
    wait_until(lambda: widget.value == "blank", page)
    expect(cards.nth(0)).to_have_attribute("aria-checked", "true")

    # End jumps to last enabled ("report"), Home jumps to first enabled ("blank")
    cards.nth(0).press("End")
    wait_until(lambda: widget.value == "report", page)
    cards.nth(3).press("Home")
    wait_until(lambda: widget.value == "blank", page)


def test_radio_box_group_standard_with_descriptions_and_icons(page):
    widget = RadioBoxGroup(
        label="Plan",
        options=["Starter", "Pro"],
        descriptions=["Free forever", "Team features"],
        icons=["star_border", "star"],
        value="Starter",
    )
    serve_component(page, widget)

    expect(page.locator(".MuiRadio-root")).to_have_count(2)
    expect(page.get_by_text("Free forever")).to_be_visible()
    expect(page.get_by_text("Team features")).to_be_visible()

    page.get_by_text("Team features").click()
    wait_until(lambda: widget.value == "Pro", page)


def test_radio_box_group_card_dark_theme(page):
    widget = RadioBoxGroup(
        label="Theme card",
        options=["Alpha", "Beta"],
        descriptions=["First", "Second"],
        icons=["bolt", "tune"],
        value="Alpha",
        variant="card",
    )
    app = Page(main=[widget], dark_theme=True)
    serve_component(page, app)

    card = page.locator(".pmui-choice-card.Mui-selected")
    expect(card).to_have_count(1)
    bg = card.evaluate("el => getComputedStyle(el).backgroundColor")
    assert bg != "rgba(0, 0, 0, 0)"

    # The label uses the dark palette's light text colour
    color = card.locator(".MuiTypography-root").first.evaluate("el => getComputedStyle(el).color")
    channels = [int(float(c)) for c in color[color.index("(") + 1:color.index(")")].split(",")[:3]]
    assert sum(channels) / 3 > 192
