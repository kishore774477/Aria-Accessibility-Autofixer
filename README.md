# Aria — Accessibility Auto-Fixer

**Day 21 of 30 (light build, end of Week 3)** — scans HTML for WCAG 2.1-inspired issues, generates
real fixes, and re-scans the fixed HTML to verify them actually resolve — not just claims to fix them.

Open: http://127.0.0.1:8300 · API docs: http://127.0.0.1:8300/docs

## What makes it different

| | A typical "a11y linter" | Aria |
|---|---|---|
| Fixes | Flags issues only | Generates and applies real fixes, as surgical patches on the original HTML (no reserialization) |
| Contrast | A threshold check | The real WCAG relative-luminance formula, and a fix that is verified to survive hex-color rounding |
| Honesty about fixes | Implied all fixes are equally good | Contrast fixes are mathematically exact; alt-text/label/title fixes are explicitly labeled placeholders needing human review |
| Does it actually work? | Not re-verified | Every fix is re-scanned on the fixed HTML; the dashboard's own held-out sweep reports the real resolution rate |

## What you build (per the plan card)

- `aria/parser.py` — a position-tracked wrapper around Python's stdlib `html.parser`, keeping exact
  source byte offsets so fixes are surgical string patches, never a reformatting reserialization.
- `aria/checks.py` — 7 WCAG 2.1-inspired checks: missing alt text, unlabeled form inputs, low
  contrast, empty links/buttons, missing page language, missing title, and heading-level skips.
- `aria/contrast.py` — the real WCAG relative-luminance contrast formula, plus a binary-search fix
  that finds the nearest passing color.
- `aria/fixer.py` — generates and applies the fixes, each honestly labeled fixed-vs-needs-review.
- `aria/evaluate.py` — detection precision/recall and fix-resolution-rate on bundled sample pages
  with hand-labeled ground truth.

## Quickstart

```powershell
start.bat
```
or
```powershell
cd "Aria-Accessibility-Autofixer"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

## Run the tests

```powershell
python -m pytest -q
```
58 tests covering the position-tracked parser, the exact WCAG contrast math (verified against the
one pair with a provably exact answer: black on white = 21.0), every check, the fixer (including
that untouched markup survives byte-for-byte and that fixes don't corrupt each other's offsets when
several apply to the same page), the evaluation sweep, and the API.

## What this project found, including the parts that were less clean than hoped

- **A real bug: the dashboard itself had a reflected-markup hole.** Issue messages quote a snippet
  of the offending markup for context (e.g. `<img src="photo.jpg"> has no alt attribute`). An early
  version of the dashboard inserted that message directly via `innerHTML` — so the browser parsed
  the quoted `<img>` tag as a real element and actually fetched the image. Caught by watching the
  browser's own network log during verification, not by a test. This is exactly the kind of mistake
  an accessibility/security-conscious review should catch: untrusted-shaped text (even text this
  project itself generated from scanned HTML) must never go into `innerHTML` unescaped. Fixed with a
  single `escapeHtml()` helper applied everywhere dynamic text is rendered in `web/app.js`.
- **The contrast auto-fix initially failed its own re-scan.** The binary search found a floating-point
  RGB value that passed the 4.5:1 threshold, but rounding that value to the nearest whole-number hex
  color (`#767676` has to be integers) pushed the *actual* achieved ratio back below 4.5:1 — so the
  "fixed" color still failed when re-scanned. Fixed by searching with a small buffer above the
  target and, if rounding still falls short, nudging one color-channel step further in the same
  direction until the *rounded* color provably passes — verified in
  `tests/test_contrast.py::test_darken_fix_actually_meets_threshold_after_rounding_to_hex`.
- **`#767676` on white, the fix converges to, is the same "just passes AA" gray commonly cited in
  accessibility references** — a nice independent sanity check that the math is right, not just
  internally consistent.

## Limitations

- **This is static HTML analysis, not a real browser + axe-core pipeline** (the plan card's
  suggested stack). There is no CSS cascade resolution, no JavaScript-rendered content, and only
  inline `style` attribute colors are checked for contrast — a real page's computed styles from
  external stylesheets are invisible to this tool. This was a deliberate scope decision for a light
  build, not an oversight.
- **Alt-text, label and title fixes are placeholders**, not real content. They make the automated
  check pass but still need a human to write something actually descriptive — the dashboard labels
  every such fix "needs human review," and the contrast fix (the one case with a single objectively
  correct answer) is the only one marked "verified."
- **The quote-aware tag-end scanner is simple**, not a full HTML5 tokenizer — it handles the common
  case (single/double-quoted attribute values) but not every edge case a browser's real parser would.
- **Heading-level skips are detected but never auto-fixed** — restructuring heading levels requires
  understanding the page's actual information hierarchy, which a static tool can't infer.
- **The held-out accuracy numbers are measured on 3 bundled sample pages this project wrote**, not an
  external or adversarial test corpus.
