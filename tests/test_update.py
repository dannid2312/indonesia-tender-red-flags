import json

import pandas as pd
import pytest

import download
import export_app_data
import flags
import update

OLD = {"2023": {"etag": "a", "modified": "Mon, 03 Aug 2026 02:51:24 GMT"}}
NEW = {"2023": {"etag": "b", "modified": "Thu, 03 Sep 2026 02:51:24 GMT"}}


@pytest.fixture
def pipeline(monkeypatch, tmp_path):
    """Replace the slow steps, and record which ones ran."""
    ran = []
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"contracts": 100, "files": OLD}))
    monkeypatch.setattr(update, "SOURCE", source)
    monkeypatch.setattr(flags, "OUT", tmp_path / "flagged.parquet")
    monkeypatch.setattr(download, "download", lambda versions: ran.append("download"))
    monkeypatch.setattr(update.parse, "main", lambda: ran.append("parse"))
    monkeypatch.setattr(update.validate, "main", lambda: ran.append("validate"))
    monkeypatch.setattr(update.sensitivity, "main", lambda: ran.append("sensitivity"))
    monkeypatch.setattr(export_app_data, "main", lambda: ran.append("export"))
    monkeypatch.setattr("sys.argv", ["update.py"])

    def run(versions, contracts=100):
        table = pd.DataFrame({"ocid": range(contracts)})
        monkeypatch.setattr(download, "published_versions", lambda: versions)
        monkeypatch.setattr(flags, "main", lambda: table.to_parquet(flags.OUT))
        update.main()

    run.ran = ran
    return run


def test_nothing_runs_when_the_data_is_unchanged(pipeline):
    pipeline(OLD)
    assert pipeline.ran == []


def test_new_data_rebuilds_the_app(pipeline):
    pipeline(NEW, contracts=101)
    assert pipeline.ran == ["download", "parse", "validate", "sensitivity", "export"]


def test_a_large_loss_of_data_is_not_published(pipeline):
    with pytest.raises(SystemExit):
        pipeline(NEW, contracts=50)
    assert "export" not in pipeline.ran
