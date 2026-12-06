"""Per-repository settings, read from `corpus.json` at the repository root (defaults = this repository).

    {"namespace": "greekLit",                        # CTS namespace: urn:cts:<namespace>:...
     "catalog": "canonical-greekLit.xml",                  # root catalog written by build_collections.py
     "catalog_title": "...",
     "upstream": "https://github.com/PerseusDL/canonical-greekLit",
     "catalog_data": "https://github.com/PerseusDL/catalog_data",
     "languages": ["grc", "lat"],             # editions in these languages become resources; the rest (translations) are left out
     "collective": {}}                               # groups that are not authors: name -> French name
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "namespace": "greekLit",
    "catalog": "canonical-greekLit.xml",
    "catalog_title": "Canonical Greek Literature (Perseus greekLit, Dapytains edition)",
    "upstream": "https://github.com/PerseusDL/canonical-greekLit",
    "catalog_data": "https://github.com/PerseusDL/catalog_data",
    "languages": ["grc", "lat"],
    "collective": {},
}


def load():
    cfg = dict(DEFAULTS)
    path = ROOT / "corpus.json"
    if path.exists():
        cfg.update(json.loads(path.read_text(encoding="utf-8")))
    return cfg


EDITION_LANG = re.compile(r"-([a-z]{3})\d")


def in_scope(name, languages=None):
    """True if the edition code or file name (tlg0005.tlg003.1st1K-grc1[.xml]) is in one of the corpus languages."""
    m = EDITION_LANG.search(name)
    return bool(m) and m.group(1) in (languages or load()["languages"])


if __name__ == "__main__":  # `python scripts/corpus.py key` prints one setting (used by the shell scripts)
    import sys
    v = load()[sys.argv[1]]
    print(v if isinstance(v, str) else json.dumps(v))
