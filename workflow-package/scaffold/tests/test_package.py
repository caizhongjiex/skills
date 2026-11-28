import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

PACK=Path(__file__).resolve().parents[1]
PAYLOAD=PACK/'payload'


class PackageTests(unittest.TestCase):
    def test_skill_frontmatter_and_namespace(self):
        skills=list((PAYLOAD/'.agents/skills').glob('*/SKILL.md'))
        self.assertEqual(len(skills),12)
        for path in skills:
            text=path.read_text(encoding='utf-8')
            header=text.split('---\n',2)[1]
            # The shipped frontmatter intentionally uses only two plain scalar fields.
            fields=dict(line.split(': ',1) for line in header.strip().splitlines())
            self.assertEqual(set(fields),{'name','description'})
            self.assertEqual(fields['name'],path.parent.name)
            self.assertRegex(fields['name'],r'^hope-part3-[a-z0-9-]+$')
            self.assertLess(len(fields['name']),64)
            self.assertTrue(fields['description'])
            self.assertNotIn(': ',fields['description'])

    def test_payload_links_and_dependencies(self):
        skills={p.name for p in (PAYLOAD/'.agents/skills').iterdir()}
        for p in PAYLOAD.rglob('*.md'):
            content=p.read_text(encoding='utf-8')
            self.assertNotRegex(content,r'/Users/|[A-Z]:\\|\.codex/plugins/cache|\.agents/skills/(?!hope-part3-)')
            for target in re.findall(r'\]\(([^)]+)\)',content):
                if '://' not in target and not target.startswith('#'):
                    dest=(p.parent/target.split('#')[0]).resolve()
                    self.assertTrue(dest.is_relative_to(PAYLOAD),target)
                    self.assertTrue(dest.is_file(),f'{p}: {target}')
            for name in re.findall(r'`(hope-part3-[a-z-]+)`',content):
                self.assertIn(name,skills)

    def test_manifest_and_python39_syntax(self):
        manifest=json.loads((PACK/'manifest.json').read_text())
        paths={p.relative_to(PAYLOAD).as_posix() for p in PAYLOAD.rglob('*') if p.is_file()}
        self.assertEqual(paths,set(manifest['files']))
        for rel,sha in manifest['files'].items():
            self.assertEqual(hashlib.sha256((PAYLOAD/rel).read_bytes()).hexdigest(),sha)
        for p in PACK.rglob('*.py'):
            ast.parse(p.read_text(),feature_version=(3,9))

    def test_cli_and_installed_manager(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            def run(script,action):
                result=subprocess.run([sys.executable,'-B',str(script),action,'--project',str(root)],capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                return result.stdout
            run(PACK/'manage.py','install')
            installed=root/'.agents/hope-part3-coding-workflow/manage.py'
            self.assertIn('PASS',run(installed,'check'))
            run(installed,'uninstall')
            self.assertFalse(any(p.is_file() for p in root.rglob('*')))


if __name__=='__main__': unittest.main()
