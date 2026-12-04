import pytest

from cleanlist.__main__ import main
from cleanlist.match import dedupe
from cleanlist.store import connect, read_csv, save, summary

SAMPLE = "data/sample_contacts.csv"


def test_sample_data_summary():
    raw = read_csv(SAMPLE)
    connection = connect()
    save(connection, raw, dedupe(raw))
    stats = summary(connection)
    assert stats["raw"] == 10 and stats["unique"] == 6 and stats["merged_groups"] == 3
    assert stats["suppressed"] == 1 and stats["contactable"] == 4


def test_every_raw_record_is_linked_to_exactly_one_contact():
    raw = read_csv(SAMPLE)
    connection = connect()
    save(connection, raw, dedupe(raw))
    linked = connection.execute("SELECT COUNT(*), COUNT(DISTINCT raw_contact_id) FROM contact_sources").fetchone()
    assert linked == (10, 10)


def test_saving_twice_does_not_double_the_data():
    raw = read_csv(SAMPLE)
    connection = connect()
    for _ in range(2):
        save(connection, raw, dedupe(raw))
    assert summary(connection)["raw"] == 10


def test_csv_without_an_id_column_is_rejected(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("name,email\nAnna,anna@x.example\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_csv(bad)


def test_cli_writes_a_clean_csv(tmp_path, capsys):
    out = tmp_path / "clean.csv"
    assert main([SAMPLE, "--out", str(out)]) == 0
    assert "10 records in, 6 unique contacts out" in capsys.readouterr().out
    assert len(out.read_text(encoding="utf-8").splitlines()) == 7
