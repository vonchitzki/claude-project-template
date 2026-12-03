#!/usr/bin/env python3
"""List docs due for review; optionally sync GitHub issues (used by kb-review.yml).

    python scripts/review.py                 # report docs past review_by or valid_until
    python scripts/review.py --json
    python scripts/review.py --github        # open/update/close issues with the gh CLI

With --github, each due doc gets one issue from .github/ISSUE_TEMPLATE/outdated-doc.md,
labelled kb-review and assigned to the owner's GitHub handle (never duplicated:
the issue body carries a marker with the doc id). Issues for docs that are no
longer due are closed. One summary comment lists open missing-answer issues
older than 14 days.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kblib  # noqa: E402

LABEL = "kb-review"
GAP_LABEL = "missing-answer"
GAP_DAYS = 14
SUMMARY_MARK = "<!-- kb-review:summary -->"


def due(root: Path, today: dt.date | None = None) -> list:
    today = today or kblib.today()
    contract = kblib.load_contract(root)
    cfg = kblib.load_config(root, contract)
    out = []
    for d in kblib.iter_docs(root, contract, cfg):
        m = d.meta
        if d.location != "collection" or not m or m.get("status") not in ("valid", "in_review"):
            continue
        reasons = []
        rb, vu = kblib.as_date(m.get("review_by")), kblib.as_date(m.get("valid_until"))
        if rb and rb < today:
            reasons.append(f"review_by {rb} has passed")
        if vu and vu < today:
            reasons.append(f"valid_until {vu} has passed")
        if reasons:
            out.append({"id": str(m.get("id")), "path": d.rel, "title": m.get("title"), "owner": m.get("owner"),
                        "handle": cfg.handle(m.get("owner")), "reason": "; ".join(reasons),
                        "date": (min(x for x in (rb, vu) if x)).isoformat()})
    return sorted(out, key=lambda r: r["path"])


def issue_body(root: Path, item: dict) -> str:
    tpl = Path(root) / ".github" / "ISSUE_TEMPLATE" / "outdated-doc.md"
    _, body, _, _ = kblib.split_frontmatter(tpl.read_text(encoding="utf-8"))
    for k in ("path", "id", "title", "owner", "reason", "date"):
        body = body.replace(f"<{k}>", str(item.get(k) or ""))
    return f"<!-- kb-review:{item['id']} -->\n" + body.strip() + "\n"


def gh(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def sync_github(root: Path, items: list, today: dt.date) -> None:
    gh("label", "create", LABEL, "--color", "fbca04", "--description", "Knowledge base doc due for review", "--force")
    gh("label", "create", GAP_LABEL, "--color", "d93f0b", "--description", "The knowledge base could not answer this", "--force")
    open_issues = json.loads(gh("issue", "list", "--label", LABEL, "--state", "open", "--limit", "500",
                                "--json", "number,title,body").stdout or "[]")
    by_id = {}
    for iss in open_issues:
        body = iss.get("body") or ""
        if body.startswith("<!-- kb-review:") and SUMMARY_MARK not in body:
            by_id[body.split("<!-- kb-review:")[1].split(" -->")[0]] = iss
    due_ids = {i["id"] for i in items}
    for item in items:
        title = f"Review due: {item['title']} ({item['id']})"
        body = issue_body(root, item)
        if item["id"] in by_id:
            gh("issue", "edit", str(by_id[item["id"]]["number"]), "--title", title, "--body", body)
            print(f"updated #{by_id[item['id']]['number']} {item['path']}")
            continue
        args = ["issue", "create", "--title", title, "--body", body, "--label", LABEL]
        res = gh(*args, *(["--assignee", item["handle"].lstrip("@")] if item["handle"] else []), check=False)
        if res.returncode != 0:  # handle unknown or not a collaborator: open it unassigned
            res = gh(*args)
        print(f"opened {res.stdout.strip()} {item['path']}")
    for doc_id, iss in sorted(by_id.items()):
        if doc_id not in due_ids:
            gh("issue", "close", str(iss["number"]), "--comment", f"No longer due as of {today}: review_by or valid_until was updated.")
            print(f"closed #{iss['number']} ({doc_id})")

    gaps = json.loads(gh("issue", "list", "--label", GAP_LABEL, "--state", "open", "--limit", "500",
                         "--json", "number,title,createdAt,url").stdout or "[]")
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=GAP_DAYS)
    old = [g for g in gaps if dt.datetime.fromisoformat(g["createdAt"].replace("Z", "+00:00")) < cutoff]
    lines = [f"**Knowledge base review, {today}**", "",
             f"- Docs due for review: {len(items)}",
             f"- Open missing-answer issues: {len(gaps)}, of which {len(old)} older than {GAP_DAYS} days", ""]
    if old:
        lines += ["Gaps waiting longer than two weeks (close one by writing a `question` card):", ""]
        lines += [f"- #{g['number']} {g['title']}" for g in sorted(old, key=lambda g: g["number"])]
    summary = [i for i in json.loads(gh("issue", "list", "--label", LABEL, "--state", "open", "--limit", "500",
                                        "--json", "number,body").stdout or "[]") if SUMMARY_MARK in (i.get("body") or "")]
    if summary:
        num = str(summary[0]["number"])
    else:
        url = gh("issue", "create", "--title", "Knowledge base: weekly review summary", "--label", LABEL, "--body",
                 SUMMARY_MARK + "\nThe weekly kb-review workflow posts one comment here per run.").stdout.strip()
        num = url.rstrip("/").split("/")[-1]
    gh("issue", "comment", num, "--body", "\n".join(lines))
    print(f"summary posted to #{num}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(kblib.REPO_ROOT))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--github", action="store_true", help="sync issues with the gh CLI (needs GH_TOKEN)")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD")
    a = ap.parse_args(argv)
    today = dt.date.fromisoformat(a.today) if a.today else kblib.today()
    root = Path(a.root)
    contract = kblib.load_contract(root)
    cfg = kblib.load_config(root, contract)
    if not cfg.policy.get("require_review_by") and not any(
            d.meta and d.meta.get("review_by") for d in kblib.iter_docs(root, contract, cfg)):
        print("Review not required by policy and no doc has review_by: nothing to do.")
        return 0
    items = due(root, today)
    if a.json:
        print(json.dumps(items, indent=2))
    elif not a.github:
        for i in items:
            print(f"{i['path']}  {i['id']}  owner {i['owner']}: {i['reason']}")
        print(f"{len(items)} doc(s) due for review.")
    if a.github:
        sync_github(root, items, today)
    return 0


if __name__ == "__main__":
    sys.exit(main())
