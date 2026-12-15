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
