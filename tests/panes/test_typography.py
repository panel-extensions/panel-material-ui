import pandas as pd
import pytest

from panel_material_ui.pane import Table, Typography


@pytest.mark.parametrize("use_comm", [True, False])
def test_typography_ignores_rendered_html_coming_back_from_the_model(document, comm, use_comm):
    typography = Typography("General", variant="h5")
    model = typography.get_root(document, comm=comm if use_comm else None)

    # The model holds the rendered HTML; taking it back would render it again, escaped.
    model.data.object = "&lt;p&gt;Theme&lt;/p&gt;\n"

    assert typography.object == "General"
    typography.object = "Assets"
    assert model.data.object == "&lt;p&gt;Assets&lt;/p&gt;\n"


def test_table_keeps_its_data_frame_when_rendered_rows_come_back_from_the_model(document, comm):
    df = pd.DataFrame({"a": [1, 2]})
    table = Table(df)
    model = table.get_root(document, comm=comm)

    model.data.object = [{"a": 1}]

    assert table.object is df
