#!/usr/bin/env python3
"""Build a copy of the knowledge base for one access group.

    python scripts/export.py --group public --format jsonl --out dist/
    python scripts/export.py --group team --format md,single,jsonl
    python scripts/export.py --group all       # every group up to kb.yaml narrowest_access

Output goes to <out>/<group>/:
    md/            folder copy with frontmatter: the exchange format between
                   implementations of the contract (re-imports without loss)
    kb-<group>.md  one file for a Claude Project, NotebookLM or a custom GPT
    chunks.jsonl   one retrieval chunk per line, with a contextual header and kb:// uri
    style.jsonl    style docs (few-shot examples), kept apart from facts
    data/          data/*.csv (rows filtered when a CSV has an `access` column)
    manifest.json  workspace, preset, commit SHA, contract version, time, counts

Included: docs whose access contains the group and whose status is exported for
it (contract/statuses.yaml exported_for: public gets valid only; other groups
valid + in_review, labelled) unless --status says otherwise; not past
valid_until. Never system folders (_inbox/, _archive/, _raw/, _attachments/).
Types with excluded_groups (decision for public) are left out unless --include-decisions.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kblib  # noqa: E402

FORMATS = ("md", "single", "jsonl")


def statuses_for(contract, group: str) -> list:
    rules = contract.status_rules.get("exported_for") or {}
    return list(rules.get(group) or rules.get("default") or ["valid"])


def select_docs(root: Path, group: str, contract, cfg, statuses, include_decisions=False, today=None):
    today = today or kblib.today()
    picked, skipped = [], {"expired": [], "excluded_type": []}
    for d in kblib.iter_docs(root, contract, cfg):
        m = d.meta
        if d.location != "collection" or d.error or not m or m.get("status") not in statuses:
            continue
        if group not in (m.get("access") or []):
            continue
        vu = kblib.as_date(m.get("valid_until"))
        if vu and vu < today:
            skipped["expired"].append(d.rel)
            continue
        if group in ((cfg.types.get(m.get("type")) or {}).get("excluded_groups") or []) and not include_decisions:
            skipped["excluded_type"].append(d.rel)
            continue
        picked.append(d)
    return sorted(picked, key=lambda d: d.rel), skipped


# ------------------------------------------------------------------------ chunks

def chunk_doc(doc, cfg, contract, sha: str):
    m = doc.meta
    typ = m.get("type")
    rule = cfg.types.get(typ) or {}
    mode = rule.get("chunk", "h2")
    if mode == "index":
        if doc.path.name == "_index.md" and m.get("generated", True) is not False:
            return []
        mode = "h2"  # hand-written index notes chunk like reference
    title = str(m.get("title", doc.rel))
    parts = []  # (section label, text, card fields)
    if mode == "whole_or_h2" and kblib.tokens(doc.body) < rule.get("whole_max_tokens", 600):
        parts.append(("Whole document", doc.body.strip(), None))
    else:
        upper = (rule.get("target_tokens") or [0, 10**9])[1]
        for heading, text, _ in kblib.split_sections(doc.body):
            heading = heading or "Overview"
            if not text.strip() and heading == "Overview":
                continue
            if mode == "card":
                parts.append((heading, text.strip(), kblib.parse_card(heading, text, contract)))
            elif rule.get("split_at") == "h3" and kblib.tokens(text) > upper:
                for sub, subtext, _ in kblib.split_sections(text, level=3):
                    if subtext.strip() or sub:
                        parts.append((f"{heading} › {sub}" if sub else heading,
                                      (f"### {sub}\n" if sub else "") + subtext.strip(), None))
            else:
                parts.append((heading, text.strip(), None))
    status = m.get("status")
    shown_title = title + ("" if status == "valid" else f" ({status.replace('_', ' ')})")
    vu = kblib.as_date(m.get("valid_until"))
    chunks = []
    for n, (label, text, card) in enumerate(parts, 1):
        header = " · ".join(str(x) for x in (cfg.name, typ, shown_title, m.get("description", ""), label))
        body = text if label == "Whole document" else f"## {label}\n{text}"
        row = {
            "id": m.get("id"),
            "uri": kblib.uri(cfg, m.get("id")),
            "chunk_id": f"{m.get('id')}:{n}",
            "doc_version": sha,
            "collection": m.get("collection"),
            "type": typ,
            "access": m.get("access"),
            "status": status,
            "language": m.get("language"),
            "valid_until": vu.isoformat() if vu else None,
            "path": doc.rel,
            "title": title,
            "section": label,
            "tokens": kblib.tokens(header + " " + body),
            "text": f"{header}\n\n{body}",
        }
        if card:
            row["card"] = card
        chunks.append(row)
    return chunks


def csv_for_group(src: Path, group: str) -> str:
    """CSV text as-is, or only rows whose `access` column contains the group."""
    text = Path(src).read_text(encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or "access" not in rows[0]:
        return text
    keep = [r for r in rows if group in [a.strip() for a in (r.get("access") or "").replace(";", ",").split(",")]]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(keep)
    return buf.getvalue()


# ------------------------------------------------------------------------- main

def export(root: Path, group: str, formats, out: Path, include_decisions=False, statuses=None, today=None) -> dict:
    root, out = Path(root), Path(out)
    contract = kblib.load_contract(root)
    cfg = kblib.load_config(root, contract)
    group = contract.alias("access", group)
    if group not in cfg.groups:
        raise SystemExit(f"unknown group '{group}' (kb.yaml groups: {', '.join(cfg.groups)})")
    statuses = statuses or statuses_for(contract, group)
    sha = kblib.git_sha(root)
    docs, skipped = select_docs(root, group, contract, cfg, statuses, include_decisions, today)
    dest = out / group
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    files, counts = [], {"docs": len(docs)}
    csvs = sorted((root / "data").glob("*.csv")) if cfg.data_enabled and (root / "data").is_dir() else []

    if "md" in formats:
        for d in docs:
            p = dest / "md" / d.rel
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(d.path, p)
        files.append("md/")

    if "single" in formats:
        lines = [f"# {cfg.name}: knowledge base ({cfg.group_labels.get(group, group)})", "",
                 f"Built from commit {sha} with contract {contract.version}. Answer only from this file."
                 + (" Exact numbers are in the data tables at the end." if csvs else "")
                 + " If the answer is not here, say so. Docs marked (in review) are not final.", ""]
        for d in docs:
            m = d.meta
            label = "" if m.get("status") == "valid" else f" ({m.get('status').replace('_', ' ')})"
            lines += ["---", "", f"# {m.get('title')}{label}", "",
                      f"`{kblib.uri(cfg, m.get('id'))}` · {m.get('type')} · {d.rel} · {m.get('description')}", "",
                      d.body.strip(), ""]
        for p in csvs:
            lines += ["---", "", f"# data/{p.name}", "", "```csv", csv_for_group(p, group).rstrip(), "```", ""]
        (dest / f"kb-{group}.md").write_text("\n".join(lines), encoding="utf-8")
        files.append(f"kb-{group}.md")

    if "jsonl" in formats:
        facts, style = [], []
        for d in docs:
            chunks = chunk_doc(d, cfg, contract, sha)
            mode = (cfg.types.get(d.meta.get("type")) or {}).get("chunk")
            (style if mode == "style" else facts).extend(chunks)
        for name, rows in (("chunks.jsonl", facts), ("style.jsonl", style)):
            with open(dest / name, "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            files.append(name)
        counts.update(chunks=len(facts), style_chunks=len(style))

    if csvs:
        (dest / "data").mkdir()
        for p in csvs:
            (dest / "data" / p.name).write_text(csv_for_group(p, group), encoding="utf-8")
        files.append("data/")

    manifest = {
        "workspace": cfg.workspace,
        "name": cfg.name,
        "preset": cfg.preset,
        "group": group,
        "statuses": statuses,
        "commit": sha,
        "dirty": kblib.git_dirty(root),
        "contract_version": contract.version,
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "formats": [f for f in FORMATS if f in formats],
        "doc_count": len(docs),
        "counts": counts,
        "docs": [{"id": d.meta.get("id"), "uri": kblib.uri(cfg, d.meta.get("id")), "path": d.rel,
                  "type": d.meta.get("type"), "status": d.meta.get("status")} for d in docs],
        "skipped": skipped,
        "files": files,
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(kblib.REPO_ROOT), help="knowledge base root (default: repo root)")
    ap.add_argument("--group", required=True, help="access group, or 'all'")
    ap.add_argument("--format", default="md,single,jsonl", help="comma-separated: md, single, jsonl (default: all)")
    ap.add_argument("--out", default="dist", help="output folder (default: dist/)")
    ap.add_argument("--status", help="comma-separated statuses to include (default: per contract/statuses.yaml)")
    ap.add_argument("--include-decisions", action="store_true", help="include types excluded for this group (decision for public)")
    args = ap.parse_args(argv)
    formats = [f.strip() for f in args.format.split(",") if f.strip()]
    bad = [f for f in formats if f not in FORMATS]
    if bad:
        ap.error(f"unknown format(s): {', '.join(bad)}")
    statuses = [s.strip() for s in args.status.split(",")] if args.status else None
    root = Path(args.root)
    out = Path(args.out) if Path(args.out).is_absolute() else Path.cwd() / args.out
    if args.group == "all":
        cfg = kblib.load_config(root, kblib.load_contract(root))
        groups = cfg.groups[: cfg.level(cfg.narrowest_access) + 1]
    else:
        groups = [args.group]
    for g in groups:
        m = export(root, g, formats, out, args.include_decisions, statuses)
        print(f"{g}: {m['doc_count']} docs, {m['counts']} -> {out / g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
