"""Build script-free public guides from readable repository templates."""
from html import escape
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TITLES={'project-guide':'How PatchPilot works','project-status':'Project completion audit',
        'testing-guide':'Test PatchPilot','research-report':'Frozen real-issue evaluation'}


def build():
    public=ROOT/'frontend/public';templates=ROOT/'docs/public'
    public.mkdir(parents=True,exist_ok=True)
    (public/'project-docs.css').write_text((templates/'project-docs.css').read_text())
    for slug,title in TITLES.items():
        body=(templates/(slug+'.html')).read_text()
        page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{escape(title)} — PatchPilot project documentation."><title>{escape(title)} — PatchPilot</title><link rel="stylesheet" href="/project-docs.css"><link rel="icon" href="/favicon.svg"></head><body><header><a href="/">PatchPilot</a><a href="/#workbench">Inspect a repair</a></header><main><h1>{title}</h1>{body}</main><footer><a href="/">Return to PatchPilot</a></footer></body></html>'''
        (public/(slug+'.html')).write_text(page)
    print('Built four public project and research pages.')

if __name__=='__main__':build()
