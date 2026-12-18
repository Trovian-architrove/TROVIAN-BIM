"""Exercise command boundaries with simulated Revit transactions."""
import os,sys,unittest,importlib,tempfile
from unittest.mock import MagicMock,patch
from pathlib import Path
import demo

class Adapter(unittest.TestCase):
    def setUp(self):
        fake=MagicMock()
        api=MagicMock()
        api.OperationCanceledException=RuntimeError
        scope=patch.dict(sys.modules,{'pyrevit':fake,'Autodesk':MagicMock(),'Autodesk.Revit':MagicMock(),'Autodesk.Revit.Exceptions':api})
        scope.start()
        self.addCleanup(scope.stop)
        with patch.dict(os.environ,{'APPDATA':'.'}):
            self.s=importlib.import_module('trv_suite')
        self.s.doc=MagicMock()
        self.t=fake.DB.Transaction.return_value
        self.t.Start.return_value=fake.DB.TransactionStatus.Started
        self.t.Commit.return_value=fake.DB.TransactionStatus.Committed
        self.bar=fake.forms.ProgressBar.return_value.__enter__.return_value
        self.bar.cancelled=False

    def test_apply(self):
        out=[]
        self.s.apply('Test',[1,2],out.append)
        self.assertEqual(out,[1,2])
        self.t.Commit.assert_called_once()
        self.t.Dispose.assert_called_once()

    def test_rollback(self):
        self.t.GetStatus.return_value=self.s.DB.TransactionStatus.Started
        with self.assertRaises(ValueError):
            self.s.apply('Test',['1','bad'],int)
        self.t.RollBack.assert_called_once()
        self.t.Commit.assert_not_called()

    def test_cancel(self):
        self.bar.cancelled=True
        self.t.GetStatus.return_value=self.s.DB.TransactionStatus.Started
        with self.assertRaises(self.s.Cancel): self.s.apply('Test',[1],int)
        self.t.RollBack.assert_called_once()

    def test_decline(self):
        self.s.forms.alert.return_value=False
        with self.assertRaises(self.s.Cancel): self.s.apply('Test',[1],int)
        self.t.Start.assert_not_called()

    def test_export(self):
        with tempfile.TemporaryDirectory() as d,patch.object(os,'startfile',create=True):
            self.s.forms.pick_folder.return_value=d
            self.s.doc.Title='Sample'
            self.s.report([('Items',['ID','Name'],[[1,'<test>']])],'Test')
            self.assertIn('&lt;test&gt;',next(Path(d).rglob('Index.html')).read_text())
