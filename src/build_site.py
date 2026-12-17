#!/usr/bin/env python3
"""Assemble the site/ folder that gets published: the page from src/web/, plus the lists the page reads at load time,
generated from external_config/ (sections.json -> site/sections.json, newspaper_sections/*.json -> site/papers.json, settings.json -> site/settings.json, backgrounds/<place>/ images -> site/backgrounds/ + backgrounds.json).
fetch_news.py then adds site/news.json.   Usage: python3 src/build_site.py [output_dir]"""
import json
import shutil
import sys
from pathlib import Path

import backgrounds
import legal_pages
import config
import settings

ROOT = Path(__file__).resolve().parent.parent


def build(out_dir=None, web_dir=None):
    out = Path(out_dir or ROOT / "site")
    web = Path(web_dir or ROOT / "src" / "web")
    sections = config.load_sections()
    newspapers = config.load_newspapers(sections)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(web, out, dirs_exist_ok=True)          # the page and its sub-pages (e.g. newspaper-list/)
    st = settings.load_settings()
    (out / "settings.json").write_text(json.dumps(settings.public_settings(st), separators=(",", ":")))
    papers = config.public_newspapers(newspapers)
    (out / "sections.json").write_text(json.dumps(config.public_sections(sections), ensure_ascii=False, separators=(",", ":")))
    (out / "papers.json").write_text(json.dumps(papers, ensure_ascii=False, separators=(",", ":")))
    bg = config.config_dir() / "page_background"                   # the page background picture (external_config/page_background/)
    if bg.is_dir():
        shutil.copytree(bg, out / "page_background", dirs_exist_ok=True)
    backgrounds.build(out, {s["key"] for s in sections})     # image sets from external_config/backgrounds/
    todo = legal_pages.build(out, config.load_legal())          # Terms, Privacy, Code of Ethics, Takedown from src/legal/ + external_config/legal.json
    if todo:
        print("WARNING: external_config/legal.json still has placeholders to fill in: " + ", ".join(todo))
    return len(sections), len(papers), out


if __name__ == "__main__":
    try:
        n_sections, n_papers, out = build(sys.argv[1] if len(sys.argv) > 1 else None)
    except config.ConfigError as e:
        sys.exit(f"Configuration error: {e}")
    print(f"{n_sections} sections, {n_papers} newspapers in the dropdown -> {out}")
