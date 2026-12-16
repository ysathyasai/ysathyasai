"""Offline checks for the links and images rendered by the profile README."""

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.link = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a":
            self.link = values.get("href")
        elif tag == "img":
            self.images.append((self.link, values))

    def handle_endtag(self, tag):
        if tag == "a":
            self.link = None


class ProfileReadme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_social_icon_links_have_accessible_names(self):
        _, marker, tail = self.text.partition("Socials:</h1>")
        self.assertTrue(marker, "social section must exist")
        social, marker, _ = tail.partition("Tech Stack:</h1>")
        self.assertTrue(marker, "social section must end before tech stack")
        parser = Images()
        parser.feed(social)
        icons = [(link, img) for link, img in parser.images if link]
        self.assertTrue(icons, "no social icon links parsed")
        for link, img in icons:
            with self.subTest(link=link):
                self.assertTrue((img.get("alt") or "").strip())

    def test_relative_assets_exist(self):
        parser = Images()
        parser.feed(self.text)
        sources = {img.get("src", "") for _, img in parser.images}
        sources.update(re.findall(r'!\[[^\]\n]*\]\(\s*(\./[^)\s]+)', self.text))
        paths = {unquote(urlsplit(src).path) for src in sources if src.startswith("./")}
        self.assertTrue(paths, "no relative assets parsed")
        for path in paths:
            with self.subTest(asset=path):
                self.assertTrue((ROOT / path).is_file())


if __name__ == "__main__":
    unittest.main()
