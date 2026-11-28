import base64
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

PACK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('manage',PACK/'manage.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ManagementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hope 测试 ')
        self.root = Path(self.tmp.name).resolve()/'project with spaces 中文'
        self.root.mkdir()
        self.original = b'# Existing project\r\nKeep all rules.\r\n'
        (self.root/'AGENTS.md').write_bytes(self.original)

    def tearDown(self):
        self.tmp.cleanup()

    def run_action(self, action, package=PACK):
        return m.manage(action,self.root,package)

    def snapshot(self):
        return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_install_check_idempotent_uninstall(self):
        before = self.snapshot()
        self.run_action('install')
        installed = self.snapshot()
        self.assertIn('PASS',self.run_action('check'))
        self.assertIn('no changes',self.run_action('install'))
        self.assertEqual(installed,self.snapshot())
        self.run_action('uninstall')
        self.assertEqual(before,self.snapshot())

    def test_preserve_edits_outside_block_and_unmanaged_files(self):
        self.run_action('install')
        with (self.root/'AGENTS.md').open('ab') as f: f.write(b'\nLater user rule\n')
        extra = self.root/'.agents/skills/hope-part3-workflow/user.txt'
        extra.write_text('mine')
        self.run_action('uninstall')
        self.assertEqual((self.root/'AGENTS.md').read_bytes(),self.original+b'\nLater user rule\n')
        self.assertEqual(extra.read_text(),'mine')

    def test_override_entry(self):
        (self.root/'AGENTS.override.md').write_bytes(b'# Override')
        self.run_action('install')
        self.assertEqual((self.root/'AGENTS.md').read_bytes(),self.original)
        self.assertIn(m.BEGIN,(self.root/'AGENTS.override.md').read_text())
        self.run_action('uninstall')
        self.assertEqual((self.root/'AGENTS.override.md').read_bytes(),b'# Override')

    def test_new_entry_removed(self):
        (self.root/'AGENTS.md').unlink()
        self.run_action('install')
        self.run_action('uninstall')
        self.assertFalse((self.root/'AGENTS.md').exists())

    def test_edited_owned_file_blocks_without_mutation(self):
        self.run_action('install')
        (self.root/'.agents/skills/hope-part3-plan/SKILL.md').write_text('user edit')
        before = self.snapshot()
        for action in ['install','check','uninstall']:
            with self.assertRaises(ValueError): self.run_action(action)
            self.assertEqual(before,self.snapshot())

    def test_preexisting_collision_blocks(self):
        p = self.root/'.agents/skills/hope-part3-review/SKILL.md'
        p.parent.mkdir(parents=True)
        p.write_text('user skill')
        before = self.snapshot()
        with self.assertRaises(ValueError): self.run_action('install')
        self.assertEqual(before,self.snapshot())

    def test_entry_change_blocks(self):
        self.run_action('install')
        (self.root/'AGENTS.override.md').write_text('new override')
        before = self.snapshot()
        with self.assertRaises(ValueError): self.run_action('check')
        self.assertEqual(before,self.snapshot())

    def test_missing_skill_repaired_offline(self):
        self.run_action('install')
        before=self.snapshot()
        (self.root/'.agents/skills/hope-part3-tdd/SKILL.md').unlink()
        with self.assertRaises(ValueError): self.run_action('check')
        self.run_action('install')
        self.assertEqual(before,self.snapshot())

    def test_modified_block_refused(self):
        self.run_action('install')
        p=self.root/'AGENTS.md'
        p.write_bytes(p.read_bytes().replace(b'hope-part3-workflow/SKILL.md',b'custom/SKILL.md'))
        before=self.snapshot()
        with self.assertRaises(ValueError): self.run_action('uninstall')
        self.assertEqual(before,self.snapshot())

    def test_home_refused(self):
        with self.assertRaises(ValueError): m.manage('install',Path.home(),PACK)

    def test_existing_entry_mode_preserved(self):
        if m.os.name == 'nt': self.skipTest('POSIX mode assertion')
        p=self.root/'AGENTS.md'
        p.chmod(0o640)
        self.run_action('install')
        self.run_action('uninstall')
        self.assertEqual(p.stat().st_mode & 0o777,0o640)

    def test_corrupt_payload_blocks(self):
        altered = Path(self.tmp.name)/'altered'
        shutil.copytree(PACK,altered,ignore=shutil.ignore_patterns('__pycache__'))
        (altered/'payload/.agents/skills/hope-part3-review/SKILL.md').write_text('corrupt')
        before = self.snapshot()
        with self.assertRaises(ValueError): self.run_action('install',altered)
        self.assertEqual(before,self.snapshot())

    def test_upgrade_then_downgrade(self):
        self.run_action('install')
        before = self.snapshot()
        altered = Path(self.tmp.name)/'upgrade'
        shutil.copytree(PACK,altered,ignore=shutil.ignore_patterns('__pycache__'))
        manifest = json.loads((altered/'manifest.json').read_text())
        manifest['version']='3.0.1-test'
        rel='.agents/skills/hope-part3-review/SKILL.md'
        p=altered/'payload'/rel
        p.write_bytes(p.read_bytes()+b'\nTest revision.\n')
        manifest['files'][rel]=m.digest(p.read_bytes())
        (altered/'manifest.json').write_bytes(m.serialized(manifest))
        self.run_action('install',altered)
        self.assertIn('3.0.1-test',self.run_action('check'))
        self.run_action('install')
        self.assertEqual(before,self.snapshot())

    def test_symlink_rejected(self):
        external=Path(self.tmp.name)/'outside'
        external.mkdir()
        try: (self.root/'.agents').symlink_to(external,target_is_directory=True)
        except OSError: self.skipTest('OS did not authorize symlink creation')
        with self.assertRaises(ValueError): self.run_action('install')
        self.assertEqual(list(external.iterdir()),[])

    def test_path_allowlist(self):
        for rel in ['../x','.agents/../x','/tmp/x','.agents/skills/hope-part3-plan/../../x','C:\\x','.codex/config.toml','.agents/skills/hope-part3-plan/x:ads','.agents//skills/hope-part3-plan/x']:
            self.assertFalse(m.allowed(rel),rel)

    def test_transaction_rollback_on_write_error(self):
        before=self.snapshot()
        real=m.write
        count=[0]
        def faulty(root,rel,data):
            count[0]+=1
            if count[0]==3: raise OSError('simulated failure')
            return real(root,rel,data)
        with patch.object(m,'write',faulty):
            with self.assertRaises(OSError): self.run_action('install')
        self.assertEqual(before,self.snapshot())

    def test_interrupted_transaction_recover(self):
        before=self.snapshot()
        real=m.write
        count=[0]
        def interrupted(root,rel,data):
            count[0]+=1
            if count[0]==3: raise KeyboardInterrupt()
            return real(root,rel,data)
        with patch.object(m,'write',interrupted):
            with self.assertRaises(KeyboardInterrupt): self.run_action('install')
        with self.assertRaises(ValueError): self.run_action('install')
        self.run_action('recover')
        self.assertEqual(before,self.snapshot())

    def test_recovery_preserves_concurrent_edit(self):
        rel='AGENTS.md'
        record={rel:{'before':base64.b64encode(self.original).decode(),'after':m.digest(b'expected')}}
        m.write(self.root,m.JOURNAL,m.serialized(record))
        (self.root/rel).write_bytes(b'concurrent edit')
        before=self.snapshot()
        with self.assertRaises(ValueError): self.run_action('recover')
        self.assertEqual(before,self.snapshot())


if __name__ == '__main__':
    unittest.main()
