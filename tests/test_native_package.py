import sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from package_native import package
class NativePackageTest(unittest.TestCase):
    def test_smoke_settings_excluded_but_public_runtime_kept(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);image=root/'image';(image/'app/.runtime').mkdir(parents=True);(image/'runtime/bin').mkdir(parents=True)
            (image/'app/.runtime/ui-settings.json').write_text('local private fixture');(image/'runtime/bin/java.exe').write_bytes(b'test fixture, not a runtime')
            out=root/'image.zip';package(image,out)
            with zipfile.ZipFile(out) as z:
                self.assertTrue(any(n.endswith('/runtime/bin/java.exe') for n in z.namelist()));self.assertFalse(any('/.runtime/' in n for n in z.namelist()))
    def test_visible_model_or_credential_blocks_package(self):
        for name,data in [('weights.pt',b'not real weights'),('note.txt',b'github_pat_'+b'x'*24)]:
            with self.subTest(name=name),tempfile.TemporaryDirectory() as d:
                image=Path(d)/'image';image.mkdir();(image/name).write_bytes(data)
                with self.assertRaises(ValueError):package(image,Path(d)/'blocked.zip')
    def test_destination_cannot_be_inside_image(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):package(root,root/'loop.zip')
if __name__=='__main__':unittest.main()
