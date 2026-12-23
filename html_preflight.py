"""HTML Preflight: inspect local UTF-8 documents without fetching any resources."""
import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.issues = []
        self.ids = set()
        self.anchors = set()
        self.references = []
        self.alternates = {}
        self.canonicals = 0
        self.lang = ""
        self.heading = 0
        self.h1 = 0
        self.titles = []
        self.in_title = False
        self.svg_depth = 0
        self.template_depth = 0
        self.base = False

    def flag(self, rule, detail, line=None):
        self.issues.append({"line": line or self.getpos()[0], "rule": rule, "detail": detail})

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        a = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.lang = a.get("lang", "").strip()
        if tag == "svg":
            self.svg_depth += 1
        if tag == "title" and not self.svg_depth and not self.in_title:
            self.titles.append("")
            self.in_title = True
        if tag == "base" and "href" in a:
            self.base = True
        if "id" in a:
            key = a["id"]
            if not key.strip():
                self.flag("empty-id", "Empty ID")
            elif key in self.ids:
                self.flag("duplicate-id", key)
            self.ids.add(key)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag[1])
            if level == 1:
                self.h1 += 1
            if self.heading and level > self.heading + 1:
                self.flag("heading-gap", f"h{self.heading} to {tag}")
            self.heading = level
        if tag == "img" and "alt" not in a:
            self.flag("missing-alt", "Image has no alt attribute")
        if tag in ("a", "area"):
            href = a.get("href", "").strip()
            if href.startswith("#") and len(href) > 1:
                target = unquote(href[1:].split(":~:", 1)[0])
                if target and target.lower() != "top":
                    self.references.append((self.getpos()[0], "fragment", target))
            if tag == "a" and a.get("name"):
                self.anchors.add(a["name"])
        for attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
            for target in a.get(attr, "").split():
                self.references.append((self.getpos()[0], attr, target))
        if tag == "label" and "for" in a:
            self.references.append((self.getpos()[0], "for", a["for"]))
        if tag == "link":
            rel = a.get("rel", "").lower().split()
            href = a.get("href", "").strip()
            if "canonical" in rel:
                self.canonicals += 1
                if not href:
                    self.flag("empty-canonical", "Missing canonical URL")
                if self.canonicals > 1:
                    self.flag("multiple-canonicals", "Multiple canonical links")
            if "alternate" in rel and "hreflang" in a:
                lang = a["hreflang"].strip().lower()
                if not lang or not href:
                    self.flag("empty-alternate", "Language or URL missing")
                elif lang in self.alternates and self.alternates[lang] != href:
                    self.flag("conflicting-alternate", lang)
                else:
                    self.alternates[lang] = href

    def handle_endtag(self, tag):
        if tag == "template":
            self.template_depth = max(0, self.template_depth - 1)
        if tag == "svg" and not self.template_depth:
            self.svg_depth = max(0, self.svg_depth - 1)
        if tag == "title" and not self.template_depth and not self.svg_depth:
            self.in_title = False

    def handle_data(self, data):
        if self.in_title and not self.template_depth:
            self.titles[-1] += data

    def report(self):
        if not self.lang:
            self.flag("missing-lang", "Set the document language", 1)
        if len(self.titles) != 1 or not self.titles[0].strip():
            self.flag("page-title", "Expected one non-empty title", 1)
        if self.h1 != 1:
            self.flag("page-heading", f"Expected one h1, found {self.h1}", 1)
        for line, kind, key in self.references:
            if kind == "fragment" and (self.base or key in self.anchors):
                continue
            if not key or key not in self.ids:
                self.flag("missing-target", f"{kind}: {key}", line)
        return sorted(self.issues, key=lambda x: (x["line"], x["rule"]))


def inspect_html(source):
    parser = Document()
    parser.feed(source)
    parser.close()
    return parser.report()


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("paths", nargs="+", type=Path)
    cli.add_argument("--json", action="store_true", help="print a JSON report")
    args = cli.parse_args(argv)
    reports = {}
    try:
        for path in args.paths:
            paths = [path]
            if path.is_dir():
                paths = sorted(p for p in path.rglob("*")
                               if p.suffix.lower() in (".html", ".htm")
                               and not p.is_symlink() and p.is_file())
                if not paths:
                    raise ValueError(f"No HTML files in {path}")
            for item in paths:
                if item.suffix.lower() not in (".html", ".htm") or not item.is_file():
                    raise ValueError(f"Expected an HTML file: {item}")
                reports[str(item)] = inspect_html(item.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, AssertionError) as error:
        print(f"Cannot inspect input: {error}", file=sys.stderr)
        return 2
    count = sum(map(len, reports.values()))
    if args.json:
        print(json.dumps({"files": reports, "findings": count}, indent=2))
    else:
        for name, rows in reports.items():
            for row in rows:
                print("{}:{} [{}] {}".format(name, row["line"], row["rule"], row["detail"]))
        print(f"{len(reports)} file(s), {count} finding(s)")
    return int(bool(count))


if __name__ == "__main__":
    raise SystemExit(main())
