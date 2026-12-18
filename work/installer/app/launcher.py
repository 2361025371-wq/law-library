"""Launch the service belonging to this installation, then open its UI."""
import json
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from storage import BASE, RUNTIME, CONFIG, DB


def service_info():
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{CONFIG['port']}/api/health", timeout=1) as response:
            info = json.load(response)
        return info if info.get('app') == 'national-laws-local' else None
    except Exception:
        return None


def health():
    info = service_info()
    return bool(info and info.get('install_root') == str(BASE))


def choose_port():
    if health():
        return
    preferred = CONFIG['port']
    for port in dict.fromkeys([preferred, *range(8877, 8908)]):
        try:
            with socket.socket() as probe:
                if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                    probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                probe.bind(('127.0.0.1', port))
        except OSError:
            continue
        if port != preferred:
            path = BASE / 'config.json'
            value = json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
            value['port'] = port
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            CONFIG['port'] = port
        return
    raise ValueError('本地端口均被占用，请关闭重复运行的程序后重试。')


def launch(open_browser=True):
    RUNTIME.mkdir(parents=True, exist_ok=True)
    if CONFIG['host'] not in ('127.0.0.1', 'localhost'):
        raise ValueError('本地启动请使用回环地址。')
    if not DB.exists():
        raise ValueError('数据库缺失，请重新安装完整安装包。')
    choose_port()
    if not health():
        backend = BASE / ('law-mcp.exe' if sys.platform == 'win32' else 'law-mcp')
        command = [str(backend), '--serve', '--port', str(CONFIG['port'])] if getattr(sys, 'frozen', False) else [sys.executable, '-X', 'utf8', str(BASE / 'app.py'), '--port', str(CONFIG['port'])]
        with (RUNTIME / 'server.log').open('a', encoding='utf-8') as log:
            process = subprocess.Popen(command, cwd=BASE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        (RUNTIME / 'server.pid').write_text(str(process.pid), encoding='ascii')
        for _ in range(150):
            if health():
                break
            if process.poll() is not None:
                raise ValueError('服务启动失败，请查看安装目录 runtime/server.log。')
            time.sleep(.1)
        else:
            raise ValueError('服务未能按时启动，请查看安装目录 runtime/server.log。')
    if open_browser:
        webbrowser.open(f"http://127.0.0.1:{CONFIG['port']}")
