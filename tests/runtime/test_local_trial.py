import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import local_trial


class LocalTrialTests(unittest.TestCase):
    def test_failed_preflight_creates_no_trial(self):
        with tempfile.TemporaryDirectory() as temp:
            def execute(argv,env,*,capture=False):
                if argv[0]=='node':
                    return subprocess.CompletedProcess(argv,0,stdout='v24.0.0')
                raise subprocess.CalledProcessError(1,argv)
            with patch.object(local_trial,'execute',side_effect=execute):
                with self.assertRaises(subprocess.CalledProcessError):
                    local_trial.local_trial(run_fixture=True,trial_parent=temp)
            self.assertEqual(list(Path(temp).iterdir()),[])

    def test_only_explicit_fixture_after_preflight_and_private_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            commands=[]
            def execute(argv,env,*,capture=False):
                argv=list(map(str,argv))
                commands.append(argv)
                self.assertNotIn('OPENCODE_API_KEY',env)
                self.assertNotIn('POTATO_OPENCODE_PASSWORD',env)
                if argv[0]=='node':
                    return subprocess.CompletedProcess(argv,0,stdout='v24.0.0')
                if '--directory' in argv:
                    root=Path(argv[argv.index('--directory')+1])
                    self.assertEqual(root.parent.stat().st_mode & 0o777,0o700)
                    (root/'result').mkdir(parents=True)
                    for name in ('result.json','evidence.json'):
                        (root/'result'/name).write_text('{}')
                if 'status' in argv:
                    return subprocess.CompletedProcess(argv,0,stdout=json.dumps({
                        'state':'DONE','task_status':'DONE','provider_mode':'synthetic',
                        'unresolved_effects':[],'lease_id':None,'grant':{'status':'REVOKED'}}))
                return subprocess.CompletedProcess(argv,0)
            with patch.object(local_trial,'execute',side_effect=execute),patch.dict(os.environ,{
                    'OPENCODE_API_KEY':'fixture','POTATO_OPENCODE_PASSWORD':'fixture'}):
                local_trial.local_trial(install=True,run_fixture=True,trial_parent=temp)
            self.assertIn('--verify',commands[1])
            self.assertIn('--install',commands[1])
            self.assertEqual(commands[2][-2:],['--adapter','opencode-v2-fixture'])
            self.assertEqual(len(commands),6)
