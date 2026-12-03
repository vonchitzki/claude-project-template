import json
import shutil

import pytest

from conftest import REPO, codes, edit, git_init, make_kb, run
import kblib
import validate

Q = "sales/questions/widgets.md"
OFFER = "products/widgets.md"
BASICS = "internal/basics.md"


# ------------------------------------------------------------------ baselines

@pytest.mark.parametrize("name", ["sales-agent", "team", "personal"])
def test_fixtures_are_clean(tmp_path, name):
    assert run(make_kb(tmp_path, name)).findings == []


def test_example_repo_has_only_the_intended_warning():
    if kblib.load_yaml(REPO / "kb.yaml").get("workspace") != "brightwater":
        pytest.skip("example content was replaced by kb-setup")
    r = validate.validate(REPO, base=None, today=kblib.as_date("2026-12-03"))
    assert codes(r, "error") == [], [str(f) for f in r.findings]
    assert [(f.code, f.path) for f in r.findings] == [("W_REVIEW_OVERDUE", "terms/warranty-and-terms.md")]


def test_broken_fixture_hits_every_rule(tmp_path):
    r = run(make_kb(tmp_path, "broken"))
    found = {(f.code, f.path) for f in r.findings}
    expected = {
        ("E_ID_DUP", "intro/ok.md"),
        ("E_OWNER", "intro/bad-owner.md"),
        ("E_ACCESS", "intro/too-wide.md"),
        ("E_ACCESS_LEVEL", "intro/private-in-team.md"),
        ("E_STATUS_LOCATION", "intro/draft.md"),
        ("E_STATUS_LOCATION", "intro/archived.md"),
        ("E_PRESET_TYPE", "intro/preset-type.md"),
        ("W_PRICE", "intro/price.md"),
        ("E_LINK", "intro/links.md"),
        ("E_KBREF", "intro/links.md"),
        ("E_REVIEW_BY", "intro/no-review.md"),
        ("E_FIELD_VALUE", "intro/bad-stage.md"),
        ("W_NESTING", "intro/a/b/c/deep.md"),
        ("E_FRONTMATTER", "intro/no-frontmatter.md"),
        ("E_COLLECTION", "finance/budget.md"),
    }
    assert expected <= found, expected - found
    assert ("E_ACCESS", "intro/private-in-team.md") not in found  # narrower, not wider
    assert len([f for f in r.findings if f.code == "E_KBREF"]) == 2


def test_system_folders_and_templates_are_skipped(kb):
    (kb / "_inbox" / "broken.md").write_text("---\nnot: [valid\n---\n£5")
    (kb / "sales" / "_raw" / "x.md").parent.mkdir()
    (kb / "sales" / "_raw" / "x.md").write_text("no frontmatter £5")
    (kb / "products" / "_attachments").mkdir()
    (kb / "products" / "_attachments" / "a.md").write_text("no frontmatter")
    (kb / "doc-templates" / "broken.md").write_text("no frontmatter")
    (kb / "_state").mkdir()
    (kb / "_state" / "s.md").write_text("no frontmatter")
    assert run(kb).findings == []


# --------------------------------------------------------------------- errors

def test_missing_frontmatter(kb):
    (kb / "products" / "bare.md").write_text("# Just text\n")
    assert "E_FRONTMATTER" in codes(run(kb), "error")


def test_invalid_yaml(kb):
    edit(kb / OFFER, "title: Our widgets", "title: [unclosed")
    assert "E_FRONTMATTER" in codes(run(kb), "error")


def test_unknown_type_status_access(kb):
    edit(kb / OFFER, "type: reference", "type: brochure")
    edit(kb / Q, "status: valid", "status: final")
    edit(kb / BASICS, "access: [team]", "access: [team, partners]")
    assert {"E_TYPE", "E_STATUS", "E_ACCESS_VALUE"} <= set(codes(run(kb), "error"))


def test_preset_type_in_wrong_preset(team):
    edit(team / "intro/glossary.md", "type: reference", "type: venture")
    assert "E_PRESET_TYPE" in codes(run(team), "error")


def test_core_project_stage_values(team):
    edit(team / "intro/glossary.md", "type: reference", "type: project\nstage: active")
    assert codes(run(team, fix=True), "error") == []
    edit(team / "intro/glossary.md", "stage: active", "stage: parked-ish")
    assert "E_FIELD_VALUE" in codes(run(team), "error")


def test_preset_facet_values_from_csv(kb):
    edit(kb / OFFER, "products: [W1, W2]", "products: [W1, W9]")
    r = run(kb)
    assert codes(r, "error") == ["E_FIELD_VALUE"] and "W9" in r.findings[0].message


def test_missing_id(kb):
    edit(kb / OFFER, "id: kb_200001\n", "")
    assert "E_ID_MISSING" in codes(run(kb), "error")


def test_duplicate_id(kb):
    edit(kb / Q, "id: kb_200002", "id: kb_200001")
    assert "E_ID_DUP" in codes(run(kb), "error")


def test_duplicate_id_with_archive(kb):
    edit(kb / "products/_archive/old-prices.md", "id: kb_900001", "id: kb_200001")
    assert "E_ID_DUP" in codes(run(kb), "error")


def test_id_changed_against_git(kb):
    git_init(kb)
    edit(kb / OFFER, "id: kb_200001", "id: kb_abcdef")
    assert "E_ID_CHANGED" in codes(validate.validate(kb, base="HEAD"), "error")


def test_id_changed_after_rename(kb):
    g = git_init(kb)
    g("mv", OFFER, "products/gadgets.md")
    edit(kb / "products/gadgets.md", "id: kb_200001", "id: kb_abcdef")
    assert "E_ID_CHANGED" in codes(validate.validate(kb, base="HEAD"), "error")


def test_move_to_archive_keeping_id_is_fine(kb):
    g = git_init(kb)
    (kb / "sales/_archive").mkdir()
    g("mv", "sales/office.md", "sales/_archive/office.md")
    r = validate.validate(kb, base="HEAD", fix=True)
    assert "E_ID_CHANGED" not in codes(r)
    assert "status: archived" in (kb / "sales/_archive/office.md").read_text()  # --fix archives it
    assert codes(r, "error") == []


@pytest.mark.parametrize("desc", [
    "description: \"\"",
    "description: \"" + "x" * 121 + "\"",
    "description: |\n  line one\n  line two",
    "description: FILL IN one line",
])
def test_bad_description(kb, desc):
    edit(kb / OFFER, "description: Which widget models exist and who they suit", desc)
    assert "E_DESCRIPTION" in codes(run(kb), "error")


def test_owner_not_in_kb_yaml(kb):
    edit(kb / OFFER, "owner: ben@example.com", "owner: stranger@example.com")
    assert "E_OWNER" in codes(run(kb), "error")


def test_access_wider_than_collection(kb):
    edit(kb / BASICS, "access: [team]", "access: [public, team]")
    assert "E_ACCESS" in codes(run(kb), "error")


def test_access_narrower_is_fine(kb):
    edit(kb / OFFER, "access: [public, team]", "access: [team]")
    assert run(kb, fix=True).findings == []


def test_custom_group_narrower_than_team(team):
    # people collection is management-only; a team doc there would be wider
    edit(team / "people/hiring.md", "access: [management]", "access: [team]")
    assert "E_ACCESS" in codes(run(team), "error")


def test_private_in_team_repo(kb):
    edit(kb / BASICS, "access: [team]", "access: [private]")
    assert codes(run(kb), "error") == ["E_ACCESS_LEVEL"]


def test_collection_narrower_than_repo_level(kb):
    edit(kb / "kb.yaml", "description: Team only, owner: ana@example.com, access: [team]",
         "description: Team only, owner: ana@example.com, access: [private]")
    assert "E_ACCESS_LEVEL" in codes(run(kb), "error")


def test_custom_group_must_declare_narrower_than(team):
    edit(team / "kb.yaml", "management: {label: Management, narrower_than: team}", "management: {label: Management}")
    assert "E_CONFIG" in codes(run(team), "error")


def test_draft_inside_collection_forbidden(kb):
    edit(kb / OFFER, "status: valid", "status: draft")
    assert "E_STATUS_LOCATION" in codes(run(kb), "error")


def test_draft_inside_collection_allowed_by_policy(personal):
    assert "E_STATUS_LOCATION" not in codes(run(personal))  # library/idea-draft.md is a draft


def test_archived_outside_archive(kb):
    edit(kb / OFFER, "status: valid", "status: archived")
    assert "E_STATUS_LOCATION" in codes(run(kb), "error")


def test_valid_inside_archive(kb):
    edit(kb / "products/_archive/old-prices.md", "status: archived", "status: valid")
    assert "E_STATUS_LOCATION" in codes(run(kb), "error")


def test_review_by_required_by_policy(kb):
    edit(kb / OFFER, "review_by: 2027-06-01\n", "")
    assert "E_REVIEW_BY" in codes(run(kb), "error")


def test_review_by_optional_in_personal(personal):
    assert "E_REVIEW_BY" not in codes(run(personal))


def test_broken_relative_link(kb):
    edit(kb / Q, "Related: ../../products/widgets.md", "Related: ../../products/missing.md")
    edit(kb / Q, "[offer](../../products/widgets.md)", "[offer](../../products/gone.md)")
    errs = [f for f in run(kb).findings if f.code == "E_LINK"]
    assert len(errs) == 2 and all(f.line > 1 for f in errs)


def test_kb_references(kb):
    edit(kb / OFFER, "The bigger model.", "See kb://test-co/kb_200002, kb://other-kb/kb_123456 and kb://test-co/kb_999999.")
    errs = [f for f in run(kb).findings if f.code == "E_KBREF"]
    assert len(errs) == 1 and "kb_999999" in errs[0].message


def test_card_too_long(kb):
    edit(kb / Q, "Answer: Yes, setup is included.", "Answer: " + "word " * 200)
    assert "E_CARD_SIZE" in codes(run(kb), "error")


def test_undeclared_collection(kb):
    (kb / "intro").mkdir()
    shutil.copy(kb / BASICS, kb / "intro/spec.md")
    f = [f for f in run(kb).findings if f.code == "E_COLLECTION"]
    assert f and "optional" in f[0].message


def test_collection_field_mismatch(kb):
    edit(kb / OFFER, "collection: products", "collection: sales")
    assert "E_COLLECTION" in codes(run(kb), "error")


def test_collection_field_unknown(kb):
    edit(kb / OFFER, "collection: products", "collection: nowhere")
    assert "E_COLLECTION" in codes(run(kb), "error")


def test_path_differs_from_key(personal):
    # life lives in 20_Life/: collection key comes from kb.yaml, not the folder name
    meta, *_ = kblib.split_frontmatter((personal / "20_Life/health/health.md").read_text())
    assert meta["collection"] == "life"
    edit(personal / "20_Life/health/health.md", "collection: life", "collection: 20_Life")
    assert "E_COLLECTION" in codes(run(personal), "error")


def test_bad_date(kb):
    edit(kb / OFFER, "review_by: 2027-06-01", "review_by: next spring")
    assert "E_FIELD" in codes(run(kb), "error")


def test_generated_files_out_of_date(kb):
    edit(kb / OFFER, "title: Our widgets", "title: Our widget range")
    assert "E_GENERATED" in codes(run(kb), "error")


def test_codeowners_out_of_date(kb):
    (kb / ".github/CODEOWNERS").write_text("* @someone\n")
    assert [f.path for f in run(kb).findings if f.code == "E_GENERATED"] == [".github/CODEOWNERS"]


def test_hardcoded_collection_key_in_scripts(kb):
    (kb / "scripts").mkdir()
    (kb / "scripts" / "bad.py").write_text('# sales in a comment is fine\nKEY = "sales"\nHELP = "sales and more"\n')
    errs = [f for f in run(kb).findings if f.code == "E_HARDCODED"]
    assert [(f.path, f.line) for f in errs] == [("scripts/bad.py", 2)]


def test_real_scripts_have_no_hardcoded_collections():
    keys = validate.all_collection_keys(kblib.load_config(REPO), kblib.load_contract(REPO))
    r = validate.Run()
    validate.check_hardcoded(REPO, keys, r)
    assert r.findings == []


# ------------------------------------------------------------------- warnings

def test_price_outside_data(kb):
    edit(kb / OFFER, "The bigger model.", "The bigger model costs £1,200.")
    assert codes(run(kb)) == ["W_PRICE"]


def test_no_price_warning_without_data(personal):
    edit(personal / "journal/2026-12-01.md", "Quiet day.", "Spent £40 on seeds.")
    assert codes(run(personal)) == []


@pytest.mark.parametrize("text", ["1 200 Kč", "€99", "450 EUR", "1.500,-", "$30"])
def test_price_patterns(text):
    assert validate.PRICE_RE.search(f"It costs {text} today")


@pytest.mark.parametrize("text", ["8 kW", "year 2026", "3 days", "42 dB"])
def test_non_price_patterns(text):
    assert not validate.PRICE_RE.search(f"It has {text}")


def test_review_overdue(kb):
    edit(kb / OFFER, "review_by: 2027-06-01", "review_by: 2026-11-01")
    assert codes(run(kb)) == ["W_REVIEW_OVERDUE"]


def test_valid_until_passed(kb):
    edit(kb / OFFER, "valid_until: null", "valid_until: 2026-11-30")
    assert codes(run(kb)) == ["W_EXPIRED"]


def test_nesting_too_deep(kb):
    (kb / "sales/a/b/c").mkdir(parents=True)
    shutil.move(kb / "sales/first-reply.md", kb / "sales/a/b/c/first-reply.md")
    assert codes(run(kb, fix=True)) == ["W_NESTING"]


def test_near_duplicate_titles(kb):
    edit(kb / "sales/two-models.md", "title: Why we only sell two models", "title: Widget question")
    assert "W_DUPLICATE" in codes(run(kb, fix=True), "warning")


def test_numbered_variants_are_not_duplicates(kb):
    edit(kb / "sales/two-models.md", "title: Why we only sell two models", "title: Widget questions 2")
    edit(kb / "sales/questions/widgets.md", "title: Widget questions", "title: Widget questions 12")
    assert "W_DUPLICATE" not in codes(run(kb, fix=True))


def test_conflicting_numbers(kb):
    edit(kb / Q, "Answer: Yes, setup is included.", "Answer: Yes. The Widget One gives 10 kW.")
    f = [f for f in run(kb).findings if f.code == "W_CONFLICT"]
    assert f and "Widget One" in f[0].message


def test_card_without_how_people_ask(kb):
    edit(kb / Q, "How people ask: Do you set it up? Is installation part of it?\n", "")
    assert codes(run(kb)) == ["W_NO_HOW_ASK"]


def test_card_labels_in_other_language(kb):
    edit(kb / Q, "How people ask: Do you set it up? Is installation part of it?", "Jak se lidé ptají: Nastavíte to?")
    assert codes(run(kb)) == []


def test_guide_too_long(kb):
    (kb / "GUIDE.md").write_text("word " * 400)
    assert codes(run(kb)) == ["W_GUIDE"]


# ------------------------------------------------------------- aliases + fix

def test_aliases_are_read_and_warned(kb):
    edit(kb / Q, "type: question", "type: otazka")
    edit(kb / Q, "status: valid", "status: platne")
    edit(kb / Q, "access: [public, team]", "access: [zakaznik, tym]")
    r = run(kb)
    assert codes(r, "error") == []
    assert codes(r, "warning") == ["W_ALIAS"] * 3


def test_fix_normalises_aliases(kb):
    edit(kb / Q, "type: question", "type: otazka")
    edit(kb / Q, "status: valid", "status: live")
    edit(kb / Q, "access: [public, team]", "access: [verejne, tym]")
    run(kb, fix=True)
    text = (kb / Q).read_text()
    assert "type: question" in text and "status: valid" in text and "access: [public, team]" in text
    assert run(kb).findings == []


def test_fix_renames_alias_folders(kb):
    (kb / "_inbox").rename(kb / "00_inbox")
    (kb / "products/_archive").rename(kb / "products/99_archive")
    r = run(kb)
    assert codes(r).count("W_ALIAS") == 2
    run(kb, fix=True)
    assert (kb / "_inbox/call.md").exists() and (kb / "products/_archive/old-prices.md").exists()
    assert run(kb).findings == []


def test_fix_fills_system_fields(kb):
    p = kb / "internal/new.md"
    p.write_text("---\ntitle: New note\ndescription: A brand new internal note\nowner: ana@example.com\n"
                 "type: reference\nstatus: valid\n---\n## Body\nText.\n")
    assert codes(run(kb, fix=True), "error") == []
    meta, *_ = kblib.split_frontmatter(p.read_text())
    assert meta["id"].startswith("kb_") and len(meta["id"]) == 11 and meta["collection"] == "internal"
    assert meta["access"] == ["team"] and meta["language"] == "en"
    assert str(meta["valid_from"]) == "2026-12-03"
    assert str(meta["review_by"]) == "2027-12-03"   # internal overrides the interval: 365 days
    assert list(meta)[:3] == ["id", "collection", "type"]


def test_fix_fills_sole_owner_and_skips_review_in_personal(personal):
    p = personal / "journal/2026-12-02.md"
    p.write_text("---\ntitle: 2026-12-02\ndescription: Daily log for the second of December\ntype: log\nstatus: draft\n---\n## Notes\nx\n")
    assert codes(run(personal, fix=True), "error") == []
    meta, *_ = kblib.split_frontmatter(p.read_text())
    assert meta["owner"] == "sam@example.com" and "review_by" not in meta and meta["access"] == ["private"]


def test_fix_restores_id_from_git(kb):
    git_init(kb)
    edit(kb / OFFER, "id: kb_200001\n", "")
    validate.validate(kb, fix=True, base="HEAD")
    assert "id: kb_200001" in (kb / OFFER).read_text()


def test_fix_is_idempotent(kb):
    edit(kb / Q, "type: question", "type: otazka")
    run(kb, fix=True)
    before = {p: p.read_text() for p in kb.rglob("*.md")}
    assert run(kb, fix=True).fixed == []
    assert before == {p: p.read_text() for p in kb.rglob("*.md")}


def test_fix_regenerates_index(kb):
    edit(kb / OFFER, "title: Our widgets", "title: Our widget range")
    assert codes(run(kb, fix=True), "error") == []
    assert "Our widget range" in (kb / "INDEX.md").read_text()


# ------------------------------------------------------------------------ cli

def test_cli_exit_codes_and_json(kb, capsys):
    assert validate.main(["--root", str(kb), "--base", "none"]) == 0
    edit(kb / OFFER, "owner: ben@example.com", "owner: x@example.com")
    capsys.readouterr()
    assert validate.main(["--root", str(kb), "--json", "--base", "none"]) == 1
    data = json.loads(capsys.readouterr().out)
    f = [f for f in data["findings"] if f["code"] == "E_OWNER"][0]
    assert data["errors"] >= 1 and f["path"] == OFFER and f["level"] == "error" and f["line"] == 1
