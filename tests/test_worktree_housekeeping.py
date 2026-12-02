import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'providers/exe-dev/worktree_housekeeping.py'

class WorktreeHousekeepingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.root = self.home / 'worktrees'
        self.root.mkdir()
        self.repo = self.home / 'repo'
        self.repo.mkdir()
        self.git(self.repo, 'init', '-b', 'main')
        self.git(self.repo, 'config', 'user.email', 'fixture@example.test')
        self.git(self.repo, 'config', 'user.name', 'Fixture')
        self.git(self.repo, 'remote', 'add', 'origin', 'https://github.com/TeaShaman-cyber/test-fixture.git')
        (self.repo / 'tracked').write_text('keep')
        (self.repo / '.gitignore').write_text('node_modules/\nreports/\n')
        (self.repo / 'package-lock.json').write_text('{}')
        self.git(self.repo, 'add', '.')
        self.git(self.repo, 'commit', '-m', 'base')
        self.tree = self.root / 'finished'
        self.git(self.repo, 'worktree', 'add', '-b', 'feature', str(self.tree))
        self.head = self.git(self.tree, 'rev-parse', 'HEAD').strip()
        self.pr = {'state':'MERGED','headRefOid':self.head,'isCrossRepository':False,'url':'https://github.com/TeaShaman-cyber/test-fixture/pull/7'}
        self.bin = self.home / 'bin'; self.bin.mkdir()
        gh = self.bin / 'gh'
        gh.write_text('#!/usr/bin/env python3\nimport os\nprint(os.environ["FIXTURE_PR"])\n')
        gh.chmod(0o755)

    def git(self, path, *args):
        return subprocess.check_output(['git','-C',str(path),*args], stderr=subprocess.DEVNULL,text=True)

    def run_tool(self, *args):
        env = {**os.environ, 'HOME':str(self.home), 'PATH':str(self.bin)+os.pathsep+os.environ['PATH'], 'FIXTURE_PR':json.dumps(self.pr)}
        result = subprocess.run([sys.executable,str(SCRIPT),'--worktree',str(self.tree),'--pr','7',*args], env=env, text=True,capture_output=True,timeout=15,cwd=self.repo)
        return result, json.loads(result.stdout.splitlines()[-1]) if result.stdout else {}

    def test_dry_run_retains_exact_merged_tree(self):
        result, receipt = self.run_tool()
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(receipt['status'],'READY'); self.assertTrue(self.tree.exists())

    def test_apply_removes_only_finished_worktree(self):
        result, receipt = self.run_tool('--apply')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(receipt['status'],'REMOVED'); self.assertFalse(self.tree.exists())
        self.assertTrue((self.repo/'tracked').exists())
        self.assertNotIn(str(self.tree),self.git(self.repo,'worktree','list','--porcelain'))

    def test_unmerged_or_changed_head_is_retained(self):
        for state, oid in [('OPEN',self.head),('MERGED','0'*40)]:
            with self.subTest(state=state,oid=oid):
                self.pr.update(state=state,headRefOid=oid)
                result, receipt = self.run_tool('--apply')
                self.assertNotEqual(result.returncode,0); self.assertEqual(receipt['status'],'BLOCKED'); self.assertTrue(self.tree.exists())

    def test_untracked_and_tracked_changes_block(self):
        for name in ('new','tracked'):
            with self.subTest(name=name):
                (self.tree/name).write_text('unsaved')
                result, receipt = self.run_tool('--apply')
                self.assertNotEqual(result.returncode,0); self.assertTrue((self.tree/name).exists())
                if name=='new': (self.tree/name).unlink()

    def test_unknown_ignored_content_blocks_even_cache_cleanup(self):
        for name in ('reports','node_modules'):
            (self.tree/name).mkdir(); (self.tree/name/'data').write_text('preserve')
        result, receipt = self.run_tool('--apply','--discard-build-cache')
        self.assertNotEqual(result.returncode,0); self.assertTrue((self.tree/'reports/data').exists()); self.assertTrue((self.tree/'node_modules/data').exists())

    def test_explicit_cache_cleanup_with_tracked_lockfile(self):
        (self.tree/'node_modules').mkdir(); (self.tree/'node_modules/pkg').write_text('reproducible')
        result, receipt = self.run_tool('--apply')
        self.assertNotEqual(result.returncode,0); self.assertTrue(self.tree.exists())
        result, receipt = self.run_tool('--apply','--discard-build-cache')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr); self.assertFalse(self.tree.exists())

    def test_locked_worktree_is_retained(self):
        self.git(self.repo,'worktree','lock',str(self.tree))
        result, receipt = self.run_tool('--apply')
        self.assertNotEqual(result.returncode,0); self.assertTrue(self.tree.exists())

    def test_live_process_blocks(self):
        with subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],cwd=self.tree) as process:
            try:
                result, receipt = self.run_tool('--apply')
                self.assertNotEqual(result.returncode,0); self.assertEqual(receipt['reason'],'live process references worktree'); self.assertTrue(self.tree.exists())
            finally: process.terminate()

    def test_cross_repository_and_wrong_pr_url_block(self):
        for update in ({'isCrossRepository': True}, {'isCrossRepository': False, 'url': 'https://github.com/other/test-fixture/pull/7'}):
            with self.subTest(update=update):
                self.pr.update(update)
                result, receipt = self.run_tool('--apply')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(receipt['reason'], 'PR is not exact merged project HEAD')
                self.assertTrue(self.tree.exists())

    def test_hidden_tracked_changes_block(self):
        self.git(self.tree, 'update-index', '--assume-unchanged', 'tracked')
        (self.tree/'tracked').write_text('hidden work')
        result, receipt = self.run_tool('--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(receipt['reason'], 'hidden index entries or sparse checkout')
        self.assertEqual((self.tree/'tracked').read_text(), 'hidden work')

    def test_unknown_cache_without_lockfile_is_retained(self):
        self.git(self.tree, 'rm', 'package-lock.json')
        self.git(self.tree, 'commit', '-m', 'no lock')
        self.pr['headRefOid'] = self.git(self.tree, 'rev-parse', 'HEAD').strip()
        (self.tree/'node_modules').mkdir()
        (self.tree/'node_modules/data').write_text('keep')
        result, receipt = self.run_tool('--apply', '--discard-build-cache')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.tree/'node_modules/data').exists())

    def test_symlink_target_rejected(self):
        old = self.tree
        self.tree = self.root/'alias'
        self.tree.symlink_to(old, target_is_directory=True)
        result, receipt = self.run_tool('--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(old.exists())
