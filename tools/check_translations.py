"""List English text on the site that has no Chinese or Spanish translation yet.

    python tools/check_translations.py

Run it after changing any words on a page. It compares the text in the HTML files, and the
strings the page scripts pass to t(), with the words files each page loads.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATTRIBUTES = ("alt", "aria-label", "title")  # the same ones as in assets/lang.js
VOID = {"meta", "link", "img", "input", "br", "hr"}
STRING = r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\""


def clean(text):
    return " ".join(text.split())


def words_in(script):
    """The entries of every addWords({...}) call in a script. Each call holds plain JSON."""
    words = {}
    for block in re.findall(r"^addWords\((\{.*?^\})\);", script.read_text(encoding="utf-8"), re.S | re.M):
        words.update(json.loads(block))
    return words


def strings_in(script):
    code = script.read_text(encoding="utf-8")
    parts = re.findall(r"\bt\((?:" + STRING + ")", code)
    for items in re.findall(r"\[([^\[\]]*)\]\.map\(t\)", code):
        parts += re.findall(STRING, items)
    return [re.sub(r"\\(.)", r"\1", a or b) for a, b in parts]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path, self.texts, self.scripts, self.open = path, [], [], []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == "script" and "src" in attributes:
            self.scripts.append(self.path.parent / attributes["src"].split("?")[0])
        if tag not in VOID:
            # Text inside an element with its own lang is meant to stay as it is.
            self.open.append((tag, tag in ("script", "style") or (tag != "html" and "lang" in attributes)))
        if not any(skip for _, skip in self.open):
            self.texts += [attributes[a] for a in ATTRIBUTES if attributes.get(a)]
            if attributes.get("name") == "description":
                self.texts.append(attributes["content"])

    def handle_startendtag(self, tag, attributes):
        self.handle_starttag(tag, attributes)
        if tag not in VOID:
            self.open.pop()

    def handle_endtag(self, tag):
        while self.open and self.open.pop()[0] != tag:
            pass

    def handle_data(self, text):
        if not any(skip for _, skip in self.open):
            self.texts.append(text)


def main():
    missing = 0
    for path in sorted(ROOT.rglob("*.html")):
        if "sources" in path.relative_to(ROOT).parts:
            continue
        page = Page(path)
        words, texts = {}, list(page.texts)
        for script in page.scripts:
            if script.name != "predictions.js":
                words.update(words_in(script))
                texts += strings_in(script)
        wanted = dict.fromkeys(clean(text) for text in texts)
        for text in wanted:
            if re.search(r"[^\W\d_]{2}", text) and not all(words.get(text, [])[:2] or [""]):
                print(f"{path.relative_to(ROOT)}: {text}")
                missing += 1
    print(f"{missing} missing" if missing else "Everything is translated.")
    sys.exit(bool(missing))


if __name__ == "__main__":
    main()
