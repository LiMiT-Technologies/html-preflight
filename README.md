# HTML Preflight

**Check the HTML you ship before publishing it.** A Python command-line tool from [LiMiT Technologies](https://www.limit.ro/) for teams working on multilingual websites, documentation and online stores.

Runs locally with Python 3.10 or later. No browser, network connection or third-party packages are required.

## Try it in a minute

```sh
git clone https://github.com/LiMiT-Technologies/html-preflight.git
cd html-preflight
python3 html_preflight.py examples/
python3 -m unittest -v
```

Open [the Romanian example](examples/ro.html). Change the input ID from `city` to `town` without updating its label. Run the check again. The report points to the label whose target disappeared.

```sh
python3 html_preflight.py examples/ro.html --json
```

Restore the original ID or change the label's `for` attribute to match. The finding should disappear.

## Checks

| Area | What the tool flags |
| --- | --- |
| Document identity | Missing language, empty or multiple page titles and a top-level heading count other than one |
| Navigation | Empty or duplicate IDs and links to missing same-page fragments |
| Accessibility | Images with no alt attribute, skipped heading levels and unresolved label or ARIA references |
| Internationalization | Incomplete language alternates and conflicting URLs for the same language |
| Search metadata | Empty or repeated canonical link declarations |

Empty alternative text is allowed for decorative images. A title inside an inline SVG does not count as a page title. Reference checks run after parsing so a link can point to an element further down the page. Documents with a base URL skip fragment checks because a fragment may resolve to another document.

## Use in a build

Pass one file, multiple paths or an exported directory. The directory scan includes .html and .htm files. Use UTF-8 input. The JSON report groups findings by file and includes the source line, a stable rule name and a short description.

```sh
python3 html_preflight.py public/ --json > preflight.json
```

| Exit | Meaning |
| --- | --- |
| 0 | All scanned pages passed these checks |
| 1 | At least one finding needs review |
| 2 | Invalid arguments, unreadable input or no HTML files |

A single H1 is an editorial convention here. These checks cover source markup only. They cannot establish accessibility compliance, search rankings, correct translations, visual contrast, runtime behaviour or the availability of remote URLs. Test the rendered pages with a keyboard and assistive technology too.

## Where the checks help

- **Energy directories** such as [Elek](https://www.elek.ro/) depend on labels that remain connected to search filters after translation.
- **Calculator interfaces** such as [FeuTex](https://feutex.com/) pair numeric inputs with units and descriptions.
- **Technical documentation** needs stable section links when headings change across releases.

These are examples of use cases. The included fixture is synthetic.

## Contribute

A useful bug report contains a minimal HTML snippet, the observed rule and the expected result. Include the Python version and remove customer data. Add a regression test with any parsing change.

[LiMiT engineering](https://github.com/LiMiT-Technologies) · [Project ecosystem](https://www.limit.ro/en/ecosystem/) · [Viorel Brisc](https://www.limit.ro/viorel-brisc.html)
