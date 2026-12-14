from streamlit.testing.v1 import AppTest
import pytest


@pytest.mark.parametrize("page", range(5))
def test_pages(page):
    a = AppTest.from_file("../dashboard/app.py", default_timeout=50).run()
    a.radio[0].set_value(a.radio[0].options[page]).run()
    assert not a.exception and not a.warning and a.header[0].value == a.radio[0].value
    a.selectbox[-1].select_index(0).run()
    assert not a.exception
    a.sidebar.selectbox[0].set_value("clean-smoke").run()
    assert not a.exception


def test_missing_run(tmp_path, monkeypatch):
    a = AppTest.from_file("../dashboard/app.py", default_timeout=30)
    monkeypatch.chdir(tmp_path)
    a.run()
    assert not a.exception and a.warning
