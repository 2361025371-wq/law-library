"""Optional official MCP Python SDK 1.26.x compatibility test, on the real corpus."""
import asyncio
import json
import os
import secrets
import sys
import threading
from pathlib import Path
import catalog
from storage import BASE,CONFIG,DATA,atomic_json

async def main():
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.client.streamable_http import streamablehttp_client
    from mcp_http import BoundedHTTPServer
    from importlib.metadata import version
    civil=catalog.search_laws('民法55',view='articles')['items'][0]
    company=catalog.search_laws('公司法55',view='articles')['items'][0]
    versions=catalog.list_versions(version_id=company['version_id'])['items']
    cases=[('search_laws',{'query':'民法55','view':'articles'}),('get_law',{'version_id':civil['version_id'],'limit':3}),('get_article',{'version_id':civil['version_id'],'article_number':55}),('list_versions',{'version_id':company['version_id']}),('compare_versions',{'left_version_id':versions[0]['version_id'],'right_version_id':versions[1]['version_id'],'limit':3}),('get_catalog',{})]
    async def verify(session):
        initialized=await session.initialize()
        tools=await session.list_tools();assert len(tools.tools)==6
        results=[]
        for name,args in cases:
            result=await session.call_tool(name,args)
            assert not result.isError,(name,result)
            value=result.structuredContent;assert value is not None
            value.pop('elapsed_ms',None);results.append(value)
        return results,initialized.protocolVersion
    from client_config import local_config
    server_config=local_config(DATA,CONFIG['source_root'])['mcpServers']['national-laws-local']
    params=StdioServerParameters(command=server_config['command'],args=server_config['args'],env={**os.environ,'LAW_DATA_DIR':str(DATA)})
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:stdio,protocol=await verify(session)
    previous=CONFIG['api_tokens'];token=secrets.token_urlsafe(48);CONFIG['api_tokens']=[token]
    server=BoundedHTTPServer(('127.0.0.1',0))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        async with streamablehttp_client(f'http://127.0.0.1:{server.server_port}/mcp',headers={'Authorization':'Bearer '+token}) as (read,write,_):
            async with ClientSession(read,write) as session:http,http_protocol=await verify(session)
        assert stdio==http
    finally:
        server.shutdown();server.server_close();thread.join();CONFIG['api_tokens']=previous
    report={'official_sdk_version':version('mcp'),'stdio':'passed','streamable_http':'passed','protocol':protocol,'http_protocol':http_protocol,'six_tool_results_equal':True,'tools':[name for name,_ in cases]}
    atomic_json(DATA/'sdk_acceptance_report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':asyncio.run(main())
