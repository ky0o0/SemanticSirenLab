import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from package import public_root_file
class RootPackagingPrivacyTest(unittest.TestCase):
    def test_local_json_and_backup_status_are_not_source_assets(self):
        for name in ('local.json','credentials.json','private-settings.json','BACKUP_STATUS.json'):
            self.assertFalse(public_root_file(Path(name)))
    def test_only_public_root_metadata_and_dependencies_are_allowed(self):
        for name in ('AUTOMATION_STATUS.json','RELEASE_SOURCE.json','requirements-inference.txt','README.md','Start.cmd'):
            self.assertTrue(public_root_file(Path(name)))
        self.assertFalse(public_root_file(Path('personal-notes.txt')))
if __name__=='__main__':unittest.main()
