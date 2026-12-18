"""Frozen desktop launcher, installer helper and MCP entry point."""
import json
import os
from pathlib import Path
import sys


def write_config():
    from client_config import local_config
    from storage import BASE, CONFIG
    value = local_config(CONFIG['data_dir'], CONFIG['source_root'])
    path = BASE / 'mcp-config.json'
    temp = path.with_suffix('.json.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)
    return path


def install_payload(archive):
    import zipfile
    from settings import BASE
    with zipfile.ZipFile(archive) as zipped:
        entries = zipped.infolist()
        for entry in entries:
            destination = (BASE / entry.filename).resolve()
            if not destination.is_relative_to(BASE) or ':' in entry.filename:
                raise ValueError('Invalid installation payload path')
        for number, entry in enumerate(entries, 1):
            zipped.extract(entry, BASE)
            if number % 3000 == 0:
                print(f'Installed {number}/{len(entries)} files', flush=True)
    write_config()
    (BASE / '.national-laws-install').write_text('2.0.3\n', encoding='utf-8')
    print('Installation complete', flush=True)


def stop_service():
    import urllib.request
    from storage import BASE, CONFIG
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    url = f"http://127.0.0.1:{CONFIG['port']}"
    try:
        with opener.open(url + '/api/health', timeout=2) as response:
            info = json.load(response)
    except OSError:
        return
    if info.get('install_root') != str(BASE):
        return
    request = urllib.request.Request(url + '/api/shutdown', data=b'', headers={'X-Local-Request': '1'})
    with opener.open(request, timeout=5) as response:
        if response.status != 200:
            raise ValueError('Service could not be stopped')


def main():
    args = sys.argv[1:]
    if args[:1] == ['--install-payload']:
        install_payload(args[1])
    elif args[:1] == ['--write-config']:
        write_config()
    elif args[:1] == ['--stop']:
        stop_service()
    elif args[:1] == ['--reindex']:
        from ingest import build
        build()
    elif args[:1] == ['--serve']:
        sys.argv = [sys.argv[0], *args[1:]]
        from settings import cli
        cli('streamable-http')
        from mcp_http import serve
        from storage import CONFIG
        serve(require_auth=CONFIG['host'] not in ('127.0.0.1', 'localhost') or bool(CONFIG['api_tokens']))
    elif Path(sys.executable).name.lower() in ('law-mcp.exe', 'law-mcp'):
        from settings import cli
        options = cli()
        if options.transport == 'streamable-http':
            from mcp_http import serve
            serve()
        else:
            from mcp_server import stdio_main
            stdio_main()
    else:
        if sys.stdout is None:
            sys.stdout = open(os.devnull, 'w', encoding='utf-8')
        if sys.stderr is None:
            from settings import BASE
            (BASE / 'runtime').mkdir(exist_ok=True)
            sys.stderr = open(BASE / 'runtime' / 'desktop.log', 'a', encoding='utf-8')
        write_config()
        from launcher import launch
        launch(open_browser='--no-open' not in args)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        if sys.stderr is not None:
            import traceback
            traceback.print_exc()
        if sys.platform == 'win32' and Path(sys.executable).name.lower() != 'law-mcp.exe':
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, str(error), '法律法规库', 0x10)
        sys.exit(1)
