import pytest

pytest.importorskip("playwright")

from panel.pane import Markdown
from panel.tests.util import serve_component
from panel.theme.base import Design
from playwright.sync_api import expect

from panel_material_ui.chat import ChatFeed, ChatMessage

pytestmark = pytest.mark.ui

ROLES = hasattr(Design, "component_roles")


def test_chat_message_with_renderers(page):
    message = ChatMessage("rendered text", renderers=[lambda value: Markdown(f"**{value}**")])
    serve_component(page, message)

    expect(page.locator("strong", has_text="rendered text")).to_be_visible()


@pytest.mark.parametrize("callback_exception", ["summary", "verbose"])
def test_chat_feed_callback_exception(page, callback_exception):
    def callback(contents, user, instance):
        raise KeyError("prices")

    feed = ChatFeed(callback=callback, callback_exception=callback_exception)
    serve_component(page, feed)
    feed.send("Summarise", respond=True)

    if not ROLES:
        expect(page.locator(".alert")).to_contain_text("KeyError")
        return
    alert = page.locator(".MuiAlert-root")
    expect(alert).to_contain_text("KeyError")
    details = page.get_by_role("button", name="Details")
    if callback_exception == "verbose":
        expect(page.locator(".MuiAlertTitle-root")).to_have_text("KeyError: 'prices'")
        details.click()
        expect(page.locator(".traceback-content")).to_contain_text("Traceback (most recent call last)")
    else:
        expect(details).to_have_count(0)
