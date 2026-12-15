import panel as pn
import pytest

from panel_material_ui.widgets import CircularProgress, LinearProgress


def test_linear_progress_without_value_is_indeterminate():
    assert LinearProgress().variant == "indeterminate"


def test_linear_progress_with_value_is_determinate():
    assert LinearProgress(value=5).variant == "determinate"


@pytest.mark.parametrize("empty", [-1, None])
def test_linear_progress_variant_follows_value(empty):
    progress = LinearProgress()
    progress.value = 5
    assert progress.variant == "determinate"
    progress.value = empty
    assert progress.variant == "indeterminate"
    progress.value = 0
    assert progress.variant == "determinate"


def test_linear_progress_explicit_determinate_follows_value():
    progress = LinearProgress(value=-1, variant="determinate")
    assert progress.variant == "indeterminate"
    progress.value = 10
    assert progress.variant == "determinate"


@pytest.mark.parametrize("variant", ["indeterminate", "buffer", "query"])
def test_linear_progress_explicit_variant_is_kept(variant):
    progress = LinearProgress(variant=variant)
    progress.value = 10
    assert progress.variant == variant
    progress.value = -1
    assert progress.variant == variant


def test_linear_progress_variant_set_after_init_is_kept():
    progress = LinearProgress(value=10)
    progress.variant = "buffer"
    progress.value = -1
    assert progress.variant == "buffer"
    progress.variant = "determinate"
    progress.value = 20
    assert progress.variant == "determinate"


def test_tqdm_progress_is_determinate():
    tqdm = pn.widgets.Tqdm(progress=LinearProgress(active=False))
    assert tqdm.progress.variant == "determinate"
    tqdm.max = 3
    for i in range(1, 4):
        tqdm.value = i
        assert tqdm.progress.variant == "determinate"
    assert (tqdm.progress.value, tqdm.progress.max) == (3, 3)


def test_circular_progress_default_is_indeterminate():
    assert CircularProgress().variant == "indeterminate"


def test_circular_progress_variant_follows_value():
    progress = CircularProgress(value=True)
    assert progress.variant == "indeterminate"
    progress.value = 40
    assert progress.variant == "determinate"
    progress.value = False
    assert progress.variant == "indeterminate"
    assert CircularProgress(value=60).variant == "determinate"


@pytest.mark.parametrize("variant", ["determinate", "indeterminate"])
def test_circular_progress_explicit_variant_is_kept(variant):
    progress = CircularProgress(value=42, variant=variant)
    progress.value = True
    assert progress.variant == variant
    progress.value = 10
    assert progress.variant == variant


@pytest.mark.parametrize("widget", [LinearProgress, CircularProgress])
@pytest.mark.parametrize("order", ["value_first", "variant_first"])
def test_explicit_variant_in_batch_is_kept(widget, order):
    progress = widget(value=10)
    variant = "buffer" if widget is LinearProgress else "indeterminate"
    updates = [("value", 20), ("variant", variant)]
    if order == "variant_first":
        updates.reverse()
    progress.param.update(dict(updates))
    assert progress.variant == variant


@pytest.mark.parametrize("widget", [LinearProgress, CircularProgress])
def test_assigning_current_variant_pins_it(widget):
    progress = widget()
    progress.variant = "indeterminate"
    progress.value = 50
    assert progress.variant == "indeterminate"


@pytest.mark.parametrize("widget", [LinearProgress, CircularProgress])
def test_variant_bound_to_widget_follows_widget(widget):
    options = ["buffer", "query"] if widget is LinearProgress else ["indeterminate", "determinate"]
    select = pn.widgets.Select(options=options)
    progress = widget(value=20, variant=select.param.value)
    assert progress.variant == options[0]
    select.value = options[1]
    assert progress.variant == options[1]
    progress.value = 30
    assert progress.variant == options[1]
    select.value = options[0]
    assert progress.variant == options[0]


@pytest.mark.parametrize("old, new, variant", [
    (1, True, "indeterminate"), (True, 1, "determinate"),
    (0, False, "indeterminate"), (False, 0, "determinate"),
])
def test_circular_progress_bool_and_number_switch_variant(document, comm, old, new, variant):
    progress = CircularProgress(value=old)
    model = progress.get_root(document, comm=comm)
    progress.value = new
    assert progress.variant == variant
    assert model.data.variant == variant
    assert model.data.value == new
    assert model.data._boolean_value is isinstance(new, bool)


def test_circular_progress_default_to_zero_is_determinate():
    progress = CircularProgress()
    progress.value = 0
    assert progress.variant == "determinate"


def test_linear_progress_fraction_below_zero_is_determinate():
    progress = LinearProgress(value=10)
    progress.value = -0.5
    assert progress.variant == "determinate"
    assert LinearProgress(value=-0.5).variant == "determinate"


def test_clone_keeps_explicit_variant():
    progress = CircularProgress(value=60, variant="indeterminate")
    assert progress.clone().variant == "indeterminate"
    assert progress.clone(variant="determinate").variant == "determinate"


def test_clone_keeps_derived_variant_automatic():
    clone = LinearProgress().clone()
    clone.value = 50
    assert clone.variant == "determinate"
    clone = LinearProgress(value=20).clone()
    clone.value = -1
    assert clone.variant == "indeterminate"


@pytest.mark.parametrize("widget", [LinearProgress, CircularProgress])
def test_triggered_variant_does_not_pin_it(widget):
    progress = widget()
    progress.param.trigger("variant")
    progress.value = 50
    assert progress.variant == "determinate"


def test_triggered_value_keeps_idle_circular_progress():
    progress = CircularProgress()
    progress.param.trigger("value")
    assert progress.variant == "indeterminate"


@pytest.mark.parametrize("widget", [LinearProgress, CircularProgress])
def test_clone_keeps_zero_value_determinate(widget):
    clone = widget(value=0).clone()
    assert (clone.value, clone.variant) == (0, "determinate")


def test_clone_of_zero_value_circular_progress_stays_automatic():
    clone = CircularProgress(value=0).clone()
    clone.value = True
    assert clone.variant == "indeterminate"
    assert CircularProgress(value=0).clone(value=True).variant == "indeterminate"


def test_clone_of_idle_circular_progress_stays_idle():
    assert CircularProgress().clone().variant == "indeterminate"
