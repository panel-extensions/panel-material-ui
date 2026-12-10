import pytest

from panel_material_ui.pane import Typography


@pytest.mark.parametrize("use_comm", [True, False])
def test_typography_ignores_rendered_html_coming_back_from_the_model(document, comm, use_comm):
    typography = Typography("General", variant="h5")
    model = typography.get_root(document, comm=comm if use_comm else None)

    model.data.object = "&lt;p&gt;Theme&lt;/p&gt;\n"

    assert typography.object == "General"
    typography.object = "Assets"
    assert model.data.object == "&lt;p&gt;Assets&lt;/p&gt;\n"
