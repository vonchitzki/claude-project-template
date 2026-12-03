import json
import subprocess
import sys

from conftest import REPO, edit
import export
import kblib


def load(out, group, name="chunks.jsonl"):
    return [json.loads(l) for l in (out / group / name).read_text().splitlines()]


def test_public_jsonl_filters(kb, tmp_path):
    out = tmp_path / "dist"
    m = export.export(kb, "public", ["jsonl"], out)
    rows = load(out, "public")
    paths = {r["path"] for r in rows}
    assert "sales/two-models.md" not in paths          # decision
    assert not any(p.startswith("internal/") for p in paths)  # team-only collection
    assert "sales/office.md" not in paths              # in_review
    assert not any("_" in p.split("/")[-2] for p in paths if "/" in p)  # no _archive/_raw/_inbox
    assert {r["status"] for r in rows} == {"valid"}
    assert m["skipped"]["excluded_type"] == ["sales/two-models.md"]


def test_team_export_includes_in_review_labelled(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "team", ["jsonl"], out)
    rows = load(out, "team")
    paths = {r["path"] for r in rows}
    assert {"sales/two-models.md", "internal/handover.md", "sales/office.md"} <= paths
    office = [r for r in rows if r["path"] == "sales/office.md"]
    assert all("(in review)" in r["text"].split("\n")[0] for r in office)


def test_status_flag(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "team", ["jsonl"], out, statuses=["valid"])
    assert "sales/office.md" not in {r["path"] for r in load(out, "team")}


def test_include_decisions_flag(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "public", ["jsonl"], out, include_decisions=True)
    assert "sales/two-models.md" in {r["path"] for r in load(out, "public")}


def test_draft_and_expired_never_exported(kb, tmp_path):
    edit(kb / "products/widgets.md", "status: valid", "status: draft")
    edit(kb / "sales/questions/widgets.md", "valid_until: null", "valid_until: 2026-11-01")
    out = tmp_path / "dist"
    m = export.export(kb, "public", ["jsonl", "md", "single"], out)
    assert [d["path"] for d in m["docs"]] == ["sales/first-reply.md"]
    assert m["skipped"]["expired"] == ["sales/questions/widgets.md"]
    assert not (out / "public/md/products").exists()


def test_every_chunk_has_header_uri_and_fields(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "team", ["jsonl"], out)
    for r in load(out, "team"):
        header = r["text"].split("\n\n", 1)[0]
        assert header.startswith("Test Co · " + r["type"] + " · " + r["title"])
        assert header.endswith(" · " + r["section"])
        assert r["uri"] == f"kb://test-co/{r['id']}"
        for k in ("id", "uri", "doc_version", "collection", "type", "access", "status", "language", "valid_until", "path"):
            assert k in r


def test_cards_one_chunk_each_with_parsed_fields(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "public", ["jsonl"], out)
    cards = [r for r in load(out, "public") if r["type"] == "question"]
    assert [r["section"] for r in cards] == ["Question: How long does delivery take?", "Question: Is setup included?"]
    assert [r["chunk_id"] for r in cards] == ["kb_200002:1", "kb_200002:2"]
    assert cards[0]["card"]["question"] == "How long does delivery take?"
    assert cards[0]["card"]["phrasings"].startswith("When will it arrive?")
    assert cards[0]["card"]["related"] == "../../products/widgets.md"


def test_style_goes_to_separate_file(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "public", ["jsonl"], out)
    assert all(r["type"] != "style" for r in load(out, "public"))
    assert [r["type"] for r in load(out, "public", "style.jsonl")] == ["style"]


def _doc(kb, rel, typ, body, extra=""):
    p = kb / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"---\nid: kb_abc123\ncollection: sales\ntype: {typ}\ntitle: T\ndescription: D\n"
                 "owner: ben@example.com\nstatus: valid\nvalid_from: 2026-01-01\nreview_by: 2027-01-01\n"
                 f"access: [public, team]\nlanguage: en\nvalid_until: null\nsource: null\n{extra}---\n" + body)
    contract = kblib.load_contract(kb)
    cfg = kblib.load_config(kb, contract)
    return kblib.load_doc(kb, p, cfg.by_key["sales"], "collection", contract), cfg, contract


def test_reference_splits_long_h2_at_h3(kb):
    long = "word " * 450
    doc, cfg, c = _doc(kb, "sales/long.md", "reference",
                       f"## Short\nsmall text\n\n## Long\nintro\n\n### Part A\n{long}\n\n### Part B\n{long}\n")
    assert [x["section"] for x in export.chunk_doc(doc, cfg, c, "sha")] == ["Short", "Long", "Long › Part A", "Long › Part B"]


def test_whole_or_h2_for_case_log_project(kb):
    for typ in ("case", "log", "project"):
        doc, cfg, c = _doc(kb, f"sales/{typ}-a.md", typ, "## A\nshort\n\n## B\nshort\n")
        assert [x["section"] for x in export.chunk_doc(doc, cfg, c, "sha")] == ["Whole document"]
        doc, cfg, c = _doc(kb, f"sales/{typ}-b.md", typ, "## A\n" + "word " * 300 + "\n## B\n" + "word " * 300)
        assert [x["section"] for x in export.chunk_doc(doc, cfg, c, "sha")] == ["A", "B"]


def test_card_never_split_even_with_h3(kb):
    doc, cfg, c = _doc(kb, "sales/x.md", "question", "## Question: Q?\nHow people ask: q\nAnswer: a\n### detail\nmore\n")
    assert len(export.chunk_doc(doc, cfg, c, "sha")) == 1


def test_hand_written_index_chunks_like_reference(kb):
    doc, cfg, c = _doc(kb, "sales/map.md", "index", "Intro text.\n\n## Where\n- [x](questions/widgets.md)\n", "generated: false\n")
    assert [x["section"] for x in export.chunk_doc(doc, cfg, c, "sha")] == ["Overview", "Where"]


def test_csv_access_column_filters_rows(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "public", ["md"], out)
    facts = (out / "public/data/facts.csv").read_text()
    assert "delivery_days" in facts and "margin" not in facts
    assert (out / "public/data/prices.csv").read_text() == (kb / "data/prices.csv").read_text()


def test_md_export_is_lossless(kb, tmp_path):
    out = tmp_path / "dist"
    m = export.export(kb, "team", ["md"], out)
    for d in m["docs"]:
        assert (out / "team/md" / d["path"]).read_bytes() == (kb / d["path"]).read_bytes()


def test_manifest_and_single(kb, tmp_path):
    out = tmp_path / "dist"
    export.export(kb, "public", ["single"], out)
    m = json.loads((out / "public/manifest.json").read_text())
    assert m["contract_version"] == "1.0" and m["group"] == "public" and m["doc_count"] == 3
    assert m["workspace"] == "test-co" and m["preset"] == "sales-agent"
    assert {"commit", "generated_at", "docs"} <= set(m)
    single = (out / "public/kb-public.md").read_text()
    assert "# Widget questions" in single and "Why we only sell two models" not in single
    assert "```csv" in single and "margin" not in single


def test_personal_private_export(personal, tmp_path):
    out = tmp_path / "dist"
    m = export.export(personal, "private", ["jsonl"], out)
    paths = [d["path"] for d in m["docs"]]
    assert "library/idea-draft.md" not in paths                    # draft not exported by default
    assert not any("_raw" in p or "_attachments" in p for p in paths)
    assert not (out / "private/data").exists()                     # data/ off in personal


def test_cli_example_repo_public(tmp_path):
    """Acceptance check 5 on the real example content."""
    if kblib.load_yaml(REPO / "kb.yaml").get("workspace") != "brightwater":
        return
    out = tmp_path / "dist"
    subprocess.run([sys.executable, str(REPO / "scripts/export.py"), "--group", "public",
                    "--format", "jsonl", "--out", str(out)], check=True, capture_output=True)
    rows = load(out, "public")
    assert rows
    assert all(r["type"] != "decision" and r["status"] == "valid" for r in rows)
    assert not any(r["path"].startswith(("_inbox", "internal/")) or "/_" in r["path"] for r in rows)
    assert all(r["text"].startswith("Brightwater Heat Pumps Ltd. (fictional) · ") for r in rows)
    assert all(r["uri"].startswith("kb://brightwater/kb_") for r in rows)
