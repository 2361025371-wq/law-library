import urllib.request
from storage import CONFIG
try:
    req=urllib.request.Request(f"http://127.0.0.1:{CONFIG['port']}/api/shutdown",data=b'',headers={'X-Local-Request':'1'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=5) as response: print(response.read().decode('utf-8'))
except Exception as exc: print('服务未运行，或暂时无法停止：'+str(exc))
