import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
import setup_aw as aw


class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / "stage"
        self.stage.mkdir()
        for name in aw.FILES:
            (self.stage / name).write_text("new")
        patches = patch.multiple(aw, BIN=self.root/"bin", UNITS=self.root/"units",
                                 STATE=self.root/"state", HOME=self.root)
        patches.start()
        self.addCleanup(patches.stop)
        for name in ("system", "ready", "progress"):
            mock = patch.object(aw, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.system.return_value = False
        sock = patch.object(aw.socket, "socket")
        sock.start().return_value.__enter__.return_value.connect_ex.return_value = 111
        self.addCleanup(sock.stop)

    def test_install_update_remove(self):
        aw.deploy(self.stage, True)
        self.ready.assert_called_once()
        self.assertFalse(any("enable" in c.args for c in self.system.call_args_list))
        service = aw.UNITS/"aw-server-rust.service"
        self.assertIn("127.0.0.1", service.read_text())
        old = service.read_text()+"\n# custom"
        service.write_text(old)
        history = self.root/"history.db"
        history.write_text("keep")
        aw.deploy(self.stage, False)
        self.assertEqual(service.read_text(),old)
        aw.remove()
        self.assertEqual(history.read_text(),"keep")
        self.assertFalse(any(aw.BIN.iterdir()))
        self.assertFalse(any(aw.UNITS.iterdir()))

    def test_rollback(self):
        aw.BIN.mkdir()
        old = aw.BIN/"aw-sync"
        old.write_text("old")
        self.ready.side_effect = ValueError("failure")
        with self.assertRaises(ValueError):
            aw.deploy(self.stage, True)
        self.assertEqual(old.read_text(),"old")
        self.assertFalse((aw.UNITS/aw.TARGET).exists())

    def test_unrelated_unit(self):
        aw.UNITS.mkdir()
        (aw.UNITS/"aw-sync.service").write_text("external")
        for call in (aw.remove, lambda: aw.deploy(self.stage, True)):
            with self.assertRaises(ValueError):
                call()
        self.system.assert_not_called()

    def test_bad_digest(self):
        data=io.BytesIO(b"wrong")
        data.geturl=lambda: aw.URL
        with patch.object(aw.urllib.request,"urlopen",return_value=data), patch.object(aw,"SIZE",5):
            with self.assertRaises(ValueError):
                aw.download(self.root/"bad.zip")

    def test_zip_allowlist(self):
        path=self.root/"test.zip"
        with zipfile.ZipFile(path,"w") as z:
            for name in aw.FILES:
                z.writestr("activitywatch/aw-server-rust/"+name,"expected")
            z.writestr("../bad","bad")
        aw.extract(path,self.stage)
        self.assertFalse((self.root/"bad").exists())
        self.assertEqual((self.stage/"aw-sync").read_text(),"expected")
