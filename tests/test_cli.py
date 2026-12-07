import json

import pytest

from siteaudit.cli import main


def test_audit_writes_both_reports(good_site, tmp_path, capsys):
    assert main(["audit", str(good_site), "--out", str(tmp_path / "o")]) == 0
    assert (tmp_path / "o" / "report.html").exists() and (tmp_path / "o" / "report.json").exists()
    out = capsys.readouterr().out
    assert "Overall score: 100/100 (grade A)" in out


def test_format_json_only(good_site, tmp_path):
    main(["audit", str(good_site), "--out", str(tmp_path), "--format", "json", "--quiet"])
    assert (tmp_path / "report.json").exists() and not (tmp_path / "report.html").exists()


def test_quiet_prints_nothing(good_site, tmp_path, capsys):
    main(["audit", str(good_site), "--out", str(tmp_path), "--quiet"])
    assert capsys.readouterr().out == ""


def test_fail_under_exit_code(bad_site, tmp_path):
    assert main(["audit", str(bad_site), "--out", str(tmp_path), "--quiet", "--fail-under", "95"]) == 1
    assert main(["audit", str(bad_site), "--out", str(tmp_path), "--quiet", "--fail-under", "10"]) == 0


def test_missing_target_exit_2(tmp_path, capsys):
    assert main(["audit", str(tmp_path / "nope"), "--out", str(tmp_path / "o")]) == 2
    assert "error:" in capsys.readouterr().err


def test_empty_folder_exit_2(tmp_path, capsys):
    (tmp_path / "e").mkdir()
    assert main(["audit", str(tmp_path / "e"), "--out", str(tmp_path / "o")]) == 2


def test_url_target(good_site, served, tmp_path, capsys):
    assert main(["audit", served(good_site), "--out", str(tmp_path)]) == 0
    assert "2 page(s)" in capsys.readouterr().out


def test_rules_command(capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    assert "A02" in out and "S01" in out and "P03" in out and "M03" in out


def test_rules_category_filter(capsys):
    main(["rules", "--category", "seo"])
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines and all(" seo " in l for l in lines)


def test_no_subcommand_errors():
    with pytest.raises(SystemExit):
        main([])


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0 and "siteaudit" in capsys.readouterr().out


def test_json_output_roundtrip(sample_site, tmp_path):
    main(["audit", str(sample_site), "--out", str(tmp_path), "--quiet"])
    d = json.loads((tmp_path / "report.json").read_text())
    assert d["mode"] == "folder" and len(d["pages"]) == 2
