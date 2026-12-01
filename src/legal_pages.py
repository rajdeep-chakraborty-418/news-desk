"""Builds the legal pages (Terms of Use, Privacy Policy, Code of Ethics, Copyright & Takedown) into site/legal/.

The texts are the templates in src/legal/*.html; the facts that belong to you (operator name, contact e-mail, grievance officer,
courts, takedown time ...) are in external_config/legal.json and replace the {{tokens}} in the templates. A value that still starts
with "[" is a placeholder: the page shows it highlighted and build_site.py prints a warning, so nothing goes live unnoticed.
Adding a page = adding a template here and one entry in PAGES."""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = [("terms", "Terms of Use"), ("privacy", "Privacy Policy"), ("ethics", "Code of Ethics"), ("takedown", "Copyright & Takedown")]
TOKEN = re.compile(r"\{\{(\w+)\}\}")


def placeholders(values):
    """The settings still left as a [PLACEHOLDER]."""
    return sorted(k for k, v in values.items() if isinstance(v, str) and v.startswith("["))


def render(template, values):
    """The template with {{token}} replaced by its value (escaped); an unfilled [placeholder] is wrapped in <mark class="todo">."""
    def put(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"legal template uses {{{{{key}}}}} but external_config/legal.json has no '{key}'")
        v = html.escape(str(values[key]))
        return f'<mark class="todo">{v}</mark>' if v.startswith("[") else v
    return TOKEN.sub(put, template)


def build(out_dir, values, template_dir=None):
    """Writes site/legal/<page>.html (+ legal.css); returns the list of settings still to fill in."""
    src = Path(template_dir or ROOT / "src" / "legal")
    out = Path(out_dir) / "legal"
    out.mkdir(parents=True, exist_ok=True)
    shell = (src / "_page.html").read_text(encoding="utf-8")
    nav = " · ".join(f'<a href="{key}.html">{title}</a>' for key, title in PAGES)
    for key, title in PAGES:
        body = render((src / f"{key}.html").read_text(encoding="utf-8"), values)
        page = render(shell.replace("{{title}}", title).replace("{{nav}}", nav).replace("{{body}}", body), values)
        (out / f"{key}.html").write_text(page, encoding="utf-8")
    (out / "legal.css").write_text((src / "legal.css").read_text(encoding="utf-8"), encoding="utf-8")
    return placeholders(values)
