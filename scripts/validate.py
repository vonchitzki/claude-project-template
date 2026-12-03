#!/usr/bin/env python3
"""Check every doc against the knowledge base contract (contract/ + the active preset).

    python scripts/validate.py              # report; exit 1 on errors
    python scripts/validate.py --fix        # apply safe autofixes first, then report
    python scripts/validate.py --json       # machine-readable findings (CI annotations)
    python scripts/validate.py --base origin/main   # compare ids with another git ref

Errors block a merge; warnings don't. System folders (_inbox/, _raw/,
_attachments/, _state/), presets/, doc-templates/ and tests/ are skipped;
_archive/ folders are checked for frontmatter, status and duplicate ids.

Safe autofixes (--fix): normalise alias values to stored ones, rename alias
folders (00_inbox -> _inbox, 99_archive -> _archive), fill missing system
fields (id, collection, access, language, valid_from, review_by, owner in a
one-owner knowledge base, status archived inside _archive/), regenerate
INDEX.md, _index.md and CODEOWNERS. Never changes an existing id, title or body.
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime as dt
import difflib
import json
import re
import sys
import tokenize
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_index  # noqa: E402
import kblib  # noqa: E402

PRICE_RE = re.compile(
    r"(?:[$€£¥]\s?\d[\d,.\s]*\d|[$€£¥]\s?\d)"
    r"|(?:\b\d[\d,.\s]*\s?(?:€|£|\$|EUR|USD|GBP|CZK|Kč|Kc|PLN|CHF)(?![A-Za-z]))"
    r"|(?:\b\d[\d,.\s]*,-)",
)
UNIT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s?(kWh|kW|dB|years?|months?|weeks?|days?|%|m²|m2)\b", re.I)
PLACEHOLDER_RE = re.compile(r"^(FILL IN|TODO|TBD)\b", re.I)
MAX_DEPTH = 2


@dataclass
class Finding:
    level: str      # error | warning
    code: str
    path: str
    line: int
    message: str

    def __str__(self):
        loc = f"{self.path}:{self.line}" if self.line else self.path
        return f"{self.level.upper():7} {self.code:18} {loc}  {self.message}"


class Run:
    def __init__(self):
        self.findings: list[Finding] = []
        self.fixed: list[str] = []

    def error(self, code, path, msg, line=0):
        self.findings.append(Finding("error", code, path, line, msg))

    def warn(self, code, path, msg, line=0):
        self.findings.append(Finding("warning", code, path, line, msg))


# ------------------------------------------------------------------ schema check

def _type_ok(value, t) -> bool:
    for typ in (t if isinstance(t, list) else [t]):
        if typ == "null" and value is None:
            return True
        if typ == "string" and isinstance(value, (str, dt.date)):
            return True
        if typ == "array" and isinstance(value, list):
            return True
    return False


def schema_problems(meta: dict, schema: dict):
    """JSON Schema subset: required, type, pattern, maxLength, format=date, minItems, items.type."""
    required = schema.get("required", [])
    for req in required:
        if meta.get(req) in (None, "", []):
            yield req, f"required field '{req}' is missing"
    for name, rule in schema.get("properties", {}).items():
        if name not in meta or (meta[name] in (None, "", []) and name in required):
            continue
        v = meta[name]
        if "type" in rule and not _type_ok(v, rule["type"]):
            yield name, f"'{name}' must be {rule['type']}, got {type(v).__name__}"
            continue
        if isinstance(v, str):
            if rule.get("format") == "date" and kblib.as_date(v) is None:
                yield name, f"'{name}' must be a date YYYY-MM-DD, got '{v}'"
            if "pattern" in rule and not re.search(rule["pattern"], v):
                yield name, f"'{name}' value '{v}' does not match {rule['pattern']}"
            if "maxLength" in rule and len(v) > rule["maxLength"]:
                yield name, f"'{name}' is {len(v)} characters (max {rule['maxLength']})"
        if isinstance(v, list):
            if len(v) < rule.get("minItems", 0):
                yield name, f"'{name}' needs at least {rule['minItems']} item(s)"
            it = rule.get("items", {}).get("type")
            if it and not all(_type_ok(x, it) for x in v):
                yield name, f"every '{name}' item must be {it}"


def allowed_values(root: Path, rule: dict):
    if "values" in rule:
        return list(rule["values"])
    src = rule.get("values_from")
    if src:
        file, _, col = src.partition("#")
        p = Path(root) / file
        if p.exists():
            with open(p, encoding="utf-8", newline="") as fh:
                return [r[col] for r in csv.DictReader(fh) if r.get(col)]
        return []
    return None


# ----------------------------------------------------------------------- git ids

def base_ids(root: Path, base: str | None) -> dict:
    """Map current relative path -> id the file had at `base` (renames followed)."""
    if not base or kblib.git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}") is None:
        return {}
    out = kblib.git(root, "diff", "-M", "--relative", "--name-status", base, "--")
    if out is None:
        return {}
    pairs = []
    for line in out.splitlines():
        parts = line.split("\t")
        if parts[0].startswith("R") and len(parts) == 3:
            pairs.append((parts[1], parts[2]))
        elif parts[0] == "M" and len(parts) == 2:
            pairs.append((parts[1], parts[1]))
    ids = {}
    for old, new in pairs:
        if new.endswith(".md"):
            text = kblib.git(root, "show", f"{base}:./{old}")
            if text:
                meta, *_ = kblib.split_frontmatter(text)
                if meta and meta.get("id"):
                    ids[new] = str(meta["id"])
    return ids


# ------------------------------------------------------------------------ checks

def check_config(cfg: kblib.Config, contract: kblib.Contract, run: Run):
    for p in cfg.problems:
        run.error("E_CONFIG", "kb.yaml", p)
    if cfg.contract_version.split(".")[0] != contract.version.split(".")[0]:
        run.error("E_CONFIG", "kb.yaml", f"contract_version {cfg.contract_version!r} does not match contract/ {contract.version!r}")
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", cfg.workspace):
        run.error("E_CONFIG", "kb.yaml", f"workspace '{cfg.workspace}' must be a lowercase slug (used in kb:// references)")
    if cfg.narrowest_access not in cfg.groups:
        run.error("E_CONFIG", "kb.yaml", f"narrowest_access '{cfg.narrowest_access}' is not a declared group")
    for email, o in cfg.owners.items():
        if not o.get("github"):
            run.warn("W_CONFIG", "kb.yaml", f"owner {email} has no github handle (CODEOWNERS and review issues skip them)")
    if not cfg.collections:
        run.error("E_CONFIG", "kb.yaml", "no collections declared")
    seen_keys, seen_paths = set(), set()
    for c in cfg.collections:
        where = f"collection '{c.key}'"
        if not re.match(r"^[a-z0-9][a-z0-9_-]*$", c.key):
            run.error("E_CONFIG", "kb.yaml", f"{where}: key must be English, lowercase, a-z0-9_-")
        if c.key in seen_keys or c.path in seen_paths:
            run.error("E_CONFIG", "kb.yaml", f"{where}: key or path used twice")
        seen_keys.add(c.key)
        seen_paths.add(c.path)
        if "/" in c.path or kblib.is_system(c.path) or c.path in kblib.ROOT_SKIP:
            run.error("E_CONFIG", "kb.yaml", f"{where}: path '{c.path}' must be one top-level folder that is not a system folder")
        if not c.access:
            run.error("E_CONFIG", "kb.yaml", f"{where}: no access groups")
        for a in c.access:
            if a not in cfg.groups:
                run.error("E_CONFIG", "kb.yaml", f"{where}: unknown access group '{a}'")
            elif cfg.level(a) > cfg.level(cfg.narrowest_access):
                run.error("E_ACCESS_LEVEL", "kb.yaml", f"{where}: group '{a}' is narrower than narrowest_access "
                          f"'{cfg.narrowest_access}'; that material belongs in a separate private repo")
        if c.owner and c.owner not in cfg.owners:
            run.error("E_CONFIG", "kb.yaml", f"{where}: owner {c.owner} is not in owners")


def fix_folder_aliases(root: Path, contract, run: Run, fix: bool):
    for old, new in contract.aliases.get("folders", {}).items():
        hits = [Path(root) / old] if new in (kblib.INBOX, "GUIDE.md") else sorted(Path(root).rglob(old))
        for p in hits:
            if not p.exists():
                continue
            rel = p.relative_to(root).as_posix()
            if rel.split("/")[0] in kblib.ROOT_SKIP or any(x.startswith(".") for x in rel.split("/")):
                continue
            target = p.with_name(new)
            if fix and not target.exists():
                p.rename(target)
                run.fixed.append(f"renamed {rel} -> {target.relative_to(root).as_posix()}")
            else:
                run.warn("W_ALIAS", rel, f"alias name; stored name is '{new}' (--fix renames it)")


def check_undeclared(root: Path, cfg, run: Run):
    optional = {c.path for c in cfg.optional_collections}
    for d, coll in kblib.collection_dirs(root, cfg, include_undeclared=True):
        if coll:
            continue
        hint = " (it is an optional collection: move it under collections)" if d.name in optional else ""
        for p in sorted(d.rglob("*.md")):
            if p.name == "_index.md" and kblib.is_generated(p):
                continue
            run.error("E_COLLECTION", p.relative_to(root).as_posix(), f"folder '{d.name}' is not a collection path in kb.yaml{hint}")


def fill_defaults(doc, cfg, today, known_ids, prev_id) -> bool:
    m, changed = doc.meta, False

    def setdefault(k, v):
        nonlocal changed
        if m.get(k) in (None, "", []) and v not in (None, "", []):
            m[k] = v
            changed = True

    if not m.get("id"):
        setdefault("id", prev_id if prev_id and prev_id not in known_ids else kblib.new_id(known_ids))
    if doc.collection:
        setdefault("collection", doc.collection.key)
    coll = cfg.by_key.get(m.get("collection") or "")
    if coll:
        setdefault("access", list(coll.access))
    setdefault("owner", cfg.sole_owner())
    setdefault("language", cfg.language)
    setdefault("valid_from", today)
    if cfg.policy.get("require_review_by"):
        setdefault("review_by", today + dt.timedelta(days=cfg.review_days(m.get("collection"))))
    if doc.location == "archive" and m.get("status") != "archived":
        m["status"] = "archived"
        changed = True
    for k in ("valid_until", "source"):
        if k not in m:
            m[k] = None
            changed = True
    return changed


def check_doc(root, doc, cfg, contract, run: Run, today, known_ids):
    m, rel = doc.meta, doc.rel
    for fld, msg in schema_problems(m, contract.schema):
        code = {"id": "E_ID_MISSING", "description": "E_DESCRIPTION", "owner": "E_OWNER"}.get(fld, "E_FIELD")
        run.error(code, rel, msg, 1)
    desc = m.get("description")
    if isinstance(desc, str):
        if "\n" in desc.strip():
            run.error("E_DESCRIPTION", rel, "description must be one line", 1)
        if PLACEHOLDER_RE.match(desc.strip()):
            run.error("E_DESCRIPTION", rel, "description is still a placeholder", 1)
    if isinstance(m.get("title"), str) and PLACEHOLDER_RE.match(m["title"].strip()):
        run.error("E_FIELD", rel, "title is still a placeholder", 1)
    if cfg.policy.get("require_review_by") and not m.get("review_by") and doc.location == "collection":
        run.error("E_REVIEW_BY", rel, "review_by is required by kb.yaml policy.require_review_by", 1)

    typ = m.get("type")
    if typ and typ not in cfg.types:
        owner_preset = contract.preset_types().get(typ)
        if owner_preset:
            run.error("E_PRESET_TYPE", rel, f"type '{typ}' belongs to preset '{owner_preset}'; this knowledge base uses '{cfg.preset}'", 1)
        else:
            run.error("E_TYPE", rel, f"unknown type '{typ}' (allowed: {', '.join(cfg.types)})", 1)
    for fname, rule in (cfg.fields_for(typ) if typ in cfg.types else {}).items():
        if fname not in m or m[fname] is None:
            continue
        vals = allowed_values(root, rule)
        given = m[fname] if isinstance(m[fname], list) else [m[fname]]
        if rule.get("kind") == "list" and not isinstance(m[fname], list):
            run.error("E_FIELD_VALUE", rel, f"'{fname}' must be a list", 1)
        if vals is not None:
            bad = [v for v in given if v not in vals]
            if bad:
                run.error("E_FIELD_VALUE", rel, f"'{fname}' value(s) {bad} not allowed (allowed: {', '.join(map(str, vals))})", 1)
    if m.get("status") and m["status"] not in contract.statuses:
        run.error("E_STATUS", rel, f"unknown status '{m['status']}' (allowed: {', '.join(contract.statuses)})", 1)
    access = m.get("access") if isinstance(m.get("access"), list) else []
    for a in access:
        if a not in cfg.groups:
            run.error("E_ACCESS_VALUE", rel, f"unknown access group '{a}' (allowed: {', '.join(cfg.groups)})", 1)
        elif cfg.level(a) > cfg.level(cfg.narrowest_access):
            run.error("E_ACCESS_LEVEL", rel, f"access '{a}' is narrower than narrowest_access '{cfg.narrowest_access}': "
                      "GitHub cannot hide single files, so it belongs in a separate private repo", 1)
    owner = m.get("owner")
    if isinstance(owner, str) and owner and owner not in cfg.owners:
        run.error("E_OWNER", rel, f"owner {owner} is not listed in kb.yaml owners", 1)
    for hit in doc.alias_hits:
        run.warn("W_ALIAS", rel, f"{hit[0]}: alias {hit[1]!r} read as {hit[2]!r} (--fix stores it)", 1)

    # collection and location
    key = m.get("collection")
    if key and key not in cfg.by_key:
        run.error("E_COLLECTION", rel, f"collection '{key}' is not declared in kb.yaml", 1)
    elif key and doc.collection and key != doc.collection.key:
        run.error("E_COLLECTION", rel, f"collection '{key}' does not match the folder (its collection is '{doc.collection.key}')", 1)
    status = m.get("status")
    if status in contract.statuses:
        rule = contract.statuses[status]
        where = doc.location
        ok = where in rule.get("allowed_in", [])
        gate = rule.get("collection_requires_policy")
        if ok and where == "collection" and gate and not cfg.policy.get(gate):
            ok = False
        if not ok:
            if status == "draft":
                msg = ("draft is not allowed in a collection here (policy.drafts_in_collections: false); "
                       "a reviewer sets status: valid or in_review before merge, or the draft stays in _inbox/")
            elif where == "archive":
                msg = f"everything in {kblib.ARCHIVE}/ is archived (got '{status}')"
            elif status == "archived":
                msg = f"archived docs live only in an {kblib.ARCHIVE}/ folder; move it to the {kblib.ARCHIVE}/ next to it"
            else:
                msg = f"status '{status}' is not allowed in {where}"
            run.error("E_STATUS_LOCATION", rel, msg, 1)
    coll = cfg.by_key.get(key or "") or doc.collection
    if coll and doc.location == "collection":
        floor = max((cfg.level(g) for g in coll.access), default=0)
        wider = [a for a in access if a in cfg.groups and a not in coll.access and cfg.level(a) <= floor]
        if wider:
            run.error("E_ACCESS", rel, f"access {wider} is wider than collection '{coll.key}' allows ({coll.access}); a doc may only narrow it", 1)
    if doc.location != "collection":
        return

    # body rules
    if doc.depth > MAX_DEPTH:
        run.warn("W_NESTING", rel, f"nested {doc.depth} levels inside the collection; keep it to {MAX_DEPTH}")
    for target, off in kblib.doc_links(doc.body, contract):
        if not kblib.resolve_link(root, doc, target):
            run.error("E_LINK", rel, f"broken link '{target}'", doc.body_line + off)
    for ref, off in kblib.kb_refs(doc.body):
        ref = ref.rstrip(".,;:!?")
        mm = kblib.KBURI_OK.match(ref)
        if ref.split("/")[0] != cfg.workspace and mm:
            continue  # another workspace: not ours to check
        if not mm:
            if ref.split("/")[0] == cfg.workspace or "/" not in ref:
                run.error("E_KBREF", rel, f"malformed kb:// reference 'kb://{ref}' (expected kb://{cfg.workspace}/<id>)", doc.body_line + off)
        elif mm.group(2) not in known_ids:
            run.error("E_KBREF", rel, f"kb://{ref} points to no doc in this knowledge base", doc.body_line + off)
    if cfg.types.get(typ, {}).get("chunk") == "card":
        limit = cfg.types[typ].get("max_tokens", 250)
        phr = kblib.label_re(contract.labels("phrasings"))
        for heading, text, off in kblib.split_sections(doc.body):
            if heading is None:
                continue
            n = kblib.tokens(heading + " " + text)
            if n > limit:
                run.error("E_CARD_SIZE", rel, f"card '{heading}' is ~{n} tokens (max {limit}); split it or move detail to a reference doc",
                          doc.body_line + off)
            if not any(phr.match(line) for line in text.splitlines()):
                run.warn("W_NO_HOW_ASK", rel, f"card '{heading}' has no 'How people ask:' line", doc.body_line + off)
    if cfg.data_enabled:
        for i, line in enumerate(doc.body.splitlines()):
            if PRICE_RE.search(line):
                run.warn("W_PRICE", rel, "price-like amount in a doc; move it to data/prices.csv and reference it", doc.body_line + i)
                break
    if status in ("valid", "in_review"):
        rb, vu = kblib.as_date(m.get("review_by")), kblib.as_date(m.get("valid_until"))
        if rb and rb < today:
            run.warn("W_REVIEW_OVERDUE", rel, f"review_by {rb} has passed; owner {owner} should review it", 1)
        if vu and vu < today:
            run.warn("W_EXPIRED", rel, f"valid_until {vu} has passed; update it or move the doc to {kblib.ARCHIVE}/", 1)


def _norm(s) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", str(s or "").lower())).strip()


def check_duplicates(docs, run: Run):
    valid = [d for d in docs if d.location == "collection" and d.meta.get("status") == "valid"]
    for i, a in enumerate(valid):
        for b in valid[i + 1:]:
            for fld in ("title", "description"):
                x, y = _norm(a.meta.get(fld)), _norm(b.meta.get(fld))
                if x != y and re.sub(r"\d+", "#", x) == re.sub(r"\d+", "#", y):
                    continue  # numbered variants (Model 8 vs Model 12) are different things
                if x and y and difflib.SequenceMatcher(None, x, y).ratio() >= 0.9:
                    run.warn("W_DUPLICATE", b.rel, f"{fld} nearly identical to {a.rel}; merge them or make the difference clear", 1)
                    break


def product_names(root: Path) -> list:
    p = Path(root) / "data" / "catalog.csv"
    if not p.exists():
        return []
    with open(p, encoding="utf-8", newline="") as fh:
        return sorted({r.get("name", "").strip() for r in csv.DictReader(fh) if (r.get("name") or "").strip()}, key=len, reverse=True)


def check_conflicts(root, docs, run: Run):
    """Best effort: same catalog product, same unit, different numbers in two valid docs."""
    names = product_names(root)
    seen: dict = {}
    for d in docs:
        if d.location != "collection" or d.meta.get("status") != "valid":
            continue
        for line in d.body.splitlines():
            low = line.lower()
            hits = [n for n in names if n.lower() in low]
            hits = [n for n in hits if not any(n != o and n.lower() in o.lower() for o in hits)]
            if len(hits) != 1:
                continue
            for num, unit in UNIT_RE.findall(line):
                key = (hits[0], unit.lower().rstrip("s"))
                seen.setdefault(key, {}).setdefault(num.replace(",", "."), set()).add(d.rel)
    for (product, unit), values in sorted(seen.items()):
        paths = {p for ps in values.values() for p in ps}
        if len(values) > 1 and len(paths) > 1:
            detail = "; ".join(f"{v} {unit} in {', '.join(sorted(ps))}" for v, ps in sorted(values.items()))
            run.warn("W_CONFLICT", sorted(paths)[0], f"'{product}' has different {unit} values: {detail}")


def check_guide(root, run: Run):
    g = Path(root) / "GUIDE.md"
    if not g.exists():
        run.warn("W_GUIDE", "GUIDE.md", "GUIDE.md is missing; agents load it first")
    elif kblib.tokens(g.read_text(encoding="utf-8")) > 400:
        run.warn("W_GUIDE", "GUIDE.md", f"GUIDE.md is ~{kblib.tokens(g.read_text(encoding='utf-8'))} tokens; keep it under ~400")


def all_collection_keys(cfg, contract) -> set:
    keys = {c.key for c in cfg.collections + cfg.optional_collections}
    for p in contract.presets.values():
        for c in (p.get("collections") or []) + (p.get("optional_collections") or []):
            keys.add(str(c.get("key")))
    return keys


def check_hardcoded(root: Path, keys: set, run: Run):
    """The engine never names a collection: flag string literals equal to a collection key."""
    sdir = Path(root) / "scripts"
    for p in sorted(sdir.glob("*.py")) if sdir.is_dir() else []:
        with open(p, "rb") as fh:
            for tok in tokenize.tokenize(fh.readline):
                if tok.type != tokenize.STRING:
                    continue
                try:
                    val = ast.literal_eval(tok.string)
                except (ValueError, SyntaxError):
                    continue
                if isinstance(val, str) and val in keys:
                    run.error("E_HARDCODED", p.relative_to(root).as_posix(),
                              f"collection key '{val}' hard-coded in a script; read collections from kb.yaml", tok.start[0])


# -------------------------------------------------------------------------- main

def validate(root, fix: bool = False, base: str | None = "HEAD", today: dt.date | None = None) -> Run:
    root = Path(root)
    today = today or kblib.today()
    run = Run()
    contract = kblib.load_contract(root)
    cfg = kblib.load_config(root, contract)
    check_config(cfg, contract, run)
    fix_folder_aliases(root, contract, run, fix)
    check_undeclared(root, cfg, run)

    docs = list(kblib.iter_docs(root, contract, cfg))
    prev = base_ids(root, base)
    known = {str(d.meta["id"]) for d in docs if d.meta and d.meta.get("id")}
    if fix:
        for d in docs:
            if d.meta is None:
                continue
            changed = fill_defaults(d, cfg, today, known, prev.get(d.rel))
            known.add(str(d.meta.get("id")))
            if changed or d.alias_hits:
                kblib.write_doc(d)
                run.fixed.append(f"fixed frontmatter in {d.rel}")
                d.alias_hits = []
    for d in docs:
        if d.error:
            run.error("E_FRONTMATTER", d.rel, d.error, 1)
            continue
        check_doc(root, d, cfg, contract, run, today, known)

    ok = [d for d in docs if d.meta]
    by_id: dict = {}
    for d in ok:
        if d.meta.get("id"):
            by_id.setdefault(str(d.meta["id"]), []).append(d.rel)
    for i, paths in sorted(by_id.items()):
        for p in paths[1:]:
            run.error("E_ID_DUP", p, f"id {i} is also used by {paths[0]}", 1)
    for d in ok:
        old = prev.get(d.rel)
        if old and d.meta.get("id") and str(d.meta["id"]) != old:
            run.error("E_ID_CHANGED", d.rel, f"id changed from {old} to {d.meta['id']}; ids never change, restore {old}", 1)

    check_duplicates(ok, run)
    if cfg.data_enabled:
        check_conflicts(root, ok, run)
    check_guide(root, run)
    check_hardcoded(root, all_collection_keys(cfg, contract), run)

    files = build_index.render_all(root, contract)
    if fix:
        for rel in build_index.write(root, files):
            run.fixed.append(f"regenerated {rel}")
    for rel in build_index.stale(root, files):
        run.error("E_GENERATED", rel, "generated file is out of date; run python scripts/build_index.py")
    return run


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(kblib.REPO_ROOT), help="knowledge base root (default: repo root)")
    ap.add_argument("--fix", action="store_true", help="apply safe autofixes before checking")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    ap.add_argument("--base", default="HEAD", help="git ref to compare ids with (default HEAD; CI uses the PR base)")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD")
    args = ap.parse_args(argv)
    today = dt.date.fromisoformat(args.today) if args.today else None
    run = validate(Path(args.root), fix=args.fix, base=args.base, today=today)
    errors = [f for f in run.findings if f.level == "error"]
    warnings = [f for f in run.findings if f.level == "warning"]
    if args.json:
        print(json.dumps({"errors": len(errors), "warnings": len(warnings), "fixed": run.fixed,
                          "findings": [asdict(f) for f in run.findings]}, indent=2))
    else:
        for line in run.fixed:
            print(f"FIXED   {line}")
        for f in errors + warnings:
            print(f)
        print(f"\n{len(errors)} error(s), {len(warnings)} warning(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
