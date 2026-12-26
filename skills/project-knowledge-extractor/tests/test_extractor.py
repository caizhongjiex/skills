"""Behavior regressions. Run with Python 3.9+ unittest; no dependencies."""
import shutil
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'

def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

scan = load('scan_project')
audit = load('audit_knowledge')
NAMES = [audit.BLOCK_1_FILE] + audit.OTHER_REQUIRED_BLOCKS

class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / '中文 工程'
        self.root.mkdir()

    def write(self, name, text='Synthetic source content for test only.'):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def inventory(self, **kwargs):
        result = scan.scan_project(self.root, **kwargs)
        return result, {e['path'] for values in result['categories'].values() for e in values}

    def valid_output(self):
        self.state = self.root / 'temporary-review-state.json'
        source = self.write('src/main.py')
        out = self.root / 'docs/knowledge'
        for name in NAMES + audit.REQUIRED_COMMON:
            self.write('docs/knowledge/' + name, '# Test document\n\nDocumented behavior backed by the synthetic source.\n')
        self.write('docs/knowledge/' + NAMES[0], '# 详细设计\n\n' + '\n'.join('## ' + section + '\nConcrete source-backed explanation of this design.\n' for section in audit.DESIGN_SECTIONS))
        self.write('docs/knowledge/' + NAMES[1], '# 产品边界\n\n产品仅提供命令行功能，没有第三方系统依赖。\n\n```mermaid\nflowchart LR\n  User[使用者] --> CLI[命令行工具]\n```\n')
        template = (SCRIPTS.parent / 'references/output-templates.md').read_text(encoding='utf-8')
        self.write('docs/knowledge/11-国产化支持清单.md', '# 国产化支持清单' + template.split('# 国产化支持清单')[1].split('逐行替换')[0])
        state = {'scan_status': 'PASS', 'unresolved': [], 'pages': {}}
        for name in NAMES:
            state['pages'][name] = {'status': 'complete', 'review': 'PASS', 'summary': 'Source and output reviewed.', 'output_sha256': hashlib.sha256((out/name).read_bytes()).hexdigest(), 'evidence': [{'path': 'src/main.py', 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}]}
        self.state.write_text(json.dumps(state), encoding='utf-8')
        return out

    def test_document_inventory_and_reading_coverage(self):
        out = self.valid_output()
        source = self.write('docs/设计.md')
        self.write('module/notes.MD')
        self.write('openspec/specs/api.md')
        self.write('docs/project-knowledge/old.md')
        data = self.inventory()[0]
        sources = data['document_sources']
        self.assertEqual(set(sources), {'docs/设计.md', 'module/notes.MD', 'openspec/specs/api.md'})
        catalog = self.write('scan.json', json.dumps(data))
        log = self.write('log.json', '{}')
        def check():
            result = audit.audit_directory(out, self.root, document_scan=catalog, reading_log=log)
            self.assertEqual(result['status'], 'PASS')
            return result['document_coverage']
        self.assertEqual(check()['pending'], 3)
        rows = {name: dict(status='skipped', sha256=digest, summary='旧版接口，当前已停用')
                for name, digest in sources.items()}
        row = rows['docs/设计.md']
        row.update(status='used', summary='产品边界', targets=[NAMES[1] + '#产品边界'])
        log.write_text(json.dumps(rows))
        self.assertEqual(check(), dict(total=3, used=1, skipped=2, pending=0))
        row['targets'].append(NAMES[1] + '#不存在')
        log.write_text(json.dumps(rows))
        self.assertEqual(check()['pending'], 1)
        row['targets'].pop()
        rows['module/notes.MD']['status'] = 'conflict'
        rows['openspec/specs/api.md']['status'] = 'unreadable'
        log.write_text(json.dumps(rows))
        source.write_text('changed')
        self.assertEqual(check()['pending'], 3)
        log.write_text('bad json')
        self.assertEqual(check()['pending'], 3)

    def test_common_sources_and_deep_java(self):
        paths = ['Agents.md', 'Readme.md', 'src/UserController.java', 'src/api/client.ts', 'src/views/Login.vue', 'server/src/main/java/com/example/product/module/controller/UserController.java', 'specs/current.md', 'bin/tool.py']
        for path in paths: self.write(path)
        result, found = self.inventory()
        self.assertTrue(set(paths) <= found)
        self.assertEqual(result['scan_status'], 'PASS')
        self.assertIn('src/UserController.java', [e['path'] for e in result['categories']['api_clues']])

    def test_unclassified_and_standalone_docs_retained(self):
        self.write('lib/main.ex')
        self.write('references/architecture.md')
        result, found = self.inventory()
        self.assertIn('lib/main.ex', [e['path'] for e in result['file_candidates']])
        self.assertIn('references/architecture.md', found)

    def test_feature_chain_asset_inventory(self):
        paths = {'menu_files': ['frontend/cfg/sysmenu.json5'], 'router_files': ['frontend/src/router.ts'], 'zone_files': ['frontend/src/pages/query/zone.json'], 'init_files': ['frontend/cfg/init.json'], 'service_files': ['frontend/src/pages/query/service.ts', 'backend/src/QueryService.java'], 'readme_files': ['README.md', 'frontend/Readme.md', 'backend/README'], 'help_docs': ['docs/FAQ.md', 'docs/经验总结.md'], 'deployment_docs': ['docs/部署手册.md']}
        for entries in paths.values():
            for path in entries: self.write(path)
        self.write('frontend/cfg/query.json5')
        self.write('frontend/cfg-dev/query.json')
        result, _ = self.inventory()
        for category, entries in paths.items():
            self.assertEqual(set(entries), {e['path'] for e in result['categories'][category]})
        configs = {e['path'] for e in result['categories']['config_files']}
        self.assertEqual({'frontend/cfg/query.json5', 'frontend/cfg/init.json', 'frontend/cfg/sysmenu.json5'}, configs)
        self.assertEqual(result['block_mapping']['8_版本更新说明'][0], 'readme_files')

    def test_generated_output_excluded(self):
        for path in ['docs/knowledge/old.md', 'docs/project-knowledge/old.md', 'custom/old.md']: self.write(path)
        result, found = self.inventory(output_dir=self.root/'custom')
        self.assertFalse(found)
        self.assertEqual(len(result['excluded']), 3)

    def test_config_default_scope_is_cfg(self):
        for path in ['frontend/cfg/init.json', 'frontend/cfg/query.json5', 'frontend/cfg/nested/common.json',
                     'frontend/cfg-dev/sysmenu.json5', 'frontend/cfg-site/unused.json',
                     'frontend/config/other.json', 'frontend/init.json', 'backend/application.yml',
                     'frontend/src/query/zone.json', 'frontend/src/router.ts',
                     'frontend/src/config.ts', 'backend/settings.py', 'config/package.json']:
            self.write(path)
        result, _ = self.inventory()
        self.assertEqual({e['path'] for e in result['categories']['config_files']},
                         {'frontend/cfg/init.json', 'frontend/cfg/query.json5', 'frontend/cfg/nested/common.json'})
        candidates = {e['path'] for e in result['file_candidates']}
        self.assertNotIn('frontend/cfg-dev/sysmenu.json5', candidates)
        self.assertNotIn('backend/application.yml', candidates)
        self.assertIn('frontend/src/query/zone.json', candidates)
        self.assertIn('frontend/src/router.ts', candidates)
        self.assertIn('frontend/src/config.ts', candidates)
        self.assertIn('backend/settings.py', candidates)
        self.assertIn('config/package.json', candidates)

    def test_resolved_references_scan_exact_files_and_deduplicate(self):
        self.write('frontend/cfg/init.json')
        self.write('frontend/cfg-dev/共同 配置.json5')
        self.write('frontend/cfg-dev/unused.json')
        self.write('frontend/shared/base.json5')
        refs = ['frontend/cfg-dev/共同 配置.json5', 'frontend/shared/base.json5', 'frontend/cfg-dev/共同 配置.json5']
        result, _ = self.inventory(config_files=refs)
        expected = {'frontend/cfg/init.json', *refs}
        self.assertEqual({e['path'] for e in result['categories']['config_files']}, expected)
        self.assertEqual(result['counts']['config_files'], len(expected))
        self.assertNotIn('frontend/cfg-dev/unused.json', {e['path'] for e in result['file_candidates']})
        self.assertEqual(result['configuration_scope']['reference_resolution'], 'agent_required')

    def test_config_references_preserve_boundaries(self):
        self.write('cfg/main.json')
        self.write('other/private.json')
        self.write('docs/knowledge/old.json')
        outside = Path(self.tmp.name)/'outside.json'
        outside.write_text('{}')
        result, _ = self.inventory(config_files=[str(outside), 'other/missing.json', 'other/private.json', 'docs/knowledge/old.json'], exclude=['other/private.json'])
        self.assertEqual(result['scan_status'], 'PARTIAL')
        self.assertEqual({e['path'] for e in result['categories']['config_files']}, {'cfg/main.json'})
        reasons = {e['reason'] for e in result['scan_issues']}
        self.assertTrue({'outside_root_or_link', 'missing_config_reference', 'user_excluded', 'generated_output'} <= reasons)

    def test_config_reference_parent_symlink_rejected(self):
        target = self.root/'shared'
        target.mkdir()
        self.write('shared/real.json')
        try: (self.root/'linked').symlink_to(target, target_is_directory=True)
        except OSError: self.skipTest('symlinks unavailable')
        result, _ = self.inventory(config_files=['linked/real.json'])
        self.assertEqual(result['scan_status'], 'PARTIAL')
        self.assertFalse(result['categories']['config_files'])

    def test_config_reference_cli_chinese_space_path(self):
        self.write('cfg/init.json')
        self.write('cfg-dev/中文 文件.json5')
        self.write('cfg-dev/unused.json')
        proc = subprocess.run([sys.executable, str(SCRIPTS/'scan_project.py'), str(self.root), '--format', 'json',
                               '--config-file', 'cfg-dev/中文 文件.json5'], capture_output=True, encoding='utf-8')
        self.assertEqual(proc.returncode, 0)
        result = json.loads(proc.stdout)
        self.assertEqual({e['path'] for e in result['categories']['config_files']}, {'cfg/init.json', 'cfg-dev/中文 文件.json5'})

    def test_depth_truncation_reported(self):
        self.write('a/b/c/d/main.py')
        result, found = self.inventory(max_depth=2)
        self.assertEqual(result['scan_status'], 'PARTIAL')
        self.assertTrue(result['scan_issues'])

    def test_override_exclusion(self):
        self.write('build/source.py')
        self.assertNotIn('build/source.py', self.inventory()[1])
        self.assertIn('build/source.py', self.inventory(include_dirs={'build'})[1])
        self.assertNotIn('build/source.py', self.inventory(include_dirs={'build'}, exclude=['build/*'])[1])

    def test_no_git(self):
        self.assertEqual(scan.get_git_tags(self.root)[1], 'not-a-git-repo')
        (self.root/'.git').mkdir()
        with patch.object(scan.subprocess, 'run', side_effect=FileNotFoundError):
            self.assertEqual(scan.get_git_tags(self.root)[1], 'git-not-installed')

    def test_read_error_reported(self):
        def failed_walk(*args, **kwargs):
            kwargs['onerror'](PermissionError(13, 'denied', str(self.root/'locked')))
            return iter([])
        with patch.object(scan.os, 'walk', side_effect=failed_walk):
            self.assertEqual(self.inventory()[0]['scan_status'], 'PARTIAL')

    def test_file_symlink_excluded(self):
        source = self.write('main.py')
        try: (self.root/'linked.py').symlink_to(source)
        except OSError: self.skipTest('symlinks unavailable')
        result, found = self.inventory()
        self.assertNotIn('linked.py', found)

    def test_valid_output_passes(self):
        out = self.valid_output()
        self.assertEqual(audit.audit_directory(out, self.root)['status'], 'PASS')

    def test_empty_documents_fail(self):
        out = self.valid_output()
        for f in out.glob('*.md'): f.write_text('', encoding='utf-8')
        self.assertEqual(audit.audit_directory(out, self.root)['status'], 'FAIL')

    def test_design_gaps_only_prompt(self):
        out = self.valid_output()
        (out/NAMES[0]).write_text('# Design\n\nOnly an index without five design sections.', encoding='utf-8')
        self.assertIn('missing_section', [e['type'] for e in audit.audit_directory(out)['notices']])
        (out/NAMES[0]).unlink()
        self.write('docs/knowledge/01-详细设计/README.md')
        self.assertIn('missing_file', [e['type'] for e in audit.audit_directory(out)['notices']])

    def test_sensitive_values_fail_without_echo(self):
        for value in ['password=synthetic-sensitive-value', 'Authorization: Bearer synthetic-sensitive-value', 'postgres://user:synthetic-sensitive-value@db.example.com/db', 'host=service.corp.internal', 'host=10.20.30.40', 'path=C:/Users/test/file']:
            with self.subTest(value=value):
                out = self.valid_output()
                (out/NAMES[6]).write_text('Configuration explanation for test.\n' + value, encoding='utf-8')
                report = audit.audit_directory(out, self.root)
                self.assertEqual(report['status'], 'FAIL')
                self.assertNotIn('synthetic-sensitive-value', json.dumps(report))

    def test_boundary_diagram_notice(self):
        out = self.valid_output()
        (out/NAMES[1]).write_text('# 产品边界\n\n只有一段很长的说明文字，没有任何实际边界图。', encoding='utf-8')
        self.assertIn('missing_boundary_diagram', [e['type'] for e in audit.audit_directory(out)['notices']])

    def test_boundary_svg_and_sensitive_data(self):
        out = self.valid_output()
        def svg(text):
            (out/NAMES[1]).write_text('# 产品边界\n\n边界与依赖按现有证据整理。\n<svg xmlns="http://www.w3.org/2000/svg"><text>' + text + '</text></svg>', encoding='utf-8')
        svg('Product boundary diagram')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')
        svg('host=10.20.30.40')
        self.assertIn('private_ip', [e['type'] for e in audit.audit_directory(out)['errors']])
        (out/NAMES[1]).write_text('Invalid SVG example <svg><text>broken</svg>', encoding='utf-8')
        self.assertIn('missing_boundary_diagram', [e['type'] for e in audit.audit_directory(out)['notices']])

    def test_ten_without_state_passes_structure(self):
        out = self.valid_output()
        report = audit.audit_directory(out)
        self.assertEqual(len(list(out.iterdir())), 10)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['validation_scope'], 'structure_only')
        self.assertEqual(report['semantic_review'], 'not_checked')
        self.assertEqual(audit.audit_directory(out, self.root, self.state)['status'], 'PASS')

    @unittest.skipUnless(shutil.which('git'), 'requires Git')
    def test_middleware_commit_history(self):
        repo = self.root / 'server'
        repo.mkdir()
        def git(*args):
            return subprocess.check_output(['git', '-c', 'user.name=test', '-c',
                'user.email=test@example.org', '-c', 'commit.gpgsign=false', *args],
                cwd=repo, encoding='utf-8').strip()
        git('init', '-q')
        git('commit', '--allow-empty', '-m', 'best fix')
        initial = git('rev-parse', 'HEAD')
        git('checkout', '-qb', 'legacy')
        git('commit', '--allow-empty', '-m', '适配', '-m', 'TongWeb 7.0.E.6_P8 private-text')
        git('commit', '--allow-empty', '-m', '宝兰德 BES V9.5 和普元启动修复')
        git('checkout', '-q', '--detach', initial)
        history = self.inventory()[0]['middleware_history']['server']
        self.assertEqual(history['status'], 'ok')
        self.assertEqual([m['version_hints'] for m in history['matches']],
                         [{'宝兰德': ['V9.5'], '普元': []}, {'东方通': ['7.0.E.6_P8']}])
        self.assertNotIn('private-text', str(history))
        with patch.object(scan.subprocess, 'run', side_effect=FileNotFoundError):
            self.assertEqual(scan.middleware_history(repo)['status'], 'unavailable')

    def test_database_documents_and_word_cells(self):
        import zipfile
        file = self.write('docs/knowledge/数据库结构.docx')
        with zipfile.ZipFile(file, 'w') as z:
            z.writestr('word/document.xml', """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
            <w:p><w:r><w:t>设备</w:t></w:r></w:p>
            <w:tbl><w:tr><w:tc><w:p><w:r><w:t>gid</w:t></w:r></w:p></w:tc>
            <w:tc><w:p><w:r><w:t>编号</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>""")
        self.write('docs/knowledge/01-数据库设计.md')
        self.write('docs/表结构.md','')
        self.write('docs/schema.docx','invalid')
        self.write('docs/数据字典.doc','invalid')
        names = self.inventory()[0]['database_documents']
        self.assertEqual(set(names), {'docs/knowledge/数据库结构.docx','docs/表结构.md','docs/schema.docx','docs/数据字典.doc'})
        with patch('shutil.which', return_value=None):
            result = scan.read_database_files(self.root, names+['../outside.md'])
        self.assertEqual(result['docs/knowledge/数据库结构.docx']['text'], '设备\ngid\t编号')
        self.assertEqual(result['docs/表结构.md']['status'],'empty')
        for f in ('docs/schema.docx','docs/数据字典.doc','../outside.md'):
            self.assertEqual(result[f]['status'],'unreadable')

    def test_scenario_missing_model_only_notices(self):
        out = self.valid_output()
        sections = ['业务说明','入口与配置','前端交互','服务接口','数据模型','异常与验收']
        page = '# 详细设计文档\n\n## 查询\n\n### 场景 01 查询设备\n\n' + ''.join(
            '#### '+part+'\n\n按设备标识读取设备信息。\n\n' for part in sections)
        (out / NAMES[0]).write_text(page+page.split('## 查询')[1].replace('01 查询设备','02 定位').replace('#### 数据模型','#### 其他'),encoding='utf-8')
        result = audit.audit_directory(out)
        self.assertEqual(result['status'],'PASS')
        self.assertEqual([n['detail'] for n in result['notices'] if n['type']=='scenario_gap'],['02 定位 缺少数据模型'])

    def test_interface_document_names(self):
        target = '03-服务接口说明文档.md'
        self.assertEqual(self.inventory()[0]['interface_document'], target)
        out = self.valid_output()
        new = out / target
        for old_name in ('03-开放接口文档.md', '03-接口说明文档.md'):
            old = out / old_name
            new.rename(old)
            self.assertEqual(self.inventory()[0]['interface_document'], target)
            state = json.loads(self.state.read_text())
            state['pages'][old.name] = state['pages'].pop(target)
            self.state.write_text(json.dumps(state))
            report = audit.audit_directory(out, self.root, self.state)
            self.assertEqual(report['status'], 'PASS')
            self.assertIn(old.name, report['feature_api_pairs'])
            self.assertIn('legacy_api_document', [n['type'] for n in report['notices']])
            self.assertFalse(new.exists())
            shutil.copyfile(old, new)
            self.assertEqual(self.inventory()[0]['interface_document'], target)
            self.assertIn('duplicate_api_document', [n['type'] for n in audit.audit_directory(out)['notices']])
            self.assertTrue(old.exists())
            old.unlink()
            state = json.loads(self.state.read_text())
            state['pages'][target] = state['pages'].pop(old.name)
            self.state.write_text(json.dumps(state))

    def test_product_hints(self):
        self.write('README.md', 'PostgreSQL 14.2 KingbaseES V8 Vastbase G100 V2.2 DM8 HopeDB 3.1\n'
                   'Oracle 19c SQL Server 2019 TongWeb 7 BES 9 Primeton 8 password=private')
        data, _ = self.inventory()
        hints = data['pre_extraction_hints']['support_candidates']
        self.assertEqual([h['version_hint'] for h in hints],
                         ['14.2','V8','V2.2','8','3.1','7','9','8'])
        self.assertEqual({h['product'] for h in hints}, set(scan.SUPPORT_ALIASES))
        self.assertEqual(audit.SUPPORT_PRODUCTS['数据库'], ('PG', '人大金仓', '海量', '达梦', 'HopeDB'))
        self.assertNotIn('private', str(hints))
        self.assertIn('db_clues', data['block_mapping']['11_国产化支持清单'])

    def test_support_matrix(self):
        out = self.valid_output()
        page = out / '11-国产化支持清单.md'
        text = page.read_text(encoding='utf-8')
        text = text.replace('PG | 未明确 | 待确认 | 未找到适配记录', 'PG | 14.2 | 已验证 | 查询模块')
        page.write_text(text, encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')
        page.write_text(text.replace('东方通', 'PG').replace('14.2', ''), encoding='utf-8')
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PASS')
        self.assertTrue({'missing_support_product', 'invalid_support_row'} <= {e['type'] for e in report['notices']})
        page.unlink()
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_optional_docs_with_state_and_links(self):
        out = self.valid_output()
        for name in NAMES:
            (out/name).unlink()
        report = audit.audit_directory(out, self.root, self.state)
        self.assertEqual(report['status'], 'PASS', report)
        self.assertEqual(report['notice_count'], 10)
        self.assertIn('未生成', audit.render_markdown(report))
        (out/NAMES[0]).write_text('# 设计\n\n## 功能设计\n查询列表。', encoding='utf-8')
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PASS', report)
        self.assertEqual(sum(n['type']=='missing_section' for n in report['notices']), 4)
        (out/NAMES[0]).write_text('# 设计\n\npassword=synthetic-sensitive-value', encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'FAIL')

    def test_macos_and_extra_materials_coexist(self):
        out = self.valid_output()
        files = {'.DS_Store': b'\xff', '._README.md': b'\xff',
                 '__MACOSX/._notes.md': b'\x00', 'README.md': b'# Extra',
                 'metadata.json': b'{}', 'acceptance-screenshots/view.png': b'png',
                 'notes/extra.md': b'[draft](missing.md)'}
        for name, data in files.items():
            (out/name).parent.mkdir(parents=True, exist_ok=True)
            (out/name).write_bytes(data)
        with (out/NAMES[4]).open('a', encoding='utf-8') as doc:
            doc.write('\n![图](acceptance-screenshots/view.png)\n')
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PASS', report)
        self.assertEqual(report['markdown_files_checked'], 10)
        self.assertEqual({name: (out/name).read_bytes() for name in files}, files)
        (out/'acceptance-screenshots/view.png').unlink()
        self.assertIn('broken_link', [e['type'] for e in audit.audit_directory(out)['errors']])

    def test_extra_document_cannot_replace_required_file(self):
        out = self.valid_output()
        (out/NAMES[0]).rename(out/'extra.md')
        self.assertIn('missing_file', [e['type'] for e in audit.audit_directory(out)['notices']])

    def test_skill_version_and_extraction_headings_rejected(self):
        examples = {
            '## 全菜单追踪与设计资料复核（技能 0.2.0）': 'skill_version_heading',
            '## **技能版本：v0.2.1**': 'skill_version_heading',
            '## Skill version 0.2.1': 'skill_version_heading',
            '## WebGIS 知识抽取报告 · 0.2.0': 'extraction_process_heading',
            '## 知识抽取报告': 'extraction_process_heading',
            '## 本轮补充': 'extraction_process_heading',
            '## 1. 本次更新记录': 'extraction_process_heading',
            '## 增量更新记录': 'extraction_process_heading',
            '知识提取报告\n----------': 'extraction_process_heading',
        }
        for heading, kind in examples.items():
            with self.subTest(heading=heading):
                out = self.valid_output()
                page = out/NAMES[0]
                page.write_text(page.read_text() + '\n' + heading + '\n重复追加的提取过程说明。\n', encoding='utf-8')
                self.assertIn(kind, [e['type'] for e in audit.audit_directory(out)['errors']])

    def test_concatenated_titles_and_merge_anchors_rejected(self):
        out = self.valid_output()
        page = out/NAMES[3]
        page.write_text(page.read_text() + '\n<a id="merged-5"></a>\n\n# 菜单功能追踪\n\n重复拼接的文档内容。\n', encoding='utf-8')
        kinds = {e['type'] for e in audit.audit_directory(out)['errors']}
        self.assertTrue({'multiple_document_titles', 'temporary_merge_anchor'} <= kinds)

    def test_product_versions_and_topic_merge_allowed(self):
        out = self.valid_output()
        for filename, text in [
            (NAMES[0], '\n### 采集任务统计\n缺失长度时补齐再汇总；保留人工补充的适用条件。\n'),
            (NAMES[2], '\n## API v2.0 兼容说明\n服务接口版本与调用约定。\n'),
            (NAMES[5], '\n## Python 3.9 及以上\n部署运行时的版本要求。\n'),
            (NAMES[7], '\n## 0.2.0\nREADME 记录的真实产品更新。\n## 0.2.1\nREADME 记录的后续产品修复。\n'),
        ]:
            page = out/filename
            page.write_text(page.read_text() + text, encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_process_examples_in_fences_not_headings(self):
        out = self.valid_output()
        page = out/NAMES[3]
        page.write_text(page.read_text() + '\n```markdown\n# Example\n## 技能 0.2.0\n## 知识抽取报告\n<a id="merged-5"></a>\n```\n\n~~~text\n# Another example\n## 本轮补充\n~~~\n', encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_editorial_process_text_rejected(self):
        for text in ['## 加载与生效规则', '## 已核对的配置语义', '来源：某文件', '依据源码整理，操作未实测。', '此路径工作区修改已纳入基线。']:
            with self.subTest(text=text):
                out = self.valid_output()
                page = out/NAMES[6]
                page.write_text(page.read_text() + '\n' + text + '\n', encoding='utf-8')
                self.assertTrue(any(e['type'].startswith('editorial_') for e in audit.audit_directory(out)['errors']))

    def test_config_location_columns_rejected(self):
        out = self.valid_output()
        (out/NAMES[6]).write_text('# 配置说明\n\n## 功能配置定位\n\n| 功能编号 | init 与 URL 候选 | 配置文件 |\n| --- | --- | --- |\n| F-1 | config.json | cfg/query.json |\n', encoding='utf-8')
        kinds = {e['type'] for e in audit.audit_directory(out)['errors']}
        self.assertTrue({'config_process_columns', 'config_usage_description'} <= kinds)

    def test_config_file_description_required_but_field_can_be_blank(self):
        out = self.valid_output()
        content = '# 配置说明\n\n## 功能配置定位\n\n| 配置文件 | 环境 | cfgKey | 菜单/功能 | zone | 说明 |\n| --- | --- | --- | --- | --- | --- |\n| cfg/query.json | cfg | query | 管线查询 | query | {description} |\n\n## 配置项\n\n| 配置项 | 说明 | 类型 |\n| --- | --- | --- |\n| init | | object |\n| url | 服务地址 | string |\n'
        page = out/NAMES[6]
        page.write_text(content.format(description=''), encoding='utf-8')
        self.assertIn('config_usage_description', {e['type'] for e in audit.audit_directory(out)['errors']})
        page.write_text(content.format(description='供“管线查询”菜单使用。'), encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_readme_file_history_rejected_project_history_allowed(self):
        out = self.valid_output()
        page = out/NAMES[7]
        page.write_text('# 版本更新说明\n\n## frontend/README.md\n\n| README 路径 | 文件版本 |\n| --- | --- |\n| frontend/README.md | 1.0 |\n', encoding='utf-8')
        kinds = {e['type'] for e in audit.audit_directory(out)['errors']}
        self.assertTrue({'readme_file_chapter', 'readme_file_versions'} <= kinds)
        page.write_text('# 版本更新说明\n\n## 2.0.0\n\n### 新增\n\n- 查询功能增加筛选条件。\n\n### 修复\n\n- 修复查询结果分页问题。\n\n## 其他更新\n\n- 优化导出格式。\n', encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_polish_preserves_business_conditions_and_code_examples(self):
        out = self.valid_output()
        page = out/NAMES[6]
        page.write_text('# 配置说明\n\n审批依据为申请单；生效日期由业务人员填写。修改服务端配置后重启服务。\n\n```text\n## 已核对的配置语义\n来源：日志原文\n```\n', encoding='utf-8')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_embedded_polish_snapshot_is_complete(self):
        bundled = SCRIPTS.parent/'references/stop-slop-zh'
        snapshot = json.loads((bundled/'snapshot.json').read_text(encoding='utf-8'))
        self.assertTrue({'rules.md', 'LICENSE', 'references/phrases.md', 'references/structures.md', 'references/semantic.md'} <= set(snapshot['files']))
        for name, digest in snapshot['files'].items():
            self.assertEqual(hashlib.sha256((bundled/name).read_bytes()).hexdigest(), digest, name)

    def test_long_attachment_still_checks_prefixed_secrets(self):
        out = self.valid_output()
        self.write('docs/knowledge/cases.html', 'A' * 50000 + ' app.db-password=synthetic-sensitive-value')
        report = audit.audit_directory(out)
        self.assertIn('credential_value', {e['type'] for e in report['errors']})
        self.assertNotIn('synthetic-sensitive-value', str(report))

    def test_metadata_sensitive_values_fail(self):
        out = self.valid_output()
        self.write('docs/knowledge/metadata.json', json.dumps({'password': 'synthetic-sensitive-value'}))
        report = audit.audit_directory(out, self.root)
        self.assertEqual(report['status'], 'FAIL')
        self.assertNotIn('synthetic-sensitive-value', json.dumps(report))

    def test_self_citation_rejected(self):
        out = self.valid_output()
        state = json.loads(self.state.read_text())
        for page in state['pages'].values():
            page['evidence'] = [{'path': 'docs/knowledge/' + NAMES[0], 'sha256': hashlib.sha256((out/NAMES[0]).read_bytes()).hexdigest()}]
        self.state.write_text(json.dumps(state))
        self.assertEqual(audit.audit_directory(out, self.root, self.state)['status'], 'PARTIAL')

    def test_placeholders_allowed(self):
        self.assertTrue(audit.placeholder('<PASSWORD>'))
        out = self.valid_output()
        self.write('docs/knowledge/' + NAMES[3], 'Configuration placeholders for documentation.\npassword=<PASSWORD>\nAuthorization: Bearer <TOKEN>\n')
        self.assertEqual(audit.audit_directory(out, self.root)['status'], 'PASS')

    def test_reference_anchor_and_case_checked(self):
        out = self.valid_output()
        self.write('docs/knowledge/' + NAMES[3], '# Link test\n\n[missing][ref]\n[ref]: absent.md\n[anchor](05-帮助手册.md#absent-heading)\n[case](readme.md)\n')
        types = [e['type'] for e in audit.audit_directory(out)['errors']]
        self.assertIn('broken_link', types)
        self.assertIn('broken_anchor', types)

    def test_snapshot_boundary_including_faq(self):
        out = self.valid_output()
        self.write('docs/shared.md', '# shared')
        for target in ['[资料](../shared.md)', '[资料](%2e%2e%2fshared.md)',
                       '![图](..\\image.png)', '[id]: ../../../docs/guide.md',
                       '<img src="../x.png">', '`../../../docs/guide.md`']:
            with self.subTest(target=target):
                (out/'10-常见问题.md').write_text('# FAQ\n'+target, encoding='utf-8')
                issues = audit.audit_directory(out, self.root)['errors']
                self.assertIn('10-常见问题.md:2', [e['file'] for e in issues if e['type']=='outside_knowledge'])

    def test_snapshot_symlink_escape(self):
        out = self.valid_output()
        target = self.write('shared.md', '# 外部资料')
        try:
            (out/'alias.md').symlink_to(target)
        except OSError:
            self.skipTest('no symlink support')
        (out/'09-场景.md').write_text('[外部](alias.md)', encoding='utf-8')
        self.assertIn('outside_knowledge', {e['type'] for e in audit.audit_directory(out)['errors']})

    def test_unicode_space_link_bom_crlf(self):
        out = self.valid_output()
        self.write('docs/knowledge/中文 文件.md', '\ufeff# 中文标题\r\n\r\nThis is a source backed document body.\r\n')
        self.write('docs/knowledge/' + NAMES[3], '# Links\n\n[one](<中文 文件.md#中文标题>)\n[two](%E4%B8%AD%E6%96%87%20%E6%96%87%E4%BB%B6.md)\n')
        self.assertEqual(audit.audit_directory(out, self.root)['status'], 'PASS')

    def test_unreviewed_and_changed_output_partial(self):
        out = self.valid_output()
        (out/NAMES[2]).write_text('# Interfaces\n\nChanged interfaces after review.', encoding='utf-8')
        self.assertEqual(audit.audit_directory(out, self.root, self.state)['status'], 'PARTIAL')
        self.state.unlink()
        self.assertEqual(audit.audit_directory(out, self.root, self.state)['status'], 'PARTIAL')

    def test_changed_source_partial(self):
        out = self.valid_output()
        self.write('src/main.py', 'changed source')
        self.assertIn('stale_source', [w['type'] for w in audit.audit_directory(out, self.root, self.state)['warnings']])

    def test_cli_paths_and_exit_codes(self):
        out = self.valid_output()
        proc = subprocess.run([sys.executable, str(SCRIPTS/'scan_project.py'), str(self.root), '--format', 'json'], capture_output=True, encoding='utf-8')
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)['scan_status'], 'PASS')
        command = [sys.executable, str(SCRIPTS/'audit_knowledge.py'), str(out), '--project-root', str(self.root), '--format', 'json', '--state-file', str(self.state)]
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        (out/NAMES[0]).unlink()
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        self.state.unlink()
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
        (out/NAMES[1]).write_text('', encoding='utf-8')
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)

    def test_mermaid_syntax_and_recommended_diagram_warnings(self):
        out = self.valid_output()
        # Invalid mermaid syntax causes FAIL
        (out/NAMES[0]).write_text(
            '# 详细设计\n\n'
            + '\n'.join('## ' + s + '\nConcrete source-backed explanation.\n' for s in audit.DESIGN_SECTIONS)
            + '\n```mermaid\nnotADiagram\n  A --> B\n```\n',
            encoding='utf-8',
        )
        self.assertIn('invalid_mermaid_diagram', {e['type'] for e in audit.audit_directory(out)['errors']})

        # Substantive 01 and 06 without Mermaid trigger missing_recommended_diagram warning
        out = self.valid_output()
        long_para = '模块职责与架构说明，包含前后端交互与持久化链路细节。' * 80
        (out/NAMES[0]).write_text(
            '# 详细设计\n\n'
            + '\n'.join('## ' + s + '\n' + long_para + '\n' for s in audit.DESIGN_SECTIONS),
            encoding='utf-8',
        )
        (out/NAMES[5]).write_text('# 部署手册\n\n' + long_para + '\n', encoding='utf-8')
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PARTIAL')
        warn_files = {w['file'] for w in report['warnings'] if w['type'] == 'missing_recommended_diagram'}
        self.assertEqual(warn_files, {NAMES[0], NAMES[5]})

        # Adding valid Mermaid clears missing_recommended_diagram warnings
        diagram = '\n```mermaid\nflowchart LR\n  FE["前端"] --> BE["后端"]\n```\n'
        (out/NAMES[0]).write_text((out/NAMES[0]).read_text(encoding='utf-8') + diagram, encoding='utf-8')
        (out/NAMES[5]).write_text((out/NAMES[5]).read_text(encoding='utf-8') + diagram, encoding='utf-8')
        report = audit.audit_directory(out)
        self.assertEqual(report['errors'], [])
        self.assertEqual([w['type'] for w in report['warnings']], ['missing_toc_index'])

    def test_quality_gates_detect_dumps_and_hollow_docs(self):
        out = self.valid_output()
        # 03 truncated multi-line route annotations
        (out/NAMES[2]).write_text(
            '# 服务接口说明文档\n\n| 注解 | 路由 |\n| --- | --- |\n'
            '| `@GetMapping(value = {` | `/a` |\n'
            '| `@PostMapping(value = {` | `/b` |\n'
            '| `@RequestMapping(` | `/c` |\n',
            encoding='utf-8',
        )
        # 04 high unresolved mapping ratio
        rows_04 = '\n'.join(f'| F-{i} | 功能{i} | {"注册映射尚待解析" if i < 6 else "已解析"} |' for i in range(10))
        (out/NAMES[3]).write_text('# 功能清单\n\n| 编号 | 名称 | 状态 |\n| --- | --- | --- |\n' + rows_04 + '\n', encoding='utf-8')
        # 07 high unlinked location ratio & high blank config item ratio
        loc_rows = '\n'.join(
            f'| cfg/f{i}.json | cfg | k{i} | - | - | {"未找到关联的菜单或 zone" if i < 7 else "供查询使用"} |'
            for i in range(10)
        )
        item_rows = '\n'.join(f'| key{i} | {"" if i < 16 else "用途说明"} | string |' for i in range(20))
        (out/NAMES[6]).write_text(
            '# 配置说明\n\n## 功能配置定位\n\n| 配置文件 | 环境 | cfgKey | 菜单/功能 | zone | 说明 |\n| --- | --- | --- | --- | --- | --- |\n'
            + loc_rows
            + '\n\n## 配置项\n\n| 配置项 | 说明 | 类型 |\n| --- | --- | --- |\n'
            + item_rows + '\n',
            encoding='utf-8',
        )
        # 08 uncategorized long flat bullet list
        bullets = '\n'.join(f'- 修复问题 {i}' for i in range(15))
        (out/NAMES[7]).write_text('# 版本更新说明\n\n## 5.3.0\n\n' + bullets + '\n', encoding='utf-8')

        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PARTIAL')
        warn_types = {w['type'] for w in report['warnings']}
        self.assertTrue({
            'truncated_annotation_dump',
            'high_unresolved_mappings',
            'high_unlinked_configs',
            'high_blank_config_descriptions',
            'uncategorized_changelog',
        } <= warn_types)

    def test_pre_extraction_hints_extend_zone_menu_routes(self):
        self.write('frontend/cfg/query.json5', '{ "highlight": "extend:highlightCfg@3.0.0", "items": ["extend:baseCfg@1.0.0"] }')
        self.write('frontend/cfg/sysmenu.json5', '{ "items": [{ "toolKey": "pipeQuery" }, { "toolKey": "valveStat" }] }')
        self.write('frontend/src/pages/query/zone.json', '{ "cfgKey": "queryCfg" }')
        self.write(
            'backend/src/QueryController.java',
            '@RequestMapping("/api")\npublic class QueryController {\n'
            '  @GetMapping(\n    value = {"/list", "/all"}\n  )\n  public void list() {}\n'
            '  @PostMapping("/export")\n  public void export() {}\n}\n',
        )
        result, _ = self.inventory()
        hints = result['pre_extraction_hints']
        self.assertEqual(
            hints['extend_references'],
            [
                {'source': 'frontend/cfg/query.json5', 'target': 'highlightCfg@3.0.0'},
                {'source': 'frontend/cfg/query.json5', 'target': 'baseCfg@1.0.0'},
            ],
        )
        self.assertEqual(hints['zone_cfg_keys'], [{'source': 'frontend/src/pages/query/zone.json', 'cfg_keys': ['queryCfg']}])
        self.assertEqual(hints['menu_tool_keys'], [{'source': 'frontend/cfg/sysmenu.json5', 'tool_keys': ['pipeQuery', 'valveStat']}])
        self.assertEqual(hints['route_summary'], [{'source': 'backend/src/QueryController.java', 'endpoint_hint_count': 3}])

    def test_cross_doc_feature_api_inconsistency_fails(self):
        out = self.valid_output()
        (out / NAMES[0]).write_text(
            (out / NAMES[0]).read_text(encoding='utf-8')
            + '\n| F01 | 点击查询 | MapServerController.identify |\n',
            encoding='utf-8',
        )
        (out / NAMES[3]).write_text(
            '# 功能清单\n\n| 功能编号 | 名称 | 服务端 |\n| --- | --- | --- |\n'
            '| F01 | 点击查询 | NetWorkQueryController.identify |\n',
            encoding='utf-8',
        )
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'FAIL')
        self.assertIn('cross_doc_inconsistency', {e['type'] for e in report['errors']})

    def test_nginx_conf_in_deploy_files(self):
        self.write('deploy/nginx.conf', 'location /api/ { proxy_pass http://backend:8080; }')
        result, _ = self.inventory()
        deploy_paths = {item['path'] for item in result['categories']['deploy_files']}
        self.assertIn('deploy/nginx.conf', deploy_paths)

    def test_pre_extraction_hints_task_services_and_proxy_prefixes(self):
        self.write(
            'frontend/cfg/taskServices.json5',
            "{ service: [{ name: 'QUERY_SVR', url: '/proxyGISServer/webgis/api/rest/services/NetServer/gis' }] }",
        )
        self.write(
            'frontend/vite.config.mjs',
            "export default { server: { proxy: { '/proxyGISServer': { target: 'http://localhost:8022' } } } };",
        )
        self.write(
            'deploy/nginx.conf',
            'location /proxyHopeServer/ { proxy_pass http://localhost:9022/; }',
        )
        result, _ = self.inventory()
        hints = result['pre_extraction_hints']
        self.assertEqual(
            hints['task_services'],
            [{
                'source': 'frontend/cfg/taskServices.json5',
                'name': 'QUERY_SVR',
                'url': '/proxyGISServer/webgis/api/rest/services/NetServer/gis',
            }],
        )
        self.assertEqual(
            hints['proxy_prefixes'],
            [
                {'source': 'frontend/vite.config.mjs', 'prefixes': ['/proxyGISServer']},
                {'source': 'deploy/nginx.conf', 'prefixes': ['/proxyHopeServer/']},
            ],
        )

    def test_large_doc_missing_toc_index_warns(self):
        out = self.valid_output()
        padding = '\n'.join(f'- 业务规则条目 {i}：说明与约束' for i in range(1100))
        (out / NAMES[3]).write_text(f'# 功能清单\n\n## 业务域\n\n{padding}\n', encoding='utf-8')
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PARTIAL')
        self.assertIn('missing_toc_index', {w['type'] for w in report['warnings']})


    def audit_tables(self, design, api, features):
        out = self.valid_output()
        for i, table in ((0, design), (2, api), (3, features)):
            with (out / NAMES[i]).open('a', encoding='utf-8') as f:
                f.write('\n' + table + '\n')
        return audit.audit_directory(out)

    def test_shared_api_and_feature_fanout(self):
        table = ('| 功能编号 | 接口编号 | 服务端 |\n| --- | --- | --- |\n'
                 '| F-GIS-01 | API-Q-01、API-Q-02 | QueryController |\n'
                 '| F-GIS-02 | API-Q-02 | QueryController |\n')
        apis = ('| 接口编号 | 类名/方法 | 协议/路由 | 功能编号 |\n| --- | --- | --- | --- |\n'
                '| API-Q-01 | QueryController.layers | GET /layers | F-GIS-01 |\n'
                '| API-Q-02 | QueryController.identify | POST /identify | `F-GIS-01`、`F-GIS-02` |\n'
                '| API-Q-03 | AdminController.health | GET /health | 无菜单调用 |')
        self.assertEqual(self.audit_tables(table, apis, table)['status'], 'PASS')
        self.assertEqual(self.audit_tables(table, apis, table.replace('、API-Q-02', ''))['status'], 'PARTIAL')
        self.assertEqual(self.audit_tables(table, apis, table.replace('API-Q-01', 'API-Q-99'))['status'], 'PARTIAL')

    def test_conflicting_api_or_downstream_on_shared_proxy(self):
        row = '| F-GIS-01 | API-Q-01 | ProxyNetController.forward QueryService.identify |'
        for other in (row.replace('QueryService', 'AddressService'), row.replace('ProxyNet', 'ProxySearch')):
            self.assertEqual(self.audit_tables(row, row, other)['status'], 'FAIL')
        api = '| 接口编号 | 功能编号 | 协议/路由 |\n| --- | --- | --- |\n| API-Q-01 | F-GIS-01 | POST /identify |'
        self.assertEqual(self.audit_tables(row, api + '\n| API-Q-01 | F-GIS-01 | GET /search |', row)['status'], 'FAIL')

    def test_unmapped_or_unreadable_endpoints_warn(self):
        for row in ('| API-Q-01 | POST /identify |', '| Q-1 | POST /identify |', '| F-GIS-01 | QueryController |'):
            api = '| 接口编号 | 协议/路由 |\n| --- | --- |\n' + row
            self.assertEqual(self.audit_tables('', api, '')['status'], 'PARTIAL')
        local = '| 功能编号 | 接口编号 |\n| --- | --- |\n| F-GIS-03 | 纯前端 |'
        self.assertEqual(self.audit_tables(local, '', local)['status'], 'PASS')

    def test_legacy_controller_class_and_domain_ids(self):
        row = '| F-QRY-01 | ProxyNetController → QueryController |'
        self.assertIn('F-QRY-01', audit.extract_feature_endpoints(row))
        self.assertEqual(self.audit_tables(row, '', row)['status'], 'PARTIAL')

    def test_toc_uses_bytes_and_real_section_links(self):
        out = self.valid_output()
        for toc, expected in [('[其他](#查询)', 'PARTIAL'), ('## 快速索引\n\n| 功能 | 章节 |\n| --- | --- |\n| 查询 | [查询](#查询) |', 'PASS')]:
            (out/NAMES[3]).write_text('# 功能清单\n' + toc + '\n## 查询\n' + '中' * 5200, encoding='utf-8')
            self.assertEqual(audit.audit_directory(out)['status'], expected)

    def test_task_services_json5_comments_scope_and_redaction(self):
        self.write('one/cfg/taskServices.json', '[{"url":"https://user:secret@demo.internal:9001/query?token=example#frag","name":"QUERY_SVR"}]')
        for name in ('two', 'three'):
            self.write(name + '/cfg/taskServices.json5', """[
              // {name:'DISABLED',url:'/unused'},
              { 'url': '/query', /* comment */ "name": 'QUERY_SVR', },
              {name:'PARENT', opts:{url:'/child'}},
              /* {name:'OLD',url:'/disabled'} */
            ]""")
        self.write('one/cfg-dev/taskServices.json5', "[{name:'DEV',url:'/dev'}]")
        data, _ = self.inventory()
        records = data['pre_extraction_hints']['task_services']
        self.assertEqual([r['name'] for r in records], ['QUERY_SVR']*3)
        self.assertEqual(len({r['source'] for r in records}), 3)
        for value in ('example', 'secret', 'demo.internal', 'frag'):
            self.assertNotIn(value, json.dumps(data))
        self.assertTrue(all(r['url'].endswith('/query') for r in records))

    def test_proxy_site_conf_and_explicit_file_only(self):
        self.write('nginx/conf/servers/8865-webgis.conf', '# location /disabled/ {\nlocation ^~ /proxyGISServer/ { }\nlocation /api/v1/ { }')
        self.write('cfg-dev/nginx.conf', 'location /ignored/ {}')
        other = self.root.parent.resolve() / 'explicit.conf'
        other.write_text('location /outside/ {}', encoding='utf-8')
        (other.parent / 'other.conf').write_text('location /sibling/ {}', encoding='utf-8')
        data, _ = self.inventory(proxy_files=[other])
        hints = data['pre_extraction_hints']['proxy_prefixes']
        self.assertEqual([r['prefixes'] for r in hints], [['/proxyGISServer/', '/api/v1/'], ['/outside/']])
        self.assertNotIn(str(other.parent), str(hints))
        self.assertEqual(self.inventory(proxy_files=[self.root/'cfg-dev'])[0]['scan_status'], 'PARTIAL')


    def test_api_reassignment_and_conflicting_service_key(self):
        row = '| 功能编号 | 接口编号 | 服务键 |\n| --- | --- | --- |\n| F-GIS-01 | API-Q-01 | QUERY_SVR |'
        for value in (row.replace('QUERY_SVR', 'OTHER_SVR'), row.replace('API-Q-01', 'API-A-02')):
            self.assertEqual(self.audit_tables(row, row, value)['status'], 'FAIL')

    def test_bad_service_file_is_reported_without_evaluating(self):
        self.write('cfg/taskServices.json5', "{name: 'QUERY_SVR', url: getService()}")
        data, _ = self.inventory()
        self.assertEqual(data['scan_status'], 'PARTIAL')
        self.assertEqual(data['pre_extraction_hints']['task_services'], [])

    def test_proxy_explicit_cli_and_exclusions(self):
        self.write('other/站点 文件.conf', 'location /custom/ {}')
        cmd = [sys.executable, str(SCRIPTS/'scan_project.py'), str(self.root), '--format', 'json',
               '--proxy-file', 'other/站点 文件.conf']
        def run(extra):
            proc = subprocess.run(cmd+extra, capture_output=True, encoding='utf-8', check=True)
            return json.loads(proc.stdout)['pre_extraction_hints']['proxy_prefixes']
        self.assertEqual(run([])[0]['prefixes'], ['/custom/'])
        self.assertEqual(run(['--exclude', 'other']), [])

    def test_legacy_proxy_mismatch_calls_out_feature(self):
        report = self.audit_tables('', '| API-PRX-05 | F-GIS-01 | ProxySearchController |',
                                   '| F-GIS-01 | ProxyNetController → QueryController |')
        self.assertEqual(report['status'], 'PARTIAL')
        self.assertTrue(any('F-GIS-01' in w['detail'] and '代理' in w['detail'] for w in report['warnings']))


    def test_json5_service_flags_and_numbers(self):
        self.write('cfg/taskServices.json5', """{
          service: [{name:'Q', url:'https://example.invalid/api?key=test', enabled:true,
                     timeout:15000, retries:0, /* fallback */ fallback:null, weight:0.25,}],
        }""")
        data, _ = self.inventory()
        self.assertEqual(data['scan_status'], 'PASS')
        self.assertEqual(data['pre_extraction_hints']['task_services'][0]['url'], '<HOST>/api')

    def test_ambiguous_many_to_many_does_not_invent_pairs(self):
        row = '| F-Q-01、F-Q-02 | API-Q-01、API-Q-02 | QueryController.find |'
        report = self.audit_tables(row, row, row)
        self.assertEqual(report['status'], 'PARTIAL')
        self.assertEqual(set(report['feature_api_pairs'].values()), {0})

    def test_trace_rows_do_not_read_examples_or_unrelated_tables(self):
        out = self.valid_output()
        with (out/NAMES[2]).open('a', encoding='utf-8') as f:
            f.write('\n| 参数 | 说明 |\n| --- | --- |\n| 来源 | 使用 GET /example 的结果 |\n')
            f.write('\n~~~md\n| F01 | API-02 | POST /identify |\n~~~\n')
        self.assertEqual(audit.audit_directory(out)['status'], 'PASS')

    def test_behavior_candidates_redacted_and_scoped(self):
        self.write('src/app.ts', "const p = {type:'secretFixture'};\nMath.random();\nsetInterval(mockData, 500)")
        self.write('node_modules/a.ts', 'Math.random()')
        self.write('src/big.ts', ' ' * (scan.MAX_HINT_FILE_BYTES + 1))
        data, _ = self.inventory()
        self.assertEqual(data['pre_extraction_hints']['behavior_candidates'], [
            {'path': 'src/app.ts', 'first_lines': {'random': 2, 'timer': 3, 'mock': 3, 'fixed_parameter': 1}},
            {'path': 'src/big.ts', 'skipped': 'size_limit'}])
        self.assertNotIn('secretFixture', scan.render_markdown(data, 40))

    def feature_fixture(self):
        out = self.valid_output()
        with (out / audit.TRACE_DOCS[2]).open('a', encoding='utf-8') as f:
            f.write('\n| 功能编号 | 接口编号 |\n| --- | --- |\n| F01 | 纯前端 |\n')
        with (out / NAMES[0]).open('a', encoding='utf-8') as f:
            f.write('\n#### F01 预测\n默认当年，按年度展示。同年切月不刷新。固定 `type=YS`。\n')
        record = {'level': 'L3', 'traits': ['special'], 'facts': {
            'initialization': ['默认当年'], 'behavior': ['按年度展示'],
            'interaction': ['同年切月不刷新'], 'special': ['固定 type=YS']}}
        return out, record

    def review_feature(self, out, record):
        path = self.write('facts.json', json.dumps({'features': {'F01': record}}))
        return audit.audit_directory(out, facts_file=path)

    def test_ambiguous_alias_keeps_scene(self):
        gaps = []
        result = audit.feature_sections("### 场景 12 查询", lambda *a:gaps.append(a), {"查询":{"F01","F02"}})
        self.assertIn("S12",result)
        self.assertEqual(gaps[0][0],"ambiguous_feature")

    def test_request_field_not_response(self):
        api = "| /lookup | 请求参数 total |"
        self.assertNotIn("total"," ".join(audit.contract_values(api,"/lookup","response")))

    def test_request_helper_and_branch(self):
        hits = list(scan.request_candidates("QueryHelper.query('/list'); const x={url: flag ? '/a?id=12' : '/b'}"))
        self.assertEqual([h["path"] for h in hits],["/list","/a","/b"])

    def test_tables_between_fences(self):
        path = self.write("facts.json",json.dumps({"features":{"S01":dict(level="L1",traits=[],facts={"behavior":["查询"]},contracts={"/lookup":["total","hidden"]})}}))
        docs = {audit.BLOCK_1_FILE:"### 场景 S01 测试\n查询 /lookup",
                audit.API_DOC:"```text\n/lookup hidden\n```\n|路径|响应字段|\n|---|---|\n|/lookup|total|\n```js\n/lookup hidden\n```\n"}
        gaps = []
        result = audit.check_feature_facts(path,docs,gaps)
        self.assertEqual(result["matched_fields"],1)
        self.assertIn("hidden",gaps[0]["detail"])

    def test_documented_contract(self):
        import re
        refs = SCRIPTS.parent/"references"
        records = re.findall(r"```json\n(.*?)\n```", (refs/"semantic-validation.md").read_text(encoding="utf-8"), re.S)[-1]
        docs = {audit.API_DOC:(refs/"api-contract-extraction.md").read_text(encoding="utf-8"),
                audit.BLOCK_1_FILE:"### 场景 FEAT-WW-01 外水调查\n查看调查结果\n##### 子功能 FEAT-WW-01.01 分页\n浏览调查明细，默认第一页，翻页请求 /outer，失败保留原页，分页器读取 data.total",
                "04-功能清单.md":"| 功能编号 | 功能名称 |\n| --- | --- |\n| FEAT-WW-01 | 外水调查 |"}
        gaps = []
        coverage = audit.check_feature_facts(self.write("facts.json",records),docs,gaps)
        self.assertEqual(gaps,[])
        self.assertEqual(coverage["matched_fields"],2)
        self.assertEqual(coverage["evidence_records"],2)

    def test_generic_scene_mapping(self):
        sections = audit.feature_sections("### 场景 01 水质\n功能编号：FEAT-WW-01\n#### 业务说明\n引用 F22\n### 场景 02 水位\n**场景标识** F-02\n### 场景 F03 调查\n### 场景 04 排放\n路由：/flow", self.fail, {'/flow': {'F04'}})
        self.assertEqual(set(sections), {'FEAT-WW-01', 'F-02', 'F03', 'F04'})

    def test_duplicate_not_merged(self):
        gaps = []
        sections = audit.feature_sections("### 场景 F01 A\n甲\n### 场景 F01 B\n乙", lambda *a:gaps.append(a))
        self.assertEqual(sections['F01'], ['甲'])
        self.assertEqual(gaps[0][0], 'duplicate_feature_section')

    def test_check_common_design_with_scenes(self):
        out = self.valid_output()
        (out/NAMES[0]).write_text('# 设计\n### 场景 01 外水调查\n## 架构设计\n前端访问服务。\n',encoding='utf-8')
        report = audit.audit_directory(out)
        self.assertEqual(sum(n['type']=='missing_section' for n in report['notices']),4)
        self.assertIn('scenario_gap',{n['type'] for n in report['notices']})
        self.assertEqual(report['status'],'PASS')

    def test_api_section_and_method_boundaries(self):
        api = "### GET /lookup\n#### 请求参数\n| page | 页码 |\n#### 响应字段\n| total | 总数 |\n### POST /lookup\n| other | 序号 |"
        result = ' '.join(audit.contract_values(api,'GET /lookup','response'))
        self.assertIn('total',result)
        self.assertNotIn('page',result)
        self.assertNotIn('other',result)

    def test_api_table_direction(self):
        api = '| 路径 | 请求参数 | 响应字段 |\n|---|---|---|\n| /lookup | page | total |\n| /other | a | b |'
        self.assertEqual(''.join(audit.contract_values(api,'/lookup','response')), 'total')
        self.assertEqual(''.join(audit.contract_values(api,'/lookup','request')), 'page')

    def test_nested_json_contract(self):
        out = self.valid_output()
        (out/NAMES[0]).write_text('# 设计\n### 场景 S01 外水\n统计 /outer\n',encoding='utf-8')
        (out/audit.API_DOC).write_text('# 接口\n### GET /outer\n#### 响应示例\n```json\n{"data":[{"value":2}]}\n```\n',encoding='utf-8')
        path = self.write('facts.json', json.dumps({'features': {'S01':dict(level='L1',traits=[],facts={'behavior':['统计']},contracts={'GET /outer':{'response':['data.value','wrong']}})}}))
        report = audit.audit_directory(out,facts_file=path)
        self.assertEqual(report['feature_coverage']['matched_fields'],1)
        self.assertEqual(sum(n['type']=='response_field_gap' for n in report['notices']),1)

    def test_relative_and_image_requests(self):
        hits = list(scan.request_candidates("""
fetch('./api/list'); axios.get('../service/find'); request('/export/map.png');
Http.get({method: 'GET', params: {url: './noise.jpg'}, path: '../tiles/a.png?zoom=5'});
axios({url: './api/list'}); fetch('./private?token=hidden');
const icons = {url: './logo.png', path: '../docs/index.html'};
// fetch('./ignored')
"""))
        self.assertEqual([row['path'] for row in hits], [
            './api/list', '../service/find', '/export/map.png', '../tiles/a.png', './api/list'])
        self.assertEqual(hits[3]['query_keys'], ['zoom'])
        self.assertEqual(hits[3]['line'], 3)

    def test_custom_option_control(self):
        hits = list(scan.option_candidates("""<YWChange
 active={activeNetType}
 setType={this.activeNetTypeChange} />
const options = [{ label: '示例', value: 0 }];"""))
        ctrl = next(x for x in hits if x['kind']=='control')
        self.assertEqual(ctrl['component'], 'YWChange')
        self.assertEqual(ctrl['bindings'], {'active':'activeNetType','setType':'this.activeNetTypeChange'})
        self.assertTrue(any(x['kind']=='option_source' for x in hits))

    def option_fixture(self, limit=4, swap=False, declared=4, entries=4):
        out = self.valid_output()
        group = dict(name='网类', component='YWChange', state='activeNetType',
                     handler='activeNetTypeChange', config_key='netTypes',
                     expected_count=declared, options=[])
        design = '# 详设\n### 场景 S01 调查\n切换网类\n'
        api = '# 接口\n'
        config = '# 配置\n'
        visual = '# 案例\n'
        for n, label in enumerate('甲乙丙丁'):
            if n < entries:
                group['options'].append(dict(label=label,value=n,branches=['刷新'+label],
                    effects=['图例'+label],visual_refs=['案例'+label],
                    request_mapping=[dict(endpoint='GET query',field='type',sent=str(n))]))
            if n < limit:
                design += f'| 网类 | {label} | {n} | 刷新{label} | 图例{label} | 案例{label} |\n'
            api += f'| S01 | 网类 | {label} | {n} | GET query | type | {3-n if swap else n} |\n'
            config += f'| S01 | 网类 | {label} | {n} | netTypes |\n'
            visual += f'案例{label} 对应 {label}\n'
        for prefix, value in [('01',design),('03',api),('07',config),('12','# 组件\n| S01 | 网类 | YWChange | activeNetType | activeNetTypeChange |')]:
            (out/next(k for k in NAMES if k.startswith(prefix))).write_text(value,encoding='utf-8')
        (out/'09-场景.md').write_text(visual,encoding='utf-8')
        record = dict(level='L1',traits=[],facts={'behavior':['切换网类']},option_groups=[group])
        facts = self.write('facts.json',json.dumps({'features':{'S01':record}}))
        return audit.audit_directory(out,facts_file=facts)

    def test_four_options_complete(self):
        r = self.option_fixture()
        stats = r['feature_coverage']['option_coverage']
        for k in ('options','requests','visuals','effects','branches','configuration'):
            self.assertEqual(stats[k],{'matched':4,'expected':4})
        self.assertEqual(stats['components']['matched'],1)

    def test_incomplete_options_not_blocking(self):
        r = self.option_fixture(limit=2)
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['feature_coverage']['option_coverage']['options'],{'matched':2,'expected':4})
        self.assertIn('option_effects_gap',{n['type'] for n in r['notices']})

    def test_wrong_option_parameter(self):
        r = self.option_fixture(swap=True)
        self.assertEqual(r['feature_coverage']['option_coverage']['requests']['matched'],0)
        self.assertEqual(sum(n['type']=='option_requests_gap' for n in r['notices']),4)

    def test_missing_option_in_frozen_list(self):
        r = self.option_fixture(entries=2)
        self.assertEqual(r['feature_coverage']['option_coverage']['options'],{'matched':2,'expected':4})
        self.assertIn('option_count_gap',{n['type'] for n in r['notices']})

    def test_dynamic_option_total(self):
        r = self.option_fixture(declared=None)
        self.assertEqual(r['feature_coverage']['option_coverage']['unknown_totals'],1)
        self.assertIn('option_count_unknown',{n['type'] for n in r['notices']})

    def test_more_request_syntax(self):
        hits = list(scan.request_candidates("Http.put('/p'); axios.delete('/d');\nrequest(\n '/r?page=99&q=hidden'); QueryHelper('/q'); axios.patch('/f');fetch('/bad?token=hidden'); Http.delete('/z')"))
        self.assertEqual([r['path'] for r in hits],['/p','/d','/r','/q','/f','/z'])
        self.assertEqual(hits[2]['query_keys'],['page','q'])
        self.assertNotIn('hidden',str(hits))
        self.assertEqual(hits[2]['line'],2)

    def test_subfeature_locations(self):
        hits = list(scan.subfeatures('<TabPane />\n<Button onClick={start}/>\nmapWnd.showPopup()'))
        self.assertEqual([h['kind'] for h in hits],['tab','action','dialog','map'])
        self.assertEqual(hits[-1]['line'],3)

    def test_water_investigation_panel_contract_and_sibling(self):
        out = self.valid_output()
        (out/NAMES[0]).write_text("""# 设计
### 场景 02 外水调查
入口 · F01 · 默认工程
##### 子功能 F01.01 进水水质
默认泵站，切指标仅刷新水质。按响应年份生成图例。
##### 子功能 F01.02 类型占比
/outer/types 读取 percent，环图中心显示总量。
""",encoding='utf-8')
        (out/audit.API_DOC).write_text('# 接口\n/outer/types name value\n/other percent',encoding='utf-8')
        records = {'F01.01': {'level':'L1','traits':['chart'],'facts':{'behavior':['默认泵站'],'chart':['按响应年份生成图例','环图中心显示总量']}},
                   'F01.02': {'level':'L1','traits':['metric'],'facts':{'behavior':['环图中心显示总量'],'metric':['读取 percent']},
                              'contracts':{'/outer/types':['percent']}}}
        path=self.write('facts.json',json.dumps({'features':records}))
        report=audit.audit_directory(out,facts_file=path)
        self.assertEqual(report['feature_coverage']['matched_ids'],2)
        self.assertEqual(sum(n['type']=='feature_fact_gap' for n in report['notices']),1)
        self.assertIn('response_field_gap',{n['type'] for n in report['notices']})
        self.assertEqual(report['status'],'PASS')

    def test_render_and_service_candidates(self):
        self.write('src/shared/chart.ts',"""const series = [{ yAxisIndex: 1 }];
Http.get({path: old ? '/old/statistic/net' : '/statistic/net'});
fetch('/private?token=hidden');""")
        hits=self.inventory()[0]['pre_extraction_hints']['behavior_candidates']
        hit=next(r for r in hits if r['path']=='src/shared/chart.ts')
        self.assertIn('chart',hit['first_lines'])
        self.assertEqual([r['path'] for r in hit['request_candidates']],['/old/statistic/net','/statistic/net'])
        self.assertNotIn('hidden',str(hit))

    def test_agent_dirs_excluded_openspec_kept_and_request_noise_filtered(self):
        self.write('.hope/rules/demo.md', 'agent rule')
        self.write('.trae/skills/demo.md', 'agent skill')
        self.write('sub/.codex/notes.md', 'agent note')
        self.write('openspec/changes/demo/design.md', 'spec design')
        self.write('src/api.ts', """
const a = { path: '$.ecity.module.edit.base.OneClickGetLine' };
const b = { url: '/images/analysis/nodeIcon.png' };
const c = { path: '02463cf269e2d57eb622cf5b5cc043a9' };
const d = { path: '12345678-1234-1234-1234-1234567890ab' };
Http.get({ path: 'addOperLog' });
Http.post({ path: '/api/v1/items?page=1' });
""")
        data, _ = self.inventory()
        sources = data['document_sources']
        self.assertIn('openspec/changes/demo/design.md', sources)
        self.assertFalse(any(p.startswith(('.hope/', '.trae/', 'sub/.codex/')) for p in sources))
        hits = data['pre_extraction_hints']['behavior_candidates']
        hit = next(r for r in hits if r['path'] == 'src/api.ts')
        self.assertEqual([r['path'] for r in hit['request_candidates']], ['addOperLog', '/api/v1/items'])

    def test_facts_frontend_and_legacy_scope(self):
        out, record = self.feature_fixture()
        report = self.review_feature(out, record)
        self.assertEqual(report['status'], 'PASS', report)
        self.assertEqual(report['validation_scope'], 'structure_and_feature_facts')
        self.assertEqual(audit.audit_directory(out)['validation_scope'], 'structure_only')

    def test_facts_wrong_section_comment_and_example(self):
        out, record = self.feature_fixture()
        with (out / NAMES[0]).open('a', encoding='utf-8') as f:
            f.write('\n<!-- secretFixture -->\n```txt\nsecretFixture\n```\n#### F02 其他\nsecretFixture\n')
        record['facts']['special'].append('secretFixture')
        report = self.review_feature(out, record)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual({w['type'] for w in report['notices']}, {'feature_not_reviewed', 'feature_fact_gap'})
        self.assertNotIn('secretFixture', str(report))

    def test_missing_required_facts_and_invalid_file(self):
        out, record = self.feature_fixture()
        record['traits'].append('calculation')
        del record['facts']['interaction']
        report = self.review_feature(out, record)
        self.assertEqual([w['type'] for w in report['notices']], ['feature_depth_gap'] * 2)
        self.assertEqual(self.review_feature(out, {})['status'], 'PARTIAL')
        self.assertEqual(audit.audit_directory(out, facts_file=out/'facts.json')['status'], 'FAIL')

    def test_facts_cli_rewording_requires_review(self):
        out, record = self.feature_fixture()
        record['facts']['special'] = ['固定 type=WS']
        self.review_feature(out, record)
        proc = subprocess.run([sys.executable, str(SCRIPTS/'audit_knowledge.py'), str(out),
                               '--facts-file', str(self.root/'facts.json'), '--format', 'json'],
                              capture_output=True, encoding='utf-8')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout.lstrip('\ufeff'))['notices'][0]['type'], 'feature_fact_gap')

    def test_pilot_fact_removal_is_local_to_one_feature(self):
        out = self.valid_output()
        # Synthetic regression phrases, not assertions about a deployed system.
        cases = [
            ('积淤规律', 'special', '预测固定 type=YS'),
            ('防汛复盘', 'lifecycle', '每 500ms 推进 10 分钟'),
            ('防汛专题图', 'special', '从候选要素随机定位'),
            ('管网冗余度', 'lifecycle', '退出时移除示例图层'),
            ('预算管理', 'calculation', '示例金额除以 10000 后展示'),
        ]
        features = {}
        design = out / NAMES[0]
        with (out / audit.TRACE_DOCS[2]).open('a', encoding='utf-8') as index, design.open('a', encoding='utf-8') as doc:
            index.write('\n| 功能编号 | 接口编号 | 名称 |\n| --- | --- | --- |\n')
            for i, (name, trait, phrase) in enumerate(cases, 1):
                fid = f'F-PILOT-{i}'
                index.write(f'| {fid} | 纯前端 | [{name}]({NAMES[0]}#{fid.lower()}-{name}) |\n')
                doc.write(f'\n#### {fid} {name}\n初始为空。点击显示结果。{phrase}。\n')
                features[fid] = {'level': 'L3', 'traits': [trait], 'facts': {
                    'behavior': ['显示结果'], 'initialization': ['初始为空'],
                    'interaction': ['点击显示结果'], trait: [phrase]}}
        path = self.write('pilot.json', json.dumps({'features': features}))
        report = audit.audit_directory(out, facts_file=path)
        self.assertEqual(report['status'], 'PASS', report)
        original = design.read_text(encoding='utf-8')
        for i, (name, trait, phrase) in enumerate(cases, 1):
            with self.subTest(name=name):
                design.write_text(original.replace(phrase, ''), encoding='utf-8')
                report = audit.audit_directory(out, facts_file=path)
                self.assertEqual(report['status'], 'PASS')
                self.assertEqual(len(report['notices']), 1)
                self.assertIn(f'F-PILOT-{i} {trait}', report['notices'][0]['detail'])

    def test_component_candidates_resolve_local_consumers(self):
        self.write('ui/src/components/list/index.ts')
        self.write('ui/src/lib/map.ts')
        self.write('ui/src/pages/a.tsx', "import List from '@/components/list';\nimport map from '../lib/map';")
        self.write('ui/src/pages/b.tsx', "import map from '../lib/map';\nimport List from '../components/list';")
        self.write('ui/src/tests/view.ts', "import List from '@/components/list';")
        self.write('svc/common/Tool.java', 'package a.common;')
        self.write('other/common/Tool.java', 'package b.common;')
        self.write('svc/Consumer.java', 'import a.common.Tool;')
        data, _ = self.inventory()
        by_path = {entry['path']: entry for entry in data['pre_extraction_hints']['component_candidates']}
        self.assertEqual(by_path['ui/src/components/list/index.ts']['importer_count'], 2)
        self.assertEqual(by_path['ui/src/lib/map.ts']['importer_count'], 2)
        self.assertEqual(by_path['svc/common/Tool.java']['importers'], ['svc/Consumer.java'])
        self.assertEqual(by_path['other/common/Tool.java']['importers'], [])
        self.assertIn('component_candidates', data['block_mapping']['12_工程组件说明'])

    def test_components_optional_and_own_document_audited(self):
        out = self.valid_output()
        page = out/'12-工程组件说明.md'
        page.unlink()
        report = audit.audit_directory(out)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual([n['file'] for n in report['notices']], [page.name])
        page.write_text('# 工程组件说明\n\n[实现](../../src/missing.ts)', encoding='utf-8')
        self.assertIn('outside_knowledge', {item['type'] for item in audit.audit_directory(out)['errors']})

    def test_single_import_runtime_components(self):
        self.write('src/pages/view/panel/index.ts', 'export default class Panel {}')
        self.write('src/pages/view/boot.ts', """import Panel from './panel';
$.ecity.mapWnd = {
  popup: new Panel({x: 1, y: 2}),
  popup2: () => new Panel(),
  getPopupManager: mapObj.getPopupManager.bind(mapObj),
  // fake: new Panel(),
};
window.viewer = { detail: new Panel() };
""")
        self.write('src/pages/query.ts', """const map = getMapWindow();
map.popup.show(); map.popup.show();
const { popup2: open } = getMapWindow();
$.ecity.dialog.show(); window.viewer.detail.open();
const DI: DialogStatic = (window as any).__DI;
DI.open(); // mapWnd.ignored.show()
""")
        hints = self.inventory()[0]['pre_extraction_hints']
        rows = {r['name']: r for r in hints['runtime_components']}
        panel = next(r for r in hints['component_candidates'] if 'panel/index' in r['path'])
        self.assertEqual(panel['importer_count'], 1)
        self.assertEqual(panel['mounted_as'], ['mapWnd.popup', 'mapWnd.popup2', 'viewer.detail'])
        self.assertEqual(rows['mapWnd.popup2']['registrations'][0]['kind'], 'factory')
        self.assertEqual(rows['mapWnd.popup']['usage_count'], 1)
        for name in ('ecity.dialog', 'window.__DI', 'mapWnd.popup2', 'viewer.detail'):
            self.assertIn('src/pages/query.ts', rows[name]['usage_files'])
        self.assertNotIn('mapWnd.ignored', rows)
        self.assertNotIn('mapWnd.fake', rows)

    def test_runtime_gaps_are_advisory_and_match_whole_members(self):
        out = self.valid_output()
        for idx in range(5):
            self.write(f'src/pages/page{idx}.ts', 'mapWnd.popup.show();')
        self.write('src/pages/detail.ts', 'mapWnd.popup2();')
        self.write('docs/knowledge/09-功能场景案例说明.md', '示例 $.ecity.mapWnd.popup2()')
        snapshot = self.write('inventory.json', json.dumps(self.inventory()[0]))
        component = out/'12-工程组件说明.md'
        component.write_text('地图弹窗 `mapWnd.popup2()`', encoding='utf-8')
        report = audit.audit_directory(out, component_scan=snapshot)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['notice_count'], 1)
        self.assertIn('mapWnd.popup ', report['notices'][0]['detail'])
        component.write_text('地图弹窗 `mapWnd.popup.show`', encoding='utf-8')
        report = audit.audit_directory(out, component_scan=snapshot)
        self.assertEqual(report['notice_count'], 1)
        self.assertIn('09', report['notices'][0]['detail'])
        self.write('docs/knowledge/09-功能场景案例说明.md', 'mapWnd.legacy.show()')
        report = audit.audit_directory(out, component_scan=snapshot)
        self.assertEqual(report['notices'][0]['type'], 'runtime_reference_gap')

    def test_page_components_alias_renderer_and_methods(self):
        self.write('src/pages/siltation-statistics/branch-1/view/View.tsx', """
import Map, { MapFun as Alternate } from '@/components/mapNew';
import Tip from '../../components/Tip';
import YWChange from '../../components/YWChange';
const toggle = <YWChange setType={this.activeNetTypeChange} active={activeNetType} />;
import { languageChange as tr } from '@/shared';
import * as math from '@/utils/math';
import { DatePicker } from 'antd';
const page = <Map mapcfg={cfg} onLoad={ready} />;
const tip = <Tip NAME={name} averageSilt={value} />;
const picker = <DatePicker />;
tr('hidden-content'); math.distance(points);
""")
        self.write('src/components/mapNew/index.tsx', """
export function MapFun(props: ViewProps) {}
@Renderer({type: 'map-view'})
export default class MapClass {
 constructor() { context.registerComponent(this); }
 public initMap = async () => {};
 public componentWillUnmount() { scoped.unRegisterComponent(this); }
}
""")
        self.write('src/pages/siltation-statistics/components/YWChange/index.tsx',
                   'export default function YWChange() {}')
        self.write('src/pages/siltation-statistics/components/Tip/index.tsx',
                   'const Content: React.FC<TipProps> = props => <div/>; export default Content;')
        self.write('src/shared/index.ts', "export * from './helpers';")
        self.write('src/shared/helpers.ts', 'export const languageChange = s => s;')
        self.write('src/utils/math.ts', 'export function distance(points) {}')
        self.write('src/utils/snap.js', 'export default function Snap(){this.clear = function(){};}')
        self.write('backend/utils/FileTools.java', 'public class FileTools { public static String read(String p) {} }')
        self.write('src/shared/components/index.ts', "export { default as MapView } from '@/components/mapNew';")
        data = self.inventory()[0]
        index = scan.render_component_index(data)
        self.assertIn('default → Tip', index)
        self.assertIn('default → YWChange', index)
        self.assertIn('setType、active', index)
        self.assertIn('mapcfg、onLoad', index)
        self.assertIn('default → MapView → src/components/mapNew/index.tsx', index)
        rows = data['pre_extraction_hints']['component_modules']
        by = {row['path']: row for row in rows}
        component = by['src/components/mapNew/index.tsx']
        self.assertEqual(component['renderers'], ['map-view'])
        self.assertEqual([x['name'] for x in component['symbols']], ['MapFun','MapClass'])
        self.assertIn('initMap', component['methods'])
        self.assertIn('unRegisterComponent', component['lifecycle'])
        self.assertEqual(component['uses'][0]['props'], ['mapcfg','onLoad'])
        tip = by['src/pages/siltation-statistics/components/Tip/index.tsx']
        self.assertEqual(tip['page'], 'siltation-statistics')
        self.assertEqual(tip['symbols'][0]['name'], 'Content')
        self.assertEqual(tip['uses'][0]['local'], 'Tip')
        self.assertEqual(by['src/utils/math.ts']['uses'][0]['export'], 'distance')
        self.assertEqual(by['src/utils/snap.js']['methods'], ['clear'])
        self.assertEqual(by['backend/utils/FileTools.java']['methods'], ['read'])
        barrel = by['src/shared/index.ts']
        self.assertEqual(barrel['symbols'][0]['target'], 'src/shared/helpers.ts')
        self.assertEqual(barrel['uses'][0]['export'], 'languageChange')
        self.assertNotIn('hidden-content', str(rows))
        self.assertNotIn('DatePicker', str(rows))

if __name__ == '__main__':
    unittest.main()
