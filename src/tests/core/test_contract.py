import json

import pytest

from geralt.core.contract import (
    find_geralt_snapshots,
    read_geralt_snapshot,
    validate_geralt_snapshot,
)


def test_valid_snapshot_passes(make_snapshot):
    document = make_snapshot()
    assert validate_geralt_snapshot(document) is document


@pytest.mark.parametrize("overrides", [{"kind": "room"}, {"schema_version": 1}])
def test_rejects_wrong_kind_or_version(make_snapshot, overrides):
    with pytest.raises(ValueError):
        validate_geralt_snapshot(make_snapshot(**overrides))


def test_rejects_nan_value(make_snapshot, make_point):
    document = make_snapshot(points=[make_point(0, soil_moisture=float("nan"))])
    with pytest.raises(ValueError):
        validate_geralt_snapshot(document)


def test_rejects_mood_out_of_range(make_snapshot, make_point):
    with pytest.raises(ValueError):
        validate_geralt_snapshot(make_snapshot(points=[make_point(0, mood=101)]))
    document = make_snapshot()
    document["state"]["mood"] = -1
    with pytest.raises(ValueError):
        validate_geralt_snapshot(document)


def test_rejects_unsorted_points(make_snapshot, make_point):
    document = make_snapshot(points=[make_point(2), make_point(0)])
    with pytest.raises(ValueError):
        validate_geralt_snapshot(document)


def test_rejects_too_many_points(make_snapshot, make_point):
    document = make_snapshot(points=[make_point(2 * i) for i in range(721)])
    with pytest.raises(ValueError):
        validate_geralt_snapshot(document)


def test_rejects_unknown_event_kind_and_toggle(make_snapshot):
    document = make_snapshot()
    document["events"][0]["kind"] = "party"
    with pytest.raises(ValueError):
        validate_geralt_snapshot(document)
    document = make_snapshot()
    document["toggles"]["disco"] = True
    with pytest.raises(ValueError):
        validate_geralt_snapshot(document)


def test_extra_keys_allowed(make_snapshot):
    assert validate_geralt_snapshot(make_snapshot(foo="bar"))["foo"] == "bar"


def test_read_rejects_oversized_file(tmp_path):
    path = tmp_path / "latest.json"
    path.write_bytes(b" " * (8 * 1024 * 1024 + 1))
    with pytest.raises(ValueError):
        read_geralt_snapshot(path)


def test_read_valid_file(tmp_path, make_snapshot):
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(make_snapshot()), encoding="utf-8")
    assert read_geralt_snapshot(path)["kind"] == "geralt"


def test_find_geralt_snapshots_filters_kind(tmp_path, make_snapshot):
    for folder, content in {
        "a": json.dumps(make_snapshot()),
        "b": json.dumps(make_snapshot(kind="room")),
        "c": "{not json",
    }.items():
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "latest.json").write_text(content, encoding="utf-8")
    assert find_geralt_snapshots(tmp_path) == [tmp_path / "a" / "latest.json"]


def test_find_geralt_snapshots_missing_dir(tmp_path):
    assert find_geralt_snapshots(tmp_path / "nope") == []
