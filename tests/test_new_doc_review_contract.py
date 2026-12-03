import json

import pytest
import yaml

from conftest import REPO, codes, edit, run
import kblib
import new_doc
import review


# ------------------------------------------------------------------- new_doc

def test_new_doc_sets_system_fields(kb):
    p = new_doc.create(kb, "sales", "Delivery Times", "question", "ben@example.com", subfolder="questions",
                       title="Delivery questions", description="When orders arrive and how to track them")
    assert p.relative_to(kb).as_posix() == "sales/questions/delivery-times.md"
    meta, body, *_ = kblib.split_frontmatter(p.read_text())
    assert meta["collection"] == "sales" and meta["type"] == "question" and meta["status"] == "draft"
    assert meta["access"] == ["public", "team"] and meta["language"] == "en"
    assert str(meta["valid_from"]) == "2026-12-03" and str(meta["review_by"]) == "2027-03-03"  # 90 days
    assert meta["id"].startswith("kb_") and meta["source"] is None
    assert "How people ask:" in body


def test_new_doc_resolves_key_to_path(personal):
    p = new_doc.create(personal, "life", "sleep", "procedure", subfolder="health")
    assert p.relative_to(personal).as_posix() == "20_Life/health/sleep.md"
    meta, *_ = kblib.split_frontmatter(p.read_text())
    assert meta["owner"] == "sam@example.com" and meta["review_by"] is None  # sole owner, review optional


def test_new_doc_passes_validation_once_approved(kb):
    p = new_doc.create(kb, "products", "spares", "reference", "ben@example.com",
                       title="Spare parts", description="Which spare parts we stock")
    assert codes(run(kb, fix=True), "error") == ["E_STATUS_LOCATION"]   # draft blocks merge
    edit(p, "status: draft", "status: valid")
    assert codes(run(kb, fix=True), "error") == []


def test_new_doc_in_inbox(kb):
    p = new_doc.create(kb, "sales", "x", "otazka", "ben@example.com", inbox=True, source="_inbox/call.md")
    assert p.parent.name == "_inbox"
    meta, *_ = kblib.split_frontmatter(p.read_text())
    assert meta["type"] == "question" and meta["collection"] == "sales" and meta["source"] == "_inbox/call.md"
    assert codes(run(kb, fix=True), "error") == []   # inbox is never validated as knowledge


def test_new_doc_refuses_bad_input(kb, team):
    with pytest.raises(SystemExit):
        new_doc.create(kb, "products", "y", "reference", "nobody@example.com")
    with pytest.raises(SystemExit):
        new_doc.create(kb, "products", "widgets", "reference", "ben@example.com")
    with pytest.raises(SystemExit):
        new_doc.create(kb, "nowhere", "z", "reference", "ben@example.com")
    with pytest.raises(SystemExit, match="belongs to preset"):
        new_doc.create(team, "intro", "z", "question", "alex@example.com")


def test_new_doc_ids_are_unique(kb):
    ids = set()
    for i in range(20):
        p = new_doc.create(kb, "products", f"doc-{i}", "reference", "ben@example.com")
        ids.add(kblib.split_frontmatter(p.read_text())[0]["id"])
    assert len(ids) == 20


# -------------------------------------------------------------------- review

def test_review_lists_overdue_and_expired(kb):
    edit(kb / "products/widgets.md", "review_by: 2027-06-01", "review_by: 2026-10-01")
    edit(kb / "sales/office.md", "valid_until: null", "valid_until: 2026-11-01")
    items = review.due(kb)
    assert [i["path"] for i in items] == ["products/widgets.md", "sales/office.md"]
    assert items[0]["handle"] == "@test-ben"


def test_review_ignores_archive_and_drafts(kb):
    edit(kb / "products/widgets.md", "status: valid", "status: draft")
    edit(kb / "products/widgets.md", "review_by: 2027-06-01", "review_by: 2026-10-01")
    assert review.due(kb) == []


def test_review_skips_silently_without_policy(personal, capsys):
    assert review.main(["--root", str(personal)]) == 0
    assert "nothing to do" in capsys.readouterr().out


def test_review_issue_body(kb):
    body = review.issue_body(kb, {"id": "kb_1", "path": "a.md", "title": "A", "owner": "o@example.com",
                                  "reason": "review_by 2026-01-01 has passed", "date": "2026-01-01"})
    assert body.startswith("<!-- kb-review:kb_1 -->")
    assert "`a.md` (`kb_1`)" in body and "<path>" not in body


# ------------------------------------------------------------------ contract

def test_contract_versions_agree():
    versions = {yaml.safe_load((REPO / "contract" / f).read_text())["contract_version"]
                for f in ("types.yaml", "statuses.yaml", "access.yaml", "aliases.yaml")}
    versions.add(json.loads((REPO / "contract/core.schema.json").read_text())["x-contract-version"])
    versions |= {yaml.safe_load(p.read_text())["contract_version"] for p in REPO.glob("presets/*/preset.yaml")}
    versions.add(yaml.safe_load((REPO / "kb.yaml").read_text())["contract_version"])
    assert versions == {"1.0"}


def test_canonical_enum_values():
    """The shared contract: other implementations rely on exactly these values."""
    c = kblib.load_contract(REPO)
    assert list(c.core_types) == ["procedure", "reference", "decision", "index", "log", "project"]
    assert list(c.statuses) == ["draft", "in_review", "valid", "archived"]
    assert c.core_groups == ["public", "team", "private"]
    assert c.core_types["project"]["fields"]["stage"]["values"] == ["proposed", "active", "parked", "done", "dropped"]


def test_presets_add_but_never_redefine_core():
    c = kblib.load_contract(REPO)
    assert set(c.presets) == {"team", "sales-agent", "personal"}
    for name, p in c.presets.items():
        assert not set(p.get("types") or {}) & set(c.core_types), name
        assert set((p.get("groups") or {})) >= {"public", "team"}
    assert set(c.presets["sales-agent"]["types"]) == {"question", "objection", "case", "style"}
    assert set(c.presets["personal"]["types"]) == {"strategy", "venture"}


def test_aliases_point_to_stored_values():
    c = kblib.load_contract(REPO)
    all_types = set(c.core_types) | set(c.preset_types())
    assert set(c.aliases["types"].values()) <= all_types
    assert set(c.aliases["statuses"].values()) <= set(c.statuses)
    custom = {"management", "partners"}
    assert set(c.aliases["access"].values()) <= set(c.core_groups) | custom
    for lang, labels in c.card_labels.items():
        assert set(labels) == {"question", "objection", "phrasings", "answer", "handoff", "related"}, lang


def test_schema_does_not_duplicate_enums():
    schema = json.loads((REPO / "contract/core.schema.json").read_text())
    assert "enum" not in json.dumps(schema)
    assert "review_by" not in schema["required"]  # required by policy, not by the core schema


def test_every_type_has_a_template():
    c = kblib.load_contract(REPO)
    for t in set(c.core_types) | set(c.preset_types()):
        assert (REPO / "doc-templates" / f"{t}.md").exists(), t
