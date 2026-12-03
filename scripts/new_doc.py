#!/usr/bin/env python3
"""Create a doc from its type's template with every system field set.

    python scripts/new_doc.py <collection-key> <slug> --type <type> --owner <email> [--subfolder <dir>]
    python scripts/new_doc.py <collection-key> <slug> --type <type> --inbox --source _inbox/call.md

The first argument is a collection key from kb.yaml; it is resolved to its folder
through `path`. --inbox writes to _inbox/ instead (still tagged with the collection).
A person fills four fields: title, description, owner, type (owner defaults to the
only owner of a one-owner knowledge base). This script sets the rest: id,
collection, access, language, valid_from, review_by, valid_until, source.
New docs start as draft.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kblib  # noqa: E402


def existing_ids(root: Path, contract, cfg) -> set:
    ids = {str(d.meta["id"]) for d in kblib.iter_docs(root, contract, cfg, include_undeclared=True)
           if d.meta and d.meta.get("id")}
    inbox = Path(root) / kblib.INBOX
    for p in inbox.rglob("*.md") if inbox.is_dir() else []:
        meta, *_ = kblib.split_frontmatter(p.read_text(encoding="utf-8"))
        if meta and meta.get("id"):
            ids.add(str(meta["id"]))
    return ids


def create(root: Path, key: str, slug: str, typ: str, owner: str | None = None, title: str | None = None,
           description: str | None = None, subfolder: str | None = None, inbox: bool = False,
           status: str = "draft", source: str | None = None, today: dt.date | None = None) -> Path:
    root = Path(root)
    today = today or kblib.today()
    contract = kblib.load_contract(root)
    cfg = kblib.load_config(root, contract)
    typ = contract.alias("types", typ)
    status = contract.alias("statuses", status)
    if typ not in cfg.types:
        where = contract.preset_types().get(typ)
        raise SystemExit(f"type '{typ}' " + (f"belongs to preset '{where}'" if where else "is unknown")
                         + f" (allowed here: {', '.join(cfg.types)})")
    if status not in contract.statuses:
        raise SystemExit(f"unknown status '{status}'")
    owner = owner or cfg.sole_owner()
    if not owner or owner not in cfg.owners:
        raise SystemExit(f"owner {owner} is not in kb.yaml owners; add them there first")
    coll = cfg.by_key.get(key)
    if coll is None:
        raise SystemExit(f"collection '{key}' is not declared in kb.yaml (have: {', '.join(cfg.by_key)})")
    slug = re.sub(r"[^a-z0-9-]+", "-", slug.lower().removesuffix(".md")).strip("-")
    folder = root / kblib.INBOX if inbox else root / coll.path / (subfolder or "")
    path = folder / f"{slug}.md"
    if path.exists():
        raise SystemExit(f"{path.relative_to(root)} already exists; edit it instead of creating a parallel doc")

    tpl = root / "doc-templates" / f"{typ}.md"
    meta, body = {}, "\n"
    if tpl.exists():
        tmeta, body, _, _ = kblib.split_frontmatter(tpl.read_text(encoding="utf-8"))
        meta = dict(tmeta or {})
    meta.update({
        "id": kblib.new_id(existing_ids(root, contract, cfg)),
        "collection": coll.key,
        "type": typ,
        "title": title or meta.get("title") or slug.replace("-", " ").capitalize(),
        "description": description or meta.get("description") or "FILL IN: one line, what this doc answers",
        "owner": owner,
        "status": status,
        "valid_from": today,
        "review_by": today + dt.timedelta(days=cfg.review_days(coll.key)) if cfg.policy.get("require_review_by") else None,
        "access": list(coll.access),
        "language": cfg.language,
        "valid_until": None,
        "source": source,
    })
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(kblib.dump_frontmatter(meta) + (body if body.startswith("\n") else "\n" + body), encoding="utf-8")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("collection", help="collection key from kb.yaml")
    ap.add_argument("slug", help="file name without .md, e.g. installation-price")
    ap.add_argument("--type", required=True, help="doc type (contract/types.yaml or the preset)")
    ap.add_argument("--owner", help="owner email from kb.yaml (default: the only owner)")
    ap.add_argument("--title")
    ap.add_argument("--description")
    ap.add_argument("--subfolder", help="topic subfolder inside the collection")
    ap.add_argument("--inbox", action="store_true", help="write to _inbox/ instead of the collection")
    ap.add_argument("--status", default="draft")
    ap.add_argument("--source", help="where the material came from, e.g. _inbox/call.md")
    ap.add_argument("--root", default=str(kblib.REPO_ROOT))
    a = ap.parse_args(argv)
    p = create(Path(a.root), a.collection, a.slug, a.type, a.owner, a.title, a.description,
               a.subfolder, a.inbox, a.status, a.source)
    print(p.relative_to(Path(a.root)).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
