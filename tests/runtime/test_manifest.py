import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.verify_manifest import NAME, verify


class ManifestTests(unittest.TestCase):
    def test_exact_tracked_coverage_and_no_symlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            def git(*args):
                subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True)
            git('init')
            (root/'source.txt').write_bytes(b'fixture')
            (root/NAME).write_text(json.dumps({'source.txt':hashlib.sha256(b'fixture').hexdigest()}))
            git('add',NAME,'source.txt')
            self.assertEqual(verify(root,strict_tracked=True),1)
            (root/'local.txt').write_text('local only')
            self.assertEqual(verify(root,strict_tracked=True),1)
            git('add','local.txt')
            with self.assertRaisesRegex(ValueError,'Tracked files and manifest differ'):
                verify(root,strict_tracked=True)
            (root/'source.txt').unlink()
            (root/'source.txt').symlink_to(root/'local.txt')
            with self.assertRaisesRegex(ValueError,'Manifest mismatch'):
                verify(root)
