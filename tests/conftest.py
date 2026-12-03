import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(REPO / "scripts"))

import build_index  # noqa: E402
import validate  # noqa: E402

TODAY = "2026-12-03"


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setenv("KB_TODAY", TODAY)


def make_kb(tmp_path: Path, name: str, generate: bool = True) -> Path:
    """Copy a fixture with the real contract, presets, doc templates and issue templates."""
    root = tmp_path / name
    shutil.copytree(FIXTURES / name, root)
    for d in ("contract", "presets", "doc-templates"):
        shutil.copytree(REPO / d, root / d)
    shutil.copytree(REPO / ".github" / "ISSUE_TEMPLATE", root / ".github" / "ISSUE_TEMPLATE")
    if generate:
        build_index.write(root, build_index.render_all(root))
    return root


@pytest.fixture
def kb(tmp_path):
    """The sales-agent fixture (cards, data/, archive, inbox, _raw)."""
    return make_kb(tmp_path, "sales-agent")


@pytest.fixture
def team(tmp_path):
    return make_kb(tmp_path, "team")


@pytest.fixture
def personal(tmp_path):
    return make_kb(tmp_path, "personal")


def git_init(root: Path):
    def g(*a):
        subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)
    g("init", "-q")
    g("config", "user.email", "test@example.com")
    g("config", "user.name", "Test")
    g("add", "-A")
    g("commit", "-qm", "init")
    return g


def run(root, **kw):
    kw.setdefault("base", None)
    return validate.validate(root, **kw)


def codes(r, level=None):
    return sorted(f.code for f in r.findings if level is None or f.level == level)


def edit(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
