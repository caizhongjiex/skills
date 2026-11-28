import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile
import shutil

HERE=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('workflow_build',HERE/'build.py')
b=importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name).resolve()

    def tearDown(self): self.tmp.cleanup()

    def test_exact_token_and_path_mapping(self):
        source='harness-plan `harness-test` ../ai-harness-shared/templates/x.md my-harness-plan harness-planner'
        wanted='hope-part3-plan `hope-part3-verify` ../../hope-part3-coding-workflow/templates/x.md my-harness-plan harness-planner'
        self.assertEqual(b.rename(source),wanted)
        self.assertEqual(b.rename(wanted,True),source)

    def test_all_common_files_are_reversible(self):
        files=b.expected()
        self.assertEqual(len(b.NAMES),12)
        for src,dst in b.common_files().items():
            self.assertEqual(b.rename(files['payload/'+dst].decode(),True).encode(),(b.ROOT/src).read_bytes())

    def test_build_and_detect_manual_package_edit(self):
        pack=b.build(self.root/'release')
        self.assertGreater(b.check(pack),12)
        target=pack/'payload/.agents/skills/hope-part3-plan/SKILL.md'
        target.write_bytes(target.read_bytes()+b'\nUnexpected override\n')
        with self.assertRaisesRegex(ValueError,'differs'): b.check(pack)

    def test_detect_source_change_after_build(self):
        source=self.root/'source'
        for rel in b.common_files():
            dst=source/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(b.ROOT/rel,dst)
        pack=b.build(self.root/'release',source)
        target=source/'skills/harness-plan/SKILL.md'
        target.write_bytes(target.read_bytes()+b'\nNew source instruction\n')
        with self.assertRaisesRegex(ValueError,'differs'): b.check(pack,source)

    def test_output_collision_refused_without_overwrite(self):
        out=self.root/'existing'
        out.mkdir()
        file=out/'user.txt'
        file.write_text('mine')
        with self.assertRaises(FileExistsError): b.build(out)
        self.assertEqual(file.read_text(),'mine')
        self.assertEqual(len(list(out.iterdir())),1)

    def test_repeatable_zip_and_extracted_parity(self):
        one=b.build(self.root/'one')
        two=b.build(self.root/'two')
        a=next(one.parent.glob('*.zip'))
        c=next(two.parent.glob('*.zip'))
        self.assertEqual(a.read_bytes(),c.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertIsNone(z.testzip())
            z.extractall(self.root/'extracted')
        b.check(self.root/'extracted'/b.NAME)

    def test_no_duplicate_skill_bodies_in_scaffold(self):
        self.assertEqual(list((HERE/'scaffold').rglob('SKILL.md')),[])

    def test_source_link_closure(self):
        import re
        manifest=b.common_files()
        for rel in manifest:
            if not rel.endswith('.md'): continue
            p=b.ROOT/rel
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                if '://' in link or link.startswith('#'): continue
                target=(p.parent/link.split('#')[0]).resolve()
                self.assertTrue(target.is_file(),str(target))
                self.assertIn(target.relative_to(b.ROOT).as_posix(),manifest)


if __name__=='__main__': unittest.main()
