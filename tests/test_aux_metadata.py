import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from clean_aux_metadata import clean
class AuxiliaryMetadataTest(unittest.TestCase):
    def project(self,root,versions):
        (root/'vendor').mkdir();(root/'vendor/yamnet-manifest.json').write_text('{}');(root/'requirements-yamnet-lock.txt').write_text('example==1.0\n');site=root/'.venv-yamnet/Lib/site-packages';site.mkdir(parents=True)
        (site/'example.py').write_text('PINNED_PACKAGE_CODE')
        for version in versions:
            d=site/('example-'+version+'.dist-info');d.mkdir();(d/'METADATA').write_text('Name: example\nVersion: '+version+'\n')
        return site
    def test_quarantines_only_duplicate_metadata_and_records_old_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);site=self.project(root,['1.0','2.0']);result=clean(root)
            self.assertEqual(result['moved'][0]['stale_version'],'2.0');self.assertTrue((root/result['moved'][0]['quarantine']/'METADATA').is_file());self.assertEqual((site/'example.py').read_text(),'PINNED_PACKAGE_CODE');self.assertTrue((site/'example-1.0.dist-info').is_dir());self.assertEqual(clean(root)['moved'],[])
    def test_missing_pinned_version_does_not_hide_installed_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);site=self.project(root,['2.0']);self.assertEqual(clean(root)['moved'],[]);self.assertTrue((site/'example-2.0.dist-info').is_dir())
if __name__=='__main__':unittest.main()
