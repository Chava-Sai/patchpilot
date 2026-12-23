"""Build script-free public guides from readable repository templates."""
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TITLES = {
    'project-guide': 'How PatchPilot works',
    'project-status': 'Project status',
    'testing-guide': 'Test PatchPilot',
    'research-report': 'Frozen issue studies',
}


def page_html(slug, body):
    title = TITLES[slug]
    headings = []

    def heading(match):
        label = match.group(1)
        anchor = re.sub('[^a-z0-9]+', '-', label.lower()).strip('-')
        if not anchor or any(key == anchor for key, _ in headings):
            raise ValueError(f'Invalid or repeated heading in {slug}: {label}')
        headings.append((anchor, label))
        return f'<h2 id="{anchor}">{label}</h2>'

    article = re.sub(r'<h2>([^<]+)</h2>', heading, body)
    toc = ''.join(f'<a href="#{key}">{label}</a>' for key, label in headings)
    related = ''.join(
        f'<a href="/{key}.html">{label}</a>'
        for key, label in TITLES.items() if key != slug)
    first, last = escape(title).rsplit(' ', 1)
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(title)} — PatchPilot project documentation.">
<title>{escape(title)} — PatchPilot</title>
<link rel="stylesheet" href="/project-docs.css"><link rel="icon" href="/favicon.svg">
</head><body>
<header id="top"><div class="bar">
<a class="brand" href="/"><img src="/favicon.svg" width="32" height="27" alt="">PatchPilot</a>
<a href="/#workbench">Inspect a repair →</a>
</div></header>
<main><h1>{first} <em>{last}</em></h1>
<div class="content">
<nav aria-label="Page sections">
<div class="index"><strong>On this page</strong>{toc}</div>
<details><summary>On this page</summary>{toc}</details>
</nav>
<article>{article}</article>
</div></main>
<footer><div class="bar">{related}<a href="#top">Back to top ↑</a></div></footer>
</body></html>"""


def build():
    public = ROOT / 'frontend/public'
    templates = ROOT / 'docs/public'
    public.mkdir(parents=True, exist_ok=True)
    (public / 'project-docs.css').write_text((templates / 'project-docs.css').read_text())
    for slug in TITLES:
        body = (templates / (slug + '.html')).read_text()
        (public / (slug + '.html')).write_text(page_html(slug, body))
    print('Built four public project and research pages.')


if __name__ == '__main__':
    build()
