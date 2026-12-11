import pytest

from panel_material_ui import Reveal


def test_reveal_defaults():
    reveal = Reveal()
    assert reveal.color == "primary"
    assert reveal.duration == 2200
    assert reveal.settled is False
    assert reveal.settle_timeout == 3000
    assert reveal.sticky_class == ""
    assert reveal.width == 0
    assert reveal.height == 0
    assert reveal.margin == 0


def test_reveal_scroll_to_sends_message():
    reveal = Reveal()
    sent = []
    reveal._send_msg = sent.append
    reveal.scroll_to("late")
    assert sent == [{"css_class": "late", "highlight": True, "focus": False, "block": "center"}]


def test_reveal_scroll_to_options():
    reveal = Reveal()
    sent = []
    reveal._send_msg = sent.append
    reveal.scroll_to("late", highlight=False, focus=True, block="start")
    assert sent == [{"css_class": "late", "highlight": False, "focus": True, "block": "start"}]


def test_reveal_scroll_to_settled_and_sticky():
    reveal = Reveal()
    sent = []
    reveal._send_msg = sent.append
    reveal.scroll_to("tile", settled=True)
    assert sent == [{
        "css_class": "tile",
        "highlight": True,
        "focus": False,
        "block": "center",
        "settled": True,
        "timeout": 3000,
    }]

    sent.clear()
    reveal.scroll_to("tile", highlight=False, block="nearest", settled=True, settle_timeout=1500, sticky_class="bar")
    assert sent == [{
        "css_class": "tile",
        "highlight": False,
        "focus": False,
        "block": "nearest",
        "settled": True,
        "timeout": 1500,
        "sticky_class": "bar",
    }]


def test_reveal_instance_settled_defaults_and_overrides():
    reveal = Reveal(settled=True, settle_timeout=2000, sticky_class="sticky-bar")
    sent = []
    reveal._send_msg = sent.append
    reveal.scroll_to("tile")
    assert sent == [{
        "css_class": "tile",
        "highlight": True,
        "focus": False,
        "block": "center",
        "settled": True,
        "timeout": 2000,
        "sticky_class": "sticky-bar",
    }]

    sent.clear()
    reveal.scroll_to("tile", settled=False, sticky_class="")
    assert sent == [{
        "css_class": "tile",
        "highlight": True,
        "focus": False,
        "block": "center",
    }]


def test_reveal_color_validated():
    with pytest.raises(ValueError):
        Reveal(color="rainbow")


def test_reveal_renders(document, comm):
    model = Reveal(color="error").get_root(document, comm=comm)
    assert model.data.color == "error"
