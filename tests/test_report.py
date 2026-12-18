import csv, unittest, tempfile
from pathlib import Path
from demo import load, export
from trovian import review

class TestReview(unittest.TestCase):
    def setUp(self):
        self.data = load()
        self.s = self.data['sheets'][0]
    def test_schedule(self):
        self.assertEqual([r['status'] for r in review(self.data['sheets'],'Sheets')],['Clear','Review','Fix','Clear'])
    def test_rooms(self):
        rows=list(review(self.data['rooms'],'Rooms'))
        self.assertEqual(sum('Repeated' in r['findings'] for r in rows),2)
        self.assertIn('Unplaced',rows[3]['findings'])
        self.assertIn('Zero area',rows[4]['findings'])
    def test_blank(self):
        self.assertEqual(next(review([dict(self.s,number='  ')],'Sheets'))['status'],'Fix')
    def test_order(self):
        rows=[dict(self.s,number=n) for n in ['A10','A2']]
        self.assertEqual(next(review(rows,'Sheets'))['number'],'A2')
    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            self.s['name']=' =1+1'
            self.data['project']='<script>alert(1)</script>'
            p=Path(export(d,**self.data))
            self.assertNotIn('<script>alert',p.read_text(encoding='utf8'))
            with (p.parent/'Sheets.csv').open(encoding='utf-8-sig') as f:
                self.assertEqual(next(csv.DictReader(f))['Name'],"'=1+1")
            self.assertNotEqual(str(p),export(d,**self.data))
    def test_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(Path(export(d,'Empty',[],[])).exists())
