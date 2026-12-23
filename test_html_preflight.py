import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from html_preflight import inspect_html, main


def page(body):
    return '<html lang="ro"><head><title>Prețuri</title></head><body><h1>Prețuri</h1>' + body + '</body></html>'


class HtmlChecks(unittest.TestCase):
    def test_valid(self):
        for body in [
            '<img alt=""><svg><title>Icon</title></svg>',
            '<a href="#pre%C8%9B">Preț</a><p id="preț">5</p>',
            '<a href="#top">Top</a><a href="#old">Old</a><a name="old"></a>',
            '<label for="q">Find</label><input id="q">',
            '<button aria-labelledby="a b"></button><b id="a"></b><i id="b"></i>',
            '<template><img><h1>Inert</h1></template>',
            '<base href="/other/"><a href="#external">Other</a>',
            '<script>const text = "<img>"</script>',
        ]:
            with self.subTest(body=body):
                self.assertEqual(inspect_html(page(body)), [])

    def test_rules(self):
        for body, rule in [
            ('<img src="local.png">', "missing-alt"),
            ('<h3>Gap</h3>', "heading-gap"),
            ('<h1>Second</h1>', "page-heading"),
            ('<p id="a"><b id="a">', "duplicate-id"),
            ('<label for="missing">Missing</label>', "missing-target"),
            ('<a href="#missing">Link</a>', "missing-target"),
            ('<input aria-describedby="hint">', "missing-target"),
            ('<div id="">', "empty-id"),
            ('<link rel="canonical">', "empty-canonical"),
            ('<link rel="canonical" href="/"><link rel="canonical" href="/">', "multiple-canonicals"),
            ('<link rel="alternate" hreflang="en">', "empty-alternate"),
            ('<link rel="alternate" hreflang="en" href="/a"><link rel="alternate" hreflang="EN" href="/b">', "conflicting-alternate"),
        ]:
            with self.subTest(rule=rule):
                rows = inspect_html(page("\n" + body))
                self.assertEqual([r["rule"] for r in rows], [rule])
                self.assertEqual(rows[0]["line"], 1 if rule == "page-heading" else 2)

    def test_empty(self):
        self.assertEqual({i["rule"] for i in inspect_html("")},
                         {"page-heading", "page-title", "missing-lang"})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([folder]), 2)
            path = Path(folder) / "index.htm"
            path.write_text(page(""), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([folder]), 0)
            path.write_text(page("<img>"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([folder, "--json"]), 1)
            self.assertEqual(json.loads(out.getvalue())["findings"], 1)
            path.write_bytes(b"\xff")
            self.assertEqual(main([str(path)]), 2)
