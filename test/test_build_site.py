"""build_site.py: assembles the published folder from src/web plus the sample configuration."""
import json
import os
from unittest import mock

import support
from support import TestCase, write_config

import build_site
import config


class BuildSiteTest(TestCase):
    def test_writes_the_pages_and_the_three_data_files(self):
        n_sections, n_papers, out = build_site.build(self.tmp / "site")
        self.assertEqual((n_sections, n_papers), (7, 4))
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["backdrop.css", "backdrop.js", "backgrounds.json", "cards.css", "index.html", "layout.css", "layout.js", "legal", "newspaper-list", "pagepic.css", "pagepic.js", "papers.json", "refreshinfo.js", "sections.json", "settings.json", "slideshow.css", "slideshow.js"])
        self.assertEqual((out / "index.html").read_bytes(), (support.SRC / "web" / "index.html").read_bytes())
        for name in ("cards.css", "layout.css", "layout.js"):                                                   # the layout module ships with the page
            self.assertEqual((out / name).read_bytes(), (support.SRC / "web" / name).read_bytes())
        self.assertEqual((out / "newspaper-list" / "index.html").read_bytes(),
                         (support.SRC / "web" / "newspaper-list" / "index.html").read_bytes())      # served at .../newspaper-list/

    def test_sections_json_for_the_page(self):
        build_site.build(self.tmp / "site")
        secs = json.loads((self.tmp / "site" / "sections.json").read_text())
        self.assertEqual([s["key"] for s in secs], ["home", "india", "world", "sports", "showbiz", "defence", "money"])
        self.assertEqual(secs[0], {"key": "home", "label": "Home News", "color": {"light": "#b0123a", "dark": "#ff7a9a"}})
        self.assertTrue(all(set(s) - {"slideshow"} == {"key", "label", "color"} for s in secs))

    def test_papers_json_for_the_dropdown(self):
        build_site.build(self.tmp / "site")
        papers = json.loads((self.tmp / "site" / "papers.json").read_text())
        self.assertEqual([p["name"] for p in papers], ["Alpha Times", "Beta Post", "Gamma Wire", "Gazette Home"])
        self.assertEqual(papers[0]["names"], ["Alpha Times"])

    def test_settings_json_for_the_page(self):
        build_site.build(self.tmp / "site")
        st = json.loads((self.tmp / "site" / "settings.json").read_text())
        self.assertEqual(st["request_topic"], "test-topic-abc")
        self.assertEqual(st["default_hours"], 24)
        self.assertEqual(st["article_counts"], [50, 150, 250])
        self.assertEqual([r["label"] for r in st["time_ranges"]], ["Six hours", "One day", "Three days", "One week"])

    def test_follows_the_config_folder(self):
        small = {"sections": [support.SAMPLE_SECTIONS["sections"][2]]}
        d = write_config(self.tmp / "cfg", sections=small, newspapers=support.SAMPLE_NEWSPAPERS[2:3])
        with mock.patch.dict(os.environ, {"NEWSDESK_CONFIG_DIR": str(d)}):
            n_sections, n_papers, _ = build_site.build(self.tmp / "site")
        self.assertEqual((n_sections, n_papers), (1, 1))

    def test_bad_configuration_raises_before_writing_anything(self):
        bad = json.loads(json.dumps(support.SAMPLE_NEWSPAPERS)); bad[0]["homepage"] = "nope"
        d = write_config(self.tmp / "cfg", newspapers=bad)
        with mock.patch.dict(os.environ, {"NEWSDESK_CONFIG_DIR": str(d)}), self.assertRaises(config.ConfigError):
            build_site.build(self.tmp / "site")
        self.assertFalse((self.tmp / "site" / "sections.json").exists())

    def test_layout_code_lives_in_its_own_module(self):
        page = (support.SRC / "web" / "index.html").read_text()
        js = (support.SRC / "web" / "layout.js").read_text()
        css = (support.SRC / "web" / "layout.css").read_text()
        self.assertIn('href="layout.css"', page); self.assertIn('src="layout.js"', page)
        for gone in (".hpanel", ".panels", "function openSection", "function setMax", "rcnd-height"):
            self.assertNotIn(gone, page, gone)                       # moved out of the page
        for name in ("openSection", "applyMode", "setMax"):
            self.assertIn(name, js.split("return {")[-1])           # the module's whole interface
        self.assertIn(".hpanel.max", css)
        cards = (support.SRC / "web" / "cards.css").read_text()
        self.assertIn('href="cards.css"', page)
        for moved in ("a.tile", ".thumb", ".fcard", ".badge"):
            self.assertIn(moved, cards, moved); self.assertNotIn(moved, page.split("<script")[0], moved)       # card styling lives in its own file

    def test_rebuilding_overwrites_cleanly(self):
        build_site.build(self.tmp / "site"); build_site.build(self.tmp / "site")
        self.assertEqual(len(list((self.tmp / "site").iterdir())), 17)

    def test_the_page_itself_has_no_built_in_sections_or_refresh_choices(self):
        page = (support.SRC / "web" / "index.html").read_text()
        for leftover in ("Bengali News", "Geo Politics", "--c-india", "Last 6 hours", "Last 90 days", 'value="1000"', "rcnd-d6930e74"):
            self.assertNotIn(leftover, page, f"{leftover!r} should come from external_config, not the page")
        for fetch in ("sections.json", "settings.json", "news.json"):
            self.assertIn(fetch, page)
        self.assertNotIn("papers.json", page)                        # the newspaper list belongs to the newspaper-list page
        sub = (support.SRC / "web" / "newspaper-list" / "index.html").read_text()
        for fetch in ("../papers.json", "../news.json"):
            self.assertIn(fetch, sub)


class PagePictureTest(TestCase):
    def test_every_page_loads_the_picture_module_and_the_pictures_are_published(self):
        d = write_config(self.tmp / "cfg")
        (d / "page_picture").mkdir()
        (d / "page_picture" / "picture.jpg").write_bytes(b"jpg")
        (d / "page_picture" / "picture_hd.png").write_bytes(b"png")
        with mock.patch.dict(os.environ, {"NEWSDESK_CONFIG_DIR": str(d)}):
            out = build_site.build(self.tmp / "site")[2]
        self.assertEqual((out / "page_picture" / "picture_hd.png").read_bytes(), b"png")
        self.assertTrue((out / "pagepic.js").is_file() and (out / "pagepic.css").is_file())
        for page in ("index.html", "newspaper-list/index.html", "legal/terms.html", "legal/privacy.html"):
            text = (out / page).read_text()
            self.assertIn("pagepic.js", text, page)
            self.assertIn("pagepic.css", text, page)
