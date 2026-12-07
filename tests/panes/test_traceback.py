import pytest
from panel.theme.base import Design

from panel_material_ui import Traceback
from panel_material_ui.theme import MaterialDesign


def _raise(exc):
    try:
        raise exc
    except BaseException as e:
        return e


def test_traceback_from_exception():
    tb = Traceback(_raise(ValueError("bad value")))
    assert tb._title == "ValueError: bad value"
    assert tb._summary == ""
    assert tb._traceback.startswith("Traceback (most recent call last):")
    assert tb._traceback.endswith("ValueError: bad value")


def test_traceback_title_moves_exception_line_to_summary():
    tb = Traceback(_raise(ValueError("bad value")), title="Stage 'Fit model' failed")
    assert tb._title == "Stage 'Fit model' failed"
    assert tb._summary == "ValueError: bad value"


def test_traceback_title_equal_to_exception_line_has_no_summary():
    tb = Traceback(_raise(ValueError("bad")), title="ValueError: bad")
    assert tb._summary == ""


def test_traceback_exception_without_message():
    tb = Traceback(_raise(KeyboardInterrupt()))
    assert tb._title == "KeyboardInterrupt"


def test_traceback_unraised_exception_has_no_traceback():
    tb = Traceback(ValueError("bad"))
    assert tb._title == "ValueError: bad"
    assert tb._traceback == ""


def test_traceback_from_string():
    text = (
        "Traceback (most recent call last):\n"
        '  File "app.py", line 3, in <module>\n'
        "    raise ValueError('bad value')\n"
        "ValueError: bad value\n"
    )
    tb = Traceback(text)
    assert tb._title == "ValueError: bad value"
    assert tb._traceback == text.rstrip()


def test_traceback_parameter_overrides_object():
    tb = Traceback(_raise(ValueError("bad")), traceback="custom trace")
    assert tb._title == "ValueError: bad"
    assert tb._traceback == "custom trace"


def test_traceback_parameters_without_object():
    tb = Traceback(title="Failed", message="Try again", traceback="Traceback\nKeyError: 'a'")
    assert tb._title == "Failed"
    assert tb._summary == "KeyError: 'a'"
    assert tb.message == "Try again"


def test_traceback_message_only():
    tb = Traceback(message="Something went wrong")
    assert tb._title == ""
    assert tb._traceback == ""


def test_traceback_strips_ansi_codes():
    tb = Traceback("Traceback\n\x1b[31mValueError: \x1b[1mbad\x1b[0m")
    assert tb._title == "ValueError: bad"
    assert "\x1b" not in tb._traceback


def test_traceback_updates_on_object_change():
    tb = Traceback(_raise(ValueError("a")))
    tb.object = _raise(KeyError("b"))
    assert tb._title == "KeyError: 'b'"
    tb.title = "Custom"
    assert tb._title == "Custom"
    assert tb._summary == "KeyError: 'b'"


def test_traceback_stretches_width_by_default():
    assert Traceback("x").sizing_mode == "stretch_width"
    assert Traceback("x", width=300).sizing_mode is None
    assert Traceback("x", sizing_mode="fixed").sizing_mode == "fixed"


def test_traceback_model_does_not_serialize_exception(document, comm):
    tb = Traceback(_raise(ValueError("bad")), title="Failed")
    model = tb.get_root(document, comm=comm)
    assert model.data._title == "Failed"
    assert model.data._summary == "ValueError: bad"
    assert "object" not in model.data.properties_with_values()


@pytest.mark.skipif(not hasattr(Design, "component_roles"), reason="Panel has no design roles")
def test_material_design_traceback_role():
    assert MaterialDesign.resolve_role("traceback") is Traceback
    assert Design.resolve_role("traceback") is not Traceback
