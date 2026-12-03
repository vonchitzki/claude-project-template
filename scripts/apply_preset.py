#!/usr/bin/env python3
"""Start a knowledge base from a preset (team, sales-agent, personal).

    python scripts/apply_preset.py --list
    python scripts/apply_preset.py <preset> [--workspace slug] [--name "Display name"]
        [--owner-email you@example.com] [--owner-name "Your Name"] [--owner-github handle]
        [--root DIR]

Writes kb.yaml from presets/<preset>/preset.yaml, creates the collection folders,
_inbox/, GUIDE.md (from GUIDE.md.tmpl) and, when the preset enables it, data/ with
empty CSV headers; then generates INDEX.md, _index.md and CODEOWNERS.

Idempotent: re-running never overwrites existing content. If kb.yaml already
exists for another preset it stops; remove the old kb.yaml (and example content) first.
When --root is a new folder, contract/, presets/ and doc-templates/ are copied in
so the knowledge base is self-contained.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_index  # noqa: E402
import kblib  # noqa: E402

DATA_HEADERS = {
    "prices.csv": "item_id,item,price,currency,unit,includes,valid_from,note\n",
    "catalog.csv": "item_id,name,suits\n",
    "facts.csv": "key,value,unit,access,note\n",
}
COLLECTION_FIELDS = ("key", "path", "name", "description", "owner", "access", "review_interval_days", "subfolders")


def load_preset(name: str, src: Path = kblib.REPO_ROOT) -> dict:
    p = Path(src) / "presets" / name / "preset.yaml"
    if not p.exists():
        have = sorted(x.parent.name for x in (Path(src) / "presets").glob("*/preset.yaml"))
        raise SystemExit(f"unknown preset '{name}' (have: {', '.join(have)})")
    return kblib.load_yaml(p)


def kb_yaml_text(preset: dict, workspace: str, name: str, owner: dict) -> str:
    def coll(c):
        out = {k: c[k] for k in COLLECTION_FIELDS if k in c}
        out.setdefault("owner", owner["email"])
        return out

    data = {
        "contract_version": str(preset.get("contract_version", "1.0")),
        "workspace": workspace,
        "name": name,
        "preset": preset["preset"],
        "language": "en",
        "narrowest_access": preset.get("narrowest_access", "team"),
        "maintainer": owner["github"],
        "data": bool(preset.get("data", False)),
        "policy": preset.get("policy") or {},
        "groups": preset.get("groups") or {},
        "owners": [owner],
        "collections": [coll(c) for c in preset.get("collections") or []],
        "optional_collections": [dict(c) for c in preset.get("optional_collections") or []],
    }
    head = (f"# Knowledge base settings, written by scripts/apply_preset.py from preset '{preset['preset']}'.\n"
            "# Edit freely: every script reads this file. Collections are listed in display order;\n"
            "# `key` is stored in frontmatter and never changes, `path` is the folder name.\n")
    return head + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)


def guide_text(root: Path, preset: dict) -> str:
    contract = kblib.load_contract(root)
    cfg = kblib.load_config(root, contract)
    rows = ["| Folder | What | Owner | Who reads |", "|---|---|---|---|"]
    for c in cfg.collections:
        rows.append(f"| `{c.path}/` | {c.description} | {cfg.owner_name(c.owner)} | "
                    + ", ".join(cfg.group_labels.get(a, a) for a in c.access) + " |")
    tmpl = (root / "presets" / preset["preset"] / "GUIDE.md.tmpl").read_text(encoding="utf-8")
    return (tmpl.replace("{{name}}", cfg.name).replace("{{preset}}", cfg.preset)
            .replace("{{summary}}", str(preset.get("summary", "")).rstrip("."))
            .replace("{{collections}}", "\n".join(rows)))


def apply(root: Path, preset_name: str, workspace: str = "my-kb", name: str = "My knowledge base",
          owner_email: str = "owner@example.com", owner_name: str = "Your Name",
          owner_github: str = "your-github-handle") -> list:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    done = []
    for d in ("contract", "presets", "doc-templates"):
        if not (root / d).exists() and (kblib.REPO_ROOT / d).exists():
            shutil.copytree(kblib.REPO_ROOT / d, root / d)
            done.append(f"copied {d}/")
    preset = load_preset(preset_name, root)
    kb = root / "kb.yaml"
    if kb.exists():
        current = (kblib.load_yaml(kb) or {}).get("preset")
        if current != preset_name:
            raise SystemExit(f"kb.yaml already uses preset '{current}'. Remove kb.yaml and the example "
                             "content first (kb-setup does this on request).")
    else:
        owner = {"email": owner_email, "name": owner_name, "github": owner_github}
        kb.write_text(kb_yaml_text(preset, workspace, name, owner), encoding="utf-8")
        done.append("wrote kb.yaml")
    cfg = kblib.load_config(root)
    for c in cfg.collections:
        if not (root / c.path).is_dir():
            (root / c.path).mkdir(parents=True)
            done.append(f"created {c.path}/")
    inbox = root / kblib.INBOX
    if not inbox.is_dir():
        inbox.mkdir()
        (inbox / ".gitkeep").write_text("")
        done.append(f"created {kblib.INBOX}/")
    if cfg.data_enabled:
        (root / "data").mkdir(exist_ok=True)
        for fn, header in DATA_HEADERS.items():
            if not (root / "data" / fn).exists():
                (root / "data" / fn).write_text(header, encoding="utf-8")
                done.append(f"created data/{fn}")
    guide = root / "GUIDE.md"
    if not guide.exists():
        guide.write_text(guide_text(root, preset), encoding="utf-8")
        done.append("wrote GUIDE.md")
    done += [f"generated {f}" for f in build_index.write(root, build_index.render_all(root))]
    return done


def list_presets() -> None:
    for p in sorted((kblib.REPO_ROOT / "presets").glob("*/preset.yaml")):
        d = kblib.load_yaml(p)
        print(f"{d['preset']}: {d.get('summary', '')}")
        print("  collections: " + ", ".join(c["key"] for c in d.get("collections") or []))
        opt = d.get("optional_collections") or []
        if opt:
            print("  optional:    " + ", ".join(c["key"] for c in opt))
        print(f"  narrowest access: {d.get('narrowest_access')}, data/: {'on' if d.get('data') else 'off'}, "
              f"drafts in collections: {d.get('policy', {}).get('drafts_in_collections')}")
        types = list((d.get("types") or {}))
        if types:
            print("  extra types: " + ", ".join(types))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("preset", nargs="?")
    ap.add_argument("--list", action="store_true", help="list presets and what each creates")
    ap.add_argument("--root", default=str(kblib.REPO_ROOT))
    ap.add_argument("--workspace", default="my-kb", help="lowercase slug, used in kb:// references")
    ap.add_argument("--name", default="My knowledge base")
    ap.add_argument("--owner-email", default="owner@example.com")
    ap.add_argument("--owner-name", default="Your Name")
    ap.add_argument("--owner-github", default="your-github-handle")
    a = ap.parse_args(argv)
    if a.list or not a.preset:
        list_presets()
        return 0
    done = apply(Path(a.root), a.preset, a.workspace, a.name, a.owner_email, a.owner_name, a.owner_github)
    print("\n".join(done) if done else "Nothing to do: the preset is already applied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
