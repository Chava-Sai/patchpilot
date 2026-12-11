from html.parser import HTMLParser
from pathlib import Path
import unittest

class DocumentStructure(HTMLParser):
    def __init__(self):super().__init__();self.tags=[]
    def handle_starttag(self,tag,attrs):self.tags.append(tag)

class PublicDocumentTests(unittest.TestCase):
    def test_guides_preserve_semantic_heading_hierarchy(self):
        for slug in ('project-guide','project-status','testing-guide','research-report'):
            with self.subTest(page=slug):
                doc=DocumentStructure();doc.feed((Path('frontend/public')/(slug+'.html')).read_text())
                self.assertEqual(doc.tags.count('h1'),1)
                self.assertGreater(doc.tags.count('h2'),1)
                self.assertNotIn('h',doc.tags)
