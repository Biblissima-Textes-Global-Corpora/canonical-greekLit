"""Turn "paragraph continues in the next section" <div>s into <milestone>s.

Upstream encodes a section that cuts a paragraph as `<div subtype="section" n="2"><p rend="merge">...`, because
the old CTS refsDecl could only cite containers. The section number is really a milestone inside one paragraph:

    <div type="textpart" subtype="section" n="1"><p>A,</p></div>
    <div type="textpart" subtype="section" n="2"><p rend="merge">b.</p></div>
        ->
    <p><milestone unit="section" n="1"/>A,<milestone unit="section" n="2"/>b.</p>

For a file where such a div exists:
  * every leaf div of that subtype (same depth) is unwrapped, so the citation level stays uniform;
  * a div whose first <p> is rend="merge|cont" is merged into the previous <p> (the rend is dropped);
  * the matching citeStructure becomes `dap:self-closing(milestone[@unit='...'])`.
The text is never touched: whitespace nodes are moved along, so the concatenated text is identical.
Files that do not fit (several levels, non leaf divs, merge p not preceded by a p...) are reported, not changed.

    python scripts/merge_milestones.py data            # convert in place
    python scripts/merge_milestones.py data --check    # report only, exit 1 if something is left to do
"""
import argparse
import sys
from pathlib import Path

from lxml import etree

TEI = "http://www.tei-c.org/ns/1.0"
NS = {"t": TEI}
T = f"{{{TEI}}}"
XML_NS = "http://www.w3.org/XML/1998/namespace"


def rend_tokens(p):
    return (p.get("rend") or "").replace(";", " ").split()


def is_merge(p):
    """A paragraph flagged as the continuation of the previous one."""
    return p.tag == T + "p" and any(x in ("merge", "cont") for x in rend_tokens(p))


def is_plain_merge(p):
    """... and nothing else (a `blockquote;merge` paragraph keeps its own <p>)."""
    return is_merge(p) and set(rend_tokens(p)) <= {"merge", "cont"} and set(p.attrib) <= {"rend"}


def is_textpart(d):
    return isinstance(d.tag, str) and d.tag == T + "div" and d.get("type") == "textpart"


def depth(el):
    return len(el.xpath("ancestor::t:div", namespaces=NS))


def add_text(el, s):
    """Append `s` at the end of the content of `el`."""
    if not s:
        return
    if len(el):
        el[-1].tail = (el[-1].tail or "") + s
    else:
        el.text = (el.text or "") + s


def add_text_before(parent, idx, s):
    """Insert `s` as text just before the child at position `idx` of `parent`."""
    if not s:
        return
    if idx == 0:
        parent.text = (parent.text or "") + s
    else:
        parent[idx - 1].tail = (parent[idx - 1].tail or "") + s


def milestone(div):
    m = etree.Element(T + "milestone")
    m.set("unit", div.get("subtype"))
    m.set("n", div.get("n"))
    for k, v in div.attrib.items():  # xml:id, corresp... move to the milestone
        if k not in ("type", "subtype", "n"):
            m.set(k, v)
    return m


def plan(root):
    """-> (subtype, divs, problem). divs = every leaf div of the converted level."""
    body = root.find(".//t:body", NS)
    targets = [d for d in body.iter(T + "div") if is_textpart(d) and len(d) and isinstance(d[0].tag, str) and is_merge(d[0])
               and not d.xpath(".//t:milestone", namespaces=NS)]  # a div that holds milestones is a real citation level
    if not targets:
        return None, [], None
    levels = {(d.get("subtype"), depth(d)) for d in targets}
    if len(levels) != 1:
        return None, [], f"merge paragraphs at several levels {sorted(levels)}"
    sub, dep = levels.pop()
    if not sub:
        return None, [], "merge div without @subtype"
    divs = [d for d in body.iter(T + "div") if is_textpart(d) and d.get("subtype") == sub and depth(d) == dep]
    for d in divs:
        if d.get("n") is None:
            return None, [], f"{sub} div without @n"
        if d.xpath("t:div", namespaces=NS):
            return None, [], f"{sub} div {d.get('n')} contains divs (not a leaf level)"
        stray = [x for x in d.getparent() if isinstance(x.tag, str) and x.tag == T + "div" and x not in divs]
        if stray:  # unwrapping would leave the parent with both paragraphs and other divs (invalid, and ambiguous)
            return None, [], f"{sub} div {d.get('n')} shares its parent with div {stray[0].get('subtype')} {stray[0].get('n')}"
    return sub, divs, None


def convert_body(divs):
    merged = 0
    for d in divs:
        parent = d.getparent()
        m = milestone(d)
        first = d[0] if len(d) and isinstance(d[0].tag, str) else None
        prev = d.getprevious()
        tail = d.tail
        d.tail = None
        if (first is not None and is_plain_merge(first) and prev is not None and isinstance(prev.tag, str)
                and prev.tag == T + "p"):
            # continue the previous paragraph
            gap = (prev.tail or "") + (d.text or "")
            prev.tail = None
            add_text(prev, gap)
            m.tail = first.text
            prev.append(m)
            for ch in list(first):
                prev.append(ch)
            idx = parent.index(d)
            rest = list(d)[1:]
            prev.tail = first.tail
            for ch in rest:
                idx += 1
                parent.insert(idx, ch)
            last = rest[-1] if rest else prev
            last.tail = (last.tail or "") + (tail or "")
            parent.remove(d)
            merged += 1
        else:
            idx = parent.index(d)
            if first is not None and first.tag == T + "p":
                m.tail = first.text
                first.text = None
                first.insert(0, m)
                add_text_before(parent, idx, d.text)
            else:
                add_text_before(parent, idx, None)
                m.tail = d.text
                parent.insert(idx, m)
                idx += 1
            kids = list(d)
            for i, ch in enumerate(kids):
                parent.insert(idx + i, ch)
            if kids:
                kids[-1].tail = (kids[-1].tail or "") + (tail or "")
            else:
                add_text_before(parent, parent.index(d), tail)
            parent.remove(d)
    return merged


def convert_header(root, sub):
    """The citeStructure level of unit `sub` (must be the innermost one) now cites milestones."""
    levels = [c for c in root.iter(T + "citeStructure") if c.get("unit") == sub]
    if len(levels) != 1:
        return f"no single citeStructure for unit {sub}"
    c = levels[0]
    if len(c):
        return f"citeStructure {sub} has sub-levels"
    step = f"dap:self-closing(milestone[@unit='{sub}'])"
    outer = c.getparent() is None or c.getparent().tag != T + "citeStructure"
    if outer:
        base = c.get("match").rsplit("/", 1)[0]
        c.set("match", f"{base}//{step}")
    else:
        c.set("match", f".//{step}")  # the milestone sits in a <p> below the parent unit
    return None


def process(path, write):
    tree = etree.parse(str(path))
    root = tree.getroot()
    sub, divs, problem = plan(root)
    if problem:
        return "problem", problem
    if not divs:
        return "already", None
    if not write:
        return "todo", f"{len(divs)} {sub} divs"
    merged = convert_body(divs)
    err = convert_header(root, sub)
    if err:
        return "problem", err
    tree.write(str(path), encoding="UTF-8", xml_declaration=True)
    return "converted", f"{len(divs)} {sub} divs, {merged} merged"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    files = []
    for p in map(Path, args.paths):
        files += sorted(p.rglob("*.xml")) if p.is_dir() else [p]
    from corpus import in_scope
    bad = todo = 0
    for f in files:
        if f.name in ("__cts__.xml", "metadata.xml") or not in_scope(f.name):
            continue
        txt = f.read_text(encoding="utf-8")
        if 'rend="merge' not in txt and 'rend="cont' not in txt and "blockquote;merge" not in txt:
            continue
        status, info = process(f, write=not args.check)
        if status == "problem":
            bad += 1
            print(f"PROBLEM {f}: {info}", file=sys.stderr)
        elif status in ("todo", "converted"):
            todo += status == "todo"
            print(f"{status} {f}: {info}")
    sys.exit(1 if bad or todo else 0)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
