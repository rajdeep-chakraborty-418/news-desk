"""legal_pages.py: the Terms, Privacy, Code of Ethics and Takedown pages are built from templates + external_config/legal.json."""
import json
import tempfile
from pathlib import Path

import support
from support import TestCase

import config
import legal_pages


class LegalPagesTest(TestCase):
    def values(self, **kw):
        v = dict(config.load_legal(support.SAMPLE_CONFIG), site_name="Test Desk", operator="Acme Ltd", contact_email="legal@acme.example",
                 grievance_officer="A. Person", postal_address="Kolkata, India", courts="Kolkata, India")
        v.update(kw)
        return v

    def test_all_four_pages_are_built_complete_and_linked_together(self):
        out = Path(tempfile.mkdtemp())
        todo = legal_pages.build(out, self.values())
        self.assertEqual(todo, [])
        for key, title in legal_pages.PAGES:
            page = (out / "legal" / f"{key}.html").read_text(encoding="utf-8")
            self.assertIn(f"<title>{title} — Test Desk</title>", page)
            self.assertNotIn("{{", page)                                           # every token was replaced
            self.assertIn("Acme Ltd", page) if key in ("terms", "privacy") else None
            for other, _ in legal_pages.PAGES:
                self.assertIn(f'href="{other}.html"', page)                        # the footer navigation
        self.assertTrue((out / "legal" / "legal.css").exists())

    def test_unfilled_placeholders_are_flagged_on_the_page_and_reported(self):
        out = Path(tempfile.mkdtemp())
        todo = legal_pages.build(out, self.values(operator="[YOUR NAME]"))
        self.assertEqual(todo, ["operator"])
        self.assertIn('<mark class="todo">[YOUR NAME]</mark>', (out / "legal" / "privacy.html").read_text(encoding="utf-8"))

    def test_values_are_escaped_and_an_unknown_token_is_an_error(self):
        self.assertEqual(legal_pages.render("{{a}}", {"a": "<b>&"}), "&lt;b&gt;&amp;")
        with self.assertRaises(KeyError):
            legal_pages.render("{{missing}}", {"a": "x"})

    def test_the_real_config_has_every_token_the_templates_use(self):
        legal = config.load_legal()
        out = Path(tempfile.mkdtemp())
        legal_pages.build(out, legal)                                              # raises KeyError if a template needs a missing setting

    def test_the_pages_promise_nothing_about_legal_protection(self):
        text = " ".join((Path(legal_pages.ROOT) / "src" / "legal" / f"{k}.html").read_text(encoding="utf-8") for k, _ in legal_pages.PAGES).lower()
        for risky in ("immune", "100%", "cannot be sued", "fully protected", "legally compliant"):
            self.assertNotIn(risky, text)
