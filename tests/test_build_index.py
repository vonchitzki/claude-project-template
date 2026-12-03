import shutil

from conftest import edit
import build_index


def test_output_is_deterministic(kb, tmp_path):
    first = build_index.render_all(kb)
    other = tmp_path / "copy"
    shutil.copytree(kb, other)
    for p in sorted(other.rglob("*.md"), reverse=True):  # touch files in another order
        p.write_text(p.read_text())
    assert build_index.render_all(other) == first
    assert build_index.render_all(kb) == first


def test_check_mode(kb, capsys):
    assert build_index.main(["--root", str(kb), "--check"]) == 0
    edit(kb / "products/widgets.md", "title: Our widgets", "title: Widgets")
    assert build_index.main(["--root", str(kb), "--check"]) == 1
    assert "INDEX.md" in capsys.readouterr().out
    assert build_index.main(["--root", str(kb)]) == 0
    assert build_index.main(["--root", str(kb), "--check"]) == 0


def test_collections_in_kb_yaml_order(kb):
    index = build_index.render_all(kb)["INDEX.md"]
    assert index.index("(`products`)") < index.index("(`sales`)") < index.index("(`internal`)")


def test_index_lists_only_valid_docs(kb):
    edit(kb / "products/widgets.md", "status: valid", "status: draft")
    files = build_index.render_all(kb)
    index = files["INDEX.md"]
    assert "Our widgets" not in index            # draft
    assert "Small office case" not in index      # in_review
    assert "Old widget prices" not in index      # archive
    assert "Widget questions" in index
    sales = files["sales/_index.md"]
    assert "Small office case" in sales and "in review" in sales
    assert "  - Question: How long does delivery take?" in sales
    assert "## questions" in sales and "## (top level)" in sales


def test_drafts_listed_where_policy_allows(personal):
    lib = build_index.render_all(personal)["library/_index.md"]
    assert "Half-formed idea" in lib and "· draft" in lib


def test_hand_written_index_is_never_overwritten(personal):
    p = personal / "journal/_index.md"
    p.write_text("---\nid: kb_aaaabbbb\ncollection: journal\ntype: index\ntitle: Journal map\n"
                 "description: How I keep my journal\nowner: sam@example.com\nstatus: valid\n"
                 "valid_from: 2026-01-01\naccess: [private]\nlanguage: en\ngenerated: false\n---\nMine.\n")
    files = build_index.render_all(personal)
    assert "journal/_index.md" not in files
    build_index.write(personal, files)
    assert p.read_text().endswith("Mine.\n")


def test_path_differs_from_key(personal):
    files = build_index.render_all(personal)
    assert "20_Life/_index.md" in files
    assert "[20_Life/_index.md](20_Life/_index.md)" in files["INDEX.md"]


def test_codeowners_fallbacks(kb):
    edit(kb / "kb.yaml", "{email: nohandle@example.com, name: No Handle, github: test-nohandle}",
         "{email: nohandle@example.com, name: No Handle}")
    edit(kb / "internal/handover.md", "owner: ana@example.com", "owner: nohandle@example.com")
    lines = build_index.render_all(kb)[".github/CODEOWNERS"].splitlines()
    assert "* @test-maint" in lines and "/sales/ @test-ben" in lines
    assert "/internal/basics.md @test-ana" in lines
    assert not any(l.startswith("/internal/handover.md") for l in lines)  # falls back to /internal/
    assert lines.index("* @test-maint") < lines.index("/sales/ @test-ben") < lines.index("/sales/questions/widgets.md @test-ben")
