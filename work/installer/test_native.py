"""Acceptance tests against the frozen binaries, including relocation and MCP."""
import hashlib
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.parse
import urllib.request


def main():
    original = Path(sys.argv[1]).resolve()
    report = Path(sys.argv[2]).resolve()
    root = original.with_name('法律法规库 relocation test')
    original.rename(root)
    checks = []
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def run(*args, **kwargs):
        return subprocess.run([str(root/'law-library'), *args], cwd=root.parent,
            capture_output=True, text=True, encoding='utf-8', timeout=40, check=True, **kwargs)

    try:
        run('--write-config')
        config = json.loads((root/'mcp-config.json').read_text())['mcpServers']['national-laws-local']
        assert config['command'] == str(root/'law-mcp')
        checks.append('MCP config uses the relocated native backend without Python on PATH')

        def rpc(method, params):
            message = {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}
            result = subprocess.run([config['command'], *config['args']], cwd=root.parent,
                input=json.dumps(message)+'\n', capture_output=True, text=True, encoding='utf-8', timeout=60, check=True)
            reply = json.loads(result.stdout)
            assert 'error' not in reply, reply
            assert not reply['result'].get('isError'), reply
            return reply['result']

        def call(name, arguments):
            value = rpc('tools/call', {'name': name, 'arguments': arguments})
            checks.append('MCP '+name)
            return value['structuredContent']

        assert rpc('initialize', {'protocolVersion': '2025-11-25', 'capabilities': {},
            'clientInfo': {'name': 'native-qa', 'version': '1'}})['serverInfo']['name'] == 'national-laws-local'
        assert len(rpc('tools/list', {})['tools']) == 6
        found = call('search_laws', {'query': '民法典', 'scope': 'title', 'limit': 3})
        assert found['total'] > 0
        version_id = found['items'][0]['version_id']
        law = call('get_law', {'version_id': version_id, 'include_content': True, 'limit': 3})
        unit = law['units'][0]
        call('get_article', {'unit_id': unit['id']})
        with sqlite3.connect((root/'data'/'laws.sqlite3').as_uri()+'?mode=ro', uri=True) as database:
            pair_version = database.execute('SELECT min(id) FROM versions GROUP BY family_id HAVING count(*) > 1 LIMIT 1').fetchone()[0]
        versions = call('list_versions', {'version_id': pair_version})
        ids = [v['version_id'] for v in versions['items']]
        call('compare_versions', {'left_version_id': ids[0], 'right_version_id': ids[-1], 'limit': 2})
        call('get_catalog', {})
        checks.append('Frozen MCP initialize and all six tools from a Unicode path')

        settings = json.loads((root/'config.json').read_text())
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1', 0))
            occupied.listen()
            settings['port'] = occupied.getsockname()[1]
            (root/'config.json').write_text(json.dumps(settings), encoding='utf-8')
            run('--no-open')
        selected = json.loads((root/'config.json').read_text())['port']
        assert selected != settings['port']
        base = 'http://127.0.0.1:'+str(selected)

        def get(path):
            with opener.open(base+path, timeout=40) as response:
                return response.read()

        health = json.loads(get('/api/health'))
        assert health['install_root'] == str(root)
        assert b'<html' in get('/').lower()
        assert json.loads(get('/api/search?'+urllib.parse.urlencode({'query': '民法典', 'limit': 2})))['total'] > 0
        checks.append('Native launcher, occupied-port fallback, health, web UI and HTTP search')
        run('--stop')
        for _ in range(50):
            try:
                get('/api/health')
            except OSError:
                break
            time.sleep(0.1)
        else:
            raise AssertionError('Shutdown did not stop the service')
        checks.append('Graceful shutdown')
    finally:
        try:
            run('--stop')
        finally:
            root.rename(original)
    report.write_text(json.dumps({'passed': True, 'checks': checks,
        'platform': sys.platform, 'database_sha256': hashlib.file_digest(
        (original/'data'/'laws.sqlite3').open('rb'), 'sha256').hexdigest()}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'passed': True, 'checks': checks}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
