from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.download

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def app(monkeypatch):
    def offline(*args, **kwargs):
        raise OSError("no network in tests")

    monkeypatch.setattr(src.download, "published_version", offline)
    return AppTest.from_file(APP, default_timeout=60).run()


def test_app_opens_without_the_source(app):
    assert not app.exception
    assert app.metric[0].label == "Contracts checked"


def test_filters_and_search(app):
    before = app.metric[0].value
    app.sidebar.selectbox[0].set_value("Goods").run()
    app.text_input[0].set_value("jembatan").run()
    app.multiselect[0].set_value(["fast_award", "low_price"]).run()
    assert not app.exception
    assert app.metric[0].value != before


def test_no_match_shows_a_message(app):
    app.text_input[0].set_value("zzzz no such contract").run()
    assert not app.exception
    assert any("No contracts match" in item.value for item in app.info)
