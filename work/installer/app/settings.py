"""Portable configuration. Environment > JSON > safe project defaults."""
import argparse
import json
import os
import sys
from pathlib import Path

def installation_root():
    return Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent

BASE = installation_root()
VERSION = '2.0.3'
PROJECT_URL = 'https://github.com/2361025371-wq/law-library'
DATA_SNAPSHOT_DATE = '2026-12-13'
COMMON_LAWS = ['中华人民共和国民法典','中华人民共和国刑法','中华人民共和国民事诉讼法','中华人民共和国刑事诉讼法','中华人民共和国行政诉讼法','中华人民共和国行政处罚法','中华人民共和国行政复议法','中华人民共和国公司法','中华人民共和国劳动合同法','中华人民共和国劳动法','中华人民共和国消费者权益保护法','中华人民共和国道路交通安全法','中华人民共和国治安管理处罚法','中华人民共和国行政强制法','中华人民共和国国家赔偿法','中华人民共和国律师法','中华人民共和国法律援助法']
DEFAULTS = {
    'name': '法律法规检索系统', 'data_dir': 'data', 'source_root': 'sources',
    'runtime_dir': 'runtime', 'port': 8877, 'host': '127.0.0.1',
    'public_url': '', 'allowed_hosts': [], 'allowed_origins': [],
    'rate_limit': 120, 'rate_window': 60, 'max_workers': 16,
    'query_timeout': 20, 'enable_local_admin': True,
    'common_laws': COMMON_LAWS,
}

def project_path(value):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else BASE / path).resolve()

def load():
    path = project_path(os.environ.get('LAW_CONFIG', 'config.json'))
    config = {**DEFAULTS, **(json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {})}
    for key in DEFAULTS:
        value = os.environ.get('LAW_' + key.upper())
        if value is None: continue
        if isinstance(DEFAULTS[key], bool):
            if value.lower() not in ('true', 'false', '1', '0'):
                raise ValueError('LAW_' + key.upper() + ' must be true/false')
            value = value.lower() in ('true', '1')
        elif isinstance(DEFAULTS[key], int): value = int(value)
        elif isinstance(DEFAULTS[key], list): value = [part.strip() for part in value.split(',') if part.strip()]
        config[key] = value
    for key in ('data_dir', 'source_root', 'runtime_dir'):
        config[key] = str(project_path(config[key]))
    for key in ('rate_limit', 'rate_window', 'max_workers', 'query_timeout'):
        if not isinstance(config[key], int) or config[key] < 1: raise ValueError(key + ' must be a positive integer')
    if not 0 <= int(config['port']) <= 65535: raise ValueError('Invalid port')
    if not isinstance(config['common_laws'],list) or len(config['common_laws'])>100 or any(not isinstance(title,str) or not title.strip() or len(title)>200 for title in config['common_laws']):
        raise ValueError('common_laws must be a list of at most 100 nonempty law titles')
    config['api_tokens'] = [t.strip() for t in os.environ.get('LAW_API_TOKENS', os.environ.get('LAW_API_TOKEN', '')).split(',') if t.strip()]
    return config

def cli(default_transport='stdio'):
    parser = argparse.ArgumentParser(description='法律法规只读 MCP / 网页服务')
    parser.add_argument('--transport', choices=['stdio', 'streamable-http'], default=default_transport)
    parser.add_argument('--config')
    parser.add_argument('--data-dir')
    parser.add_argument('--source-root')
    parser.add_argument('--runtime-dir')
    parser.add_argument('--host')
    parser.add_argument('--port', type=int)
    args = parser.parse_args()
    for key in ('config', 'data_dir', 'source_root', 'runtime_dir', 'host', 'port'):
        value = getattr(args, key)
        if value is not None: os.environ['LAW_' + key.upper()] = str(value)
    return args
