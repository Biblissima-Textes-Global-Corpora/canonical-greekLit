"""Explicit repairs of upstream encoding errors that no generic rule can guess. Idempotent; run before merge_milestones.py.

Each entry says: in this file, the div (subtype, n) was opened inside its sibling instead of after it, and the
divs that follow it in the source belong to it. The div is moved after its parent and adopts those followers;
the order of the text is unchanged.

    python scripts/fix_structure.py data
"""
import sys
from pathlib import Path

from lxml import etree

T = "{http://www.tei-c.org/ns/1.0}"
# file name -> (subtype, n) of the div that has to leave its parent
HOIST = {
    # Aristoxenus, Harmonica: book 3 (title + first paragraph) sits inside book 2 and sections 59-74 follow it
}


def hoist(path, subtype, n):
    tree = etree.parse(str(path))
    cand = [d for d in tree.getroot().iter(T + "div") if d.get("subtype") == subtype and d.get("n") == n
            and d.getparent() is not None and d.getparent().get("subtype") == subtype]
    if not cand:
        return False
    div = cand[0]
    parent = div.getparent()
    followers = list(div.itersiblings())
    gap = div.tail
    div.tail = None
    if followers:  # whitespace between the div and what follows moves inside the div
        last = div[-1] if len(div) else None
        if last is not None:
            last.tail = (last.tail or "") + (gap or "")
        else:
            div.text = (div.text or "") + (gap or "")
    for f in followers:
        div.append(f)
    parent.addnext(div)
    tree.write(str(path), encoding="UTF-8", xml_declaration=True)
    return True


def main():
    for root in map(Path, sys.argv[1:]):
        for f in sorted(root.rglob("*.xml")) if root.is_dir() else [root]:
            if f.name in HOIST and hoist(f, *HOIST[f.name]):
                print(f"fixed {f}")


if __name__ == "__main__":
    main()
