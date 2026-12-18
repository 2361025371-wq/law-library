"""Generate configuration for the current install, never ship machine paths."""
import argparse
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
from settings import BASE,project_path

def install_relative(value,root):
    path=Path(value).expanduser()
    if not path.is_absolute():return path.as_posix()
    try:return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:return str(path.resolve())

def local_runtime(root):
    # A packaged desktop app must not launch its GUI process as Python.
    for name in ('law-mcp.exe','law-mcp'):
        executable=root/name
        if executable.is_file():return str(executable),['--transport','stdio']
    candidates=[root/'python'/'python.exe',root/'python'/'bin'/'python3',root/'.venv'/'Scripts'/'python.exe',root/'.venv'/'bin'/'python']
    interpreter=next((str(path) for path in candidates if path.is_file()),None)
    if interpreter is None:
        if getattr(sys,'frozen',False):raise ValueError('安装包需要包含 law-mcp 可执行程序或 Python 运行时')
        interpreter=str(Path(sys.executable).with_name('python.exe')) if Path(sys.executable).name.lower()=='pythonw.exe' else sys.executable
    return interpreter,['-X','utf8',str(root/'mcp_server.py'),'--transport','stdio']

def local_config(data_dir=None,source_root=None,install_dir=None):
    root=Path(install_dir).resolve() if install_dir else BASE
    if (root/'start-web.sh').is_file():
        # macOS/Linux portable package: use python3 from PATH and absolute data paths.
        command='python3'
        args=['-X','utf8',str(root/'app'/'mcp_server.py'),'--transport','stdio']
        if os.environ.get('LAW_CONFIG'):args+=['--config',str(project_path(os.environ['LAW_CONFIG']).resolve())]
        if data_dir:args+=['--data-dir',str(Path(data_dir).resolve())]
        if source_root:args+=['--source-root',str(Path(source_root).resolve())]
        return {'mcpServers':{'national-laws-local':{'command':command,'args':args}}}
    command,args=local_runtime(root)
    if os.environ.get('LAW_CONFIG'):args+=['--config',install_relative(project_path(os.environ['LAW_CONFIG']),root)]
    if data_dir:args+=['--data-dir',install_relative(data_dir,root)]
    if source_root:args+=['--source-root',install_relative(source_root,root)]
    return {'mcpServers':{'national-laws-local':{'command':command,'args':args}}}

def remote_config(url,token='YOUR_API_TOKEN'):
    parsed=urlsplit(url)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('请输入不含凭据或查询参数的 HTTP(S) MCP URL')
    if parsed.scheme!='https' and parsed.hostname not in ('localhost','127.0.0.1','::1'):
        raise ValueError('非本机远程接入必须使用 HTTPS')
    return {'mcpServers':{'national-laws-remote':{'url':url,'headers':{'Authorization':'Bearer '+(token or 'YOUR_API_TOKEN')}}}}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Generate MCP client JSON')
    parser.add_argument('--remote-url'); parser.add_argument('--output',default=str(BASE/'mcp-config.json')); parser.add_argument('--install-dir')
    args=parser.parse_args()
    from storage import CONFIG
    value=remote_config(args.remote_url) if args.remote_url else local_config(CONFIG['data_dir'],CONFIG['source_root'],args.install_dir)
    destination=Path(args.output)
    destination.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('已生成：'+str(destination.resolve()))
