"""Offline checks with synthetic inputs. No SDK or game required."""
import io, json, tempfile, tomllib, unittest, sys
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
import port, framebench


class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=self.root/'test data'
        self.src.mkdir()
        self.file=self.src/'fake.xex'
        self.file.write_bytes(b'fixture only')

    def test_inventory(self):
        a=port.snapshot(self.src)
        self.file.write_bytes(b'new contents')
        self.assertEqual(port.differences(a,port.snapshot(self.src)),['fake.xex'])

    def test_manifest_and_capture(self):
        dest=self.root/'test run'
        cfg=port.manifest('trial',self.file,dest,'0.10.0')
        entry=tomllib.loads(cfg.read_text())['entrypoint']
        self.assertEqual((dest/entry['file_path']).resolve(),self.file.resolve())
        with self.assertRaises(FileExistsError):port.manifest('trial',self.file,dest,'0.10.0')
        def simulated(argv,cwd,stdout,stderr):
            self.assertEqual(argv[1:],['codegen',cfg.name])
            stdout.write(b'example diagnostic\r\n')
            return port.subprocess.CompletedProcess(argv,7)
        with patch.object(port.subprocess,'run',side_effect=simulated), redirect_stdout(io.StringIO()):
            self.assertEqual(port.run(Path(sys.executable),cfg),7)
        ev=dest/'evidence'
        self.assertEqual((ev/'output.log').read_bytes(),b'example diagnostic\r\n')
        self.assertEqual(json.loads((ev/'result.json').read_text()),dict(exit_code=7,changed=[]))

    def test_output_scope(self):
        with self.assertRaises(ValueError):port.manifest('trial',self.file,self.src/'output','0.10.0')
        cfg=port.manifest('trial',self.file,self.root/'attempt','0.10.0')
        cfg.write_text(cfg.read_text().replace('generated/default','../../outside'))
        with self.assertRaises(ValueError):port.run(Path(sys.executable),cfg)

    def test_timing(self):
        path=self.root/'times.csv'
        ts=[1000000000+i*16666667 for i in range(181)]
        framebench.save_csv(path,ts)
        loaded=framebench.load_times(path)
        self.assertEqual(loaded,ts)
        self.assertAlmostEqual(framebench.summarize(loaded,60)['average_fps'],60,places=3)


if __name__=='__main__':unittest.main()
