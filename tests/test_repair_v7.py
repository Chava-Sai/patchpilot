import hashlib
import json
import unittest
from patchpilot.repair_v7 import apply_blocks,blocks_for,valid_probe,structured_patch


class BlockRepairTests(unittest.TestCase):
    def setUp(self):
        self.path='sympy/a.py'
        self.source='def a():\n    return 1\n\ndef b():\n    return 2\n'
        self.sources={self.path:self.source}
        sha=hashlib.sha256(self.source.encode()).hexdigest()
        self.blocks=[dict(id=0,path=self.path,start=1,end=2,sha256=sha),
                     dict(id=1,path=self.path,start=4,end=5,sha256=sha)]

    def test_two_replacements_preserve_original_coordinates(self):
        raw='REPLACE 0\ndef a():\n    x = 3\n    return x\nEND_REPLACE\nREPLACE 1\ndef b():\n    return 4\nEND_REPLACE'
        patch=apply_blocks(raw,self.sources,self.blocks)
        self.assertIn('+    return 4',patch)
        self.assertIn('+    x = 3',patch)

    def test_reject_partial_repeated_unknown_or_invalid_code(self):
        for raw in ['REPLACE 0\ndef a():','REPLACE 3\nx=1\nEND_REPLACE',
                    'REPLACE 0\nbroken(\nEND_REPLACE',
                    'REPLACE 0\nx=1\nEND_REPLACE\nREPLACE 0\nx=2\nEND_REPLACE']:
            with self.subTest(raw=raw),self.assertRaises((ValueError,SyntaxError)):
                apply_blocks(raw,self.sources,self.blocks)

    def test_source_binding(self):
        with self.assertRaisesRegex(ValueError,'drift'):
            apply_blocks('REPLACE 0\nx=1\nEND_REPLACE',{self.path:self.source+'\n'},self.blocks)

    def test_class_properties_are_available_for_missing_member(self):
        source='class A:\n    def expr(self):\n        return self.x\n\n    def solve(self):\n        return self.x\n'
        ranking=[dict(path=self.path,symbols=[dict(name='A',kind='ClassDef',start=1,end=6,score=50),
            dict(name='A.solve',kind='FunctionDef',start=5,end=6,score=40),
            dict(name='A.expr',kind='FunctionDef',start=2,end=3,score=1)])]
        blocks=blocks_for({self.path:source},ranking,[dict(path=self.path,symbol='A')])
        self.assertEqual(blocks[0]['symbol'],'A.expr')
        self.assertEqual(len(blocks),2)

    def test_real_reproduction_syntax_and_restricted_imports(self):
        self.assertTrue(valid_probe('from sympy import *\ntry:\n    x=Symbol("x")\nexcept ValueError:\n    assert False\nassert x==x'))
        for code in ['import os\nassert True','assert open("x")','from pathlib import Path\nassert True','x=1','assert (1).__class__']:
            self.assertFalse(valid_probe(code))

    def test_structured_edits_preserve_quotes_and_newlines(self):
        patch=structured_patch(json.dumps({'edits':[{'block':0,'replacement':"def a():\n    return 'ok'\n"}]}),self.sources,self.blocks)
        self.assertIn("+    return 'ok'",patch)
        self.assertEqual(structured_patch('{"edits":[]}',self.sources,self.blocks),'')
        with self.assertRaises(ValueError):
            structured_patch('{"edits":[{"block":-1,"replacement":"x"}]}',self.sources,self.blocks)
