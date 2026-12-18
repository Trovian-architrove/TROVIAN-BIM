import unittest, demo, ast
from pathlib import Path
from trv_rules import *

class Release(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(checked_mm('900,500,1200'),[900,500,1200])
    def test_invalid(self):
        for bad in ['0,3,4','nan,10,1','-1,9,9','9,9','1,2,inf']:
            self.assertRaises(ValueError,checked_mm,bad)
    def test_sequence(self):
        self.assertEqual(sequence('A-,099',2),['A-099','A-100'])
    def test_collision(self):
        self.assertRaises(ValueError,unique,['D01'],[' d01 '])
    def test_dupe(self):
        self.assertRaises(ValueError,unique,['a','A'],[])
    def test_merge(self):
        self.assertEqual(len(slots([[(0,'a'),(1,'b')]]*2)),2)
    def test_overlap(self):
        self.assertRaises(ValueError,slots,[[(0,'a'),(2,'b')],[(1,'c'),(3,'d')]])
    def test_chain(self):
        self.assertEqual(len(slots([[(0,1),(1,2)],[(1,2),(2,3)]])),3)
    def test_bundles(self):
        root=Path('TROVIAN.extension')
        commands=list(root.glob('**/*.pushbutton'))
        self.assertEqual(len(commands),21)
        source=(root/'lib/trv_suite.py').read_text(encoding='utf8')
        for p in commands:
            for name in ['icon.png','icon.dark.png']:
                self.assertEqual((p/name).read_bytes()[16:24],b'\0\0\0 \0\0\0 ')
            tree=ast.parse((p/'script.py').read_text())
            if 'from trv_suite' in (p/'script.py').read_text():
                key=tree.body[-1].value.args[0].value
                dispatch=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='commands')
                keys={kw.arg for kw in dispatch.value.keywords}
                if "if key=='configure': return configure()" in source: keys.add('configure')
                self.assertIn(key,keys)
