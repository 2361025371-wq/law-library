import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import client_config
import settings
import test_system as fixtures

class InstalledMCPTests(unittest.TestCase):
    def test_packaged_entry_uses_install_root_and_relative_data(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'法律 APP & MCP';root.mkdir();(root/'law-mcp.exe').touch()
            with patch.dict(os.environ,{},clear=True):
                server=client_config.local_config(root/'data',root/'sources',install_dir=root)['mcpServers']['national-laws-local']
            self.assertEqual(Path(server['command']),(root/'law-mcp.exe').resolve())
            self.assertEqual(server['args'],['--transport','stdio','--data-dir','data','--source-root','sources'])

    def test_portable_uses_python3_and_absolute_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'portable';(root/'app').mkdir(parents=True)
            (root/'start-web.sh').write_text('#!/bin/sh\n',encoding='utf-8')
            (root/'app/mcp_server.py').touch()
            server=client_config.local_config(root/'data',root/'sources',install_dir=root)['mcpServers']['national-laws-local']
            self.assertEqual(server['command'],'python3')
            self.assertEqual(server['args'][:5],['-X','utf8',str((root/'app/mcp_server.py').resolve()),'--transport','stdio'])
            self.assertEqual(server['args'][-4:],['--data-dir',str((root/'data').resolve()),'--source-root',str((root/'sources').resolve())])

    def test_bundled_python_precedes_web_interpreter(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'python').mkdir();(root/'python/python.exe').touch()
            command,args=client_config.local_runtime(root)
            self.assertEqual(command,str(root/'python/python.exe'))
            self.assertEqual(args[2],str(root/'mcp_server.py'))

    def test_native_backend_needs_no_python_on_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'法律库 native';root.mkdir();(root/'law-mcp').touch()
            with patch.object(sys,'frozen',True,create=True),patch.dict(os.environ,{},clear=True):
                server=client_config.local_config(root/'data',root/'sources',install_dir=root)['mcpServers']['national-laws-local']
            self.assertEqual(Path(server['command']),(root/'law-mcp').resolve())
            self.assertEqual(server['args'],['--transport','stdio','--data-dir','data','--source-root','sources'])

    def test_external_data_path_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'install';root.mkdir();external=Path(temp)/'separate data'
            with patch.dict(os.environ,{},clear=True):
                server=client_config.local_config(external,install_dir=root)['mcpServers']['national-laws-local']
            self.assertEqual(server['args'][-2:],['--data-dir',str(external.resolve())])

    def test_frozen_root_and_missing_mcp_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(root/'DesktopApp.exe')):
                self.assertEqual(settings.installation_root(),root.resolve())
                with self.assertRaises(ValueError):client_config.local_runtime(root)

    def test_relocated_install_runs_from_another_working_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp);root=parent/'第一次安装 中文 & 空格';root.mkdir();(root/'data').mkdir()
            for source in settings.BASE.glob('*.py'):shutil.copy2(source,root/source.name)
            (root/'config.json').write_text(json.dumps({'data_dir':'data','source_root':'sources','runtime_dir':'runtime'}),encoding='utf-8')
            fixture=fixtures.QueryTests();fixture.setUp()
            try:
                fixture.db.commit();conn=sqlite3.connect(root/'data/laws.sqlite3');fixture.db.backup(conn);conn.close()
            finally:fixture.tearDown()
            env={k:v for k,v in os.environ.items() if not k.startswith('LAW_')}
            message={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'民法典1260','view':'articles'}}}
            for attempt in range(2):
                with patch.dict(os.environ,{},clear=True):server=client_config.local_config(root/'data',root/'sources',install_dir=root)['mcpServers']['national-laws-local']
                result=subprocess.run([server['command'],*server['args']],cwd=parent,env=env,input=json.dumps(message)+'\n',capture_output=True,text=True,encoding='utf-8',timeout=20,check=True)
                reply=json.loads(result.stdout)
                self.assertFalse(reply['result']['isError']);self.assertEqual(reply['result']['structuredContent']['total'],2)
                if attempt==0:
                    moved=parent/'第二次安装位置';assert root.resolve().is_relative_to(parent.resolve()) and moved.resolve().is_relative_to(parent.resolve())
                    root.rename(moved);root=moved

if __name__=='__main__':unittest.main()
