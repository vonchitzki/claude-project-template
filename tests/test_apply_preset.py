import pytest

from conftest import run
import apply_preset
import kblib
import new_doc


@pytest.mark.parametrize("preset", ["team", "sales-agent", "personal"])
def test_preset_in_empty_dir_validates_clean_and_is_idempotent(tmp_path, preset):
    root = tmp_path / preset
    done = apply_preset.apply(root, preset, workspace="acme", name="Acme (fictional)")
    assert "wrote kb.yaml" in done and "wrote GUIDE.md" in done
    assert run(root).findings == []
    snapshot = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert apply_preset.apply(root, preset, workspace="other", name="Other") == []
    assert snapshot == {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("preset", ["team", "sales-agent", "personal"])
def test_preset_creates_what_it_declares(tmp_path, preset):
    root = tmp_path / preset
    apply_preset.apply(root, preset)
    cfg = kblib.load_config(root)
    p = kblib.load_yaml(root / "presets" / preset / "preset.yaml")
    assert [c.key for c in cfg.collections] == [c["key"] for c in p["collections"]]
    for c in cfg.collections:
        assert (root / c.path / "_index.md").exists()
    for c in cfg.optional_collections:
        assert not (root / c.path).exists()            # created only when needed
    assert (root / "data").exists() == bool(p["data"])
    assert (root / "_inbox").is_dir()


def test_first_doc_after_preset(tmp_path):
    root = tmp_path / "kb"
    apply_preset.apply(root, "personal")
    p = new_doc.create(root, "journal", "2026-12-03", "log", title="2026-12-03", description="Today's log")
    assert p.exists()
    assert run(root, fix=True).findings == []   # drafts allowed in collections in personal


def test_refuses_other_preset_over_existing_kb(tmp_path):
    root = tmp_path / "kb"
    apply_preset.apply(root, "team")
    with pytest.raises(SystemExit, match="already uses preset 'team'"):
        apply_preset.apply(root, "personal")


def test_list(capsys):
    apply_preset.main(["--list"])
    out = capsys.readouterr().out
    assert "team:" in out and "sales-agent:" in out and "personal:" in out
