import hashlib
import http.client
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch
import test_system as fixtures
import app
import catalog
import mcp_server
import storage
from mcp_http import BoundedHTTPServer, MCPHandler
from security import RateLimiter

TOKEN='test-token-'+('a'*48)

class RemoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(); cls.root=Path(cls.temp.name)
        fixture=fixtures.QueryTests(); fixture.setUp()
        try:
            fixture.db.commit()
            db=sqlite3.connect(cls.root/'laws.sqlite3'); fixture.db.backup(db); db.close()
        finally: fixture.tearDown()
        cls.source=cls.root/'sources'; cls.source.mkdir()
        cls.body=b'indexed source bytes'; (cls.source/'file.docx').write_bytes(cls.body)
        db=sqlite3.connect(cls.root/'laws.sqlite3')
        db.execute('UPDATE sources SET source_rel=?,source_path=?,sha256=? WHERE id=?',('file.docx',str(cls.root/'private.txt'),hashlib.sha256(cls.body).hexdigest(),'s1'))
        db.commit(); db.close()
        (cls.root/'private.txt').write_text('SECRET_FILE')
        cls.dbpatch=patch.object(storage,'DB',cls.root/'laws.sqlite3'); cls.dbpatch.start()
        cls.confpatch=patch.dict(storage.CONFIG,{'api_tokens':[TOKEN],'source_root':str(cls.source),'public_url':'','allowed_hosts':[],'allowed_origins':[],'rate_limit':1000,'rate_window':60}); cls.confpatch.start()
        cls.server=BoundedHTTPServer(('127.0.0.1',0));cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
        cls.confpatch.stop();cls.dbpatch.stop();cls.temp.cleanup()

    def setUp(self): MCPHandler.limiter=RateLimiter()

    def request(self,path='/mcp',method='POST',body=None,token=TOKEN,headers=None):
        h={'Accept':'application/json, text/event-stream','Content-Type':'application/json','MCP-Protocol-Version':'2025-11-25'}
        if token: h['Authorization']='Bearer '+token
        h.update(headers or {})
        if isinstance(body,(dict,list)): body=json.dumps(body).encode()
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        conn.request(method,path,body=body,headers=h)
        r=conn.getresponse();status=r.status;hs=dict(r.getheaders());raw=r.read();conn.close()
        return status,hs,raw

    def call(self,name,args=None):
        status,_,raw=self.request(body={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':name,'arguments':args or {}}})
        self.assertEqual(status,200);return json.loads(raw)['result']

    def test_initialize_notification_tools_and_six_real_calls(self):
        status,headers,raw=self.request(body={'jsonrpc':'2.0','id':0,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}})
        self.assertEqual(status,200);self.assertNotIn('Mcp-Session-Id',headers)
        self.assertEqual(json.loads(raw)['result']['protocolVersion'],'2025-11-25')
        self.assertEqual(self.request(body={'jsonrpc':'2.0','method':'notifications/initialized'})[::2],(202,b''))
        self.assertEqual(len(json.loads(self.request(body={'jsonrpc':'2.0','id':1,'method':'tools/list'})[2])['result']['tools']),6)
        cases=[('search_laws',{'query':'民法典1260','view':'articles'}),('get_law',{'version_id':'v1'}),('get_article',{'version_id':'v1','article_number':1260}),('list_versions',{'version_id':'v1'}),('compare_versions',{'left_version_id':'v1','right_version_id':'v2'}),('get_catalog',{})]
        for name,args in cases:
            with self.subTest(name=name):
                result=self.call(name,args);self.assertFalse(result['isError']);self.assertIn('data_updated_at',result['structuredContent'])
                self.assertNotIn('SECRET_FILE',json.dumps(result))

    def test_authentication_applies_to_all_read_apis(self):
        for path,method in [('/mcp','POST'),('/mcp','GET'),('/mcp','DELETE'),('/api/search','GET'),('/api/source?id=s1','GET'),('/api/mcp-config','GET')]:
            with self.subTest(path=path,method=method):
                self.assertEqual(self.request(path,method,token=None)[0],401)
                self.assertEqual(self.request(path,method,token='wrong')[0],401)
        self.assertEqual(self.request('/healthz','GET',token=None)[0],200)
        self.assertEqual(self.request('/readyz','GET',token=None)[0],200)

    def test_management_disabled_even_with_token_and_local_header(self):
        for path in ('/api/reindex','/api/shutdown'):
            self.assertEqual(self.request(path,headers={'X-Local-Request':'1'})[0],403)
        self.assertEqual(self.request('/api/mcp-config','GET')[0],403)
        self.assertEqual(self.request('/api/progress','GET')[0],403)

    def test_origin_host_and_protocol_checks(self):
        self.assertEqual(self.request(headers={'Origin':'https://evil.example'})[0],403)
        self.assertEqual(self.request(headers={'Host':'evil.example'})[0],403)
        self.assertEqual(self.request(headers={'Host':'evil.example','X-Forwarded-Host':'localhost'})[0],403)
        self.assertEqual(self.request(headers={'MCP-Protocol-Version':'bad'})[0],400)
        self.assertEqual(self.request(headers={'Accept':'application/json'})[0],406)
        self.assertEqual(self.request(headers={'Content-Type':'text/plain'})[0],415)
        self.assertEqual(self.request(method='GET')[0],405)
        self.assertEqual(self.request(method='DELETE')[0],405)

    def test_body_errors_and_tool_parameter_whitelist(self):
        self.assertEqual(self.request(body=b'{invalid')[0],400)
        self.assertEqual(self.request(body=[])[0],400)
        self.assertEqual(self.request(body=b'',headers={'Content-Length':'1000001'})[0],413)
        result=self.call('search_laws',{'query':'x','path':'../private.txt'})
        self.assertTrue(result['isError'])
        self.assertTrue(self.call('delete_law',{})['isError'])
        self.assertEqual(json.loads(self.request(body={'jsonrpc':'2.0','id':1,'method':'no_such_method'})[2])['error']['code'],-32601)

    def test_rate_limit_and_retry_header(self):
        with patch.dict(storage.CONFIG,{'rate_limit':2}):
            self.assertEqual(self.request('/api/search','GET')[0],200)
            self.assertEqual(self.request('/api/search','GET')[0],200)
            status,headers,_=self.request('/api/search','GET')
            self.assertEqual(status,429);self.assertGreater(int(headers['Retry-After']),0)
        limiter=RateLimiter(capacity=3)
        for i in range(20):limiter.allow(str(i),2,1)
        self.assertEqual(len(limiter.buckets),3)

    def test_database_is_read_only_and_sources_are_contained(self):
        with storage.connect() as conn:
            with self.assertRaises(sqlite3.OperationalError):conn.execute("DELETE FROM versions")
        for path in ('../private.txt','/etc/passwd','C:/private.txt','..\\private.txt'):
            with self.assertRaises(ValueError):storage.resolve_source(path)
        self.assertEqual(self.request('/api/source?id=s1','GET')[2],self.body)
        (self.source/'file.docx').write_bytes(b'changed')
        try:self.assertEqual(self.request('/api/source?id=s1','GET')[0],400)
        finally:(self.source/'file.docx').write_bytes(self.body)
        for path in ('/../../private.txt','/api/source?path=../private.txt','/config.json','/data/laws.sqlite3','/.env'):
            self.assertIn(self.request(path,'GET')[0],(400,404))

    def test_public_provenance_does_not_leak_server_paths(self):
        law=self.call('get_law',{'version_id':'v1'})['structuredContent']
        self.assertEqual(law['sources'][0]['source_path'],'file.docx')
        self.assertEqual(law['efficacy_status'],law['status'])
        self.assertIn('law_source',law);self.assertIn('version_info',law)
        self.assertIn('compliance_info',law);self.assertFalse(law['desensitized'])
        info=law['compliance_info']
        for key in ('issuing_authority','publication_date','effective_date','status','status_note','source_rel','data_snapshot_date','desensitized','desensitization_note'):
            self.assertIn(key,info)
        self.assertIn('data_version',info) if 'data_version' in info else None
        self.assertIn('legal_notice',law);self.assertIn('非官方',law['legal_notice'])
        self.assertIn('data_snapshot_date',law)
        self.assertNotIn(str(self.root),json.dumps(law,ensure_ascii=False))
        with patch.dict(mcp_server.FUNCTIONS,{'get_catalog':lambda:1/0}):
            result=self.call('get_catalog');self.assertTrue(result['isError']);self.assertNotIn('division',str(result))

    def test_missing_database_readiness(self):
        with patch.object(storage,'DB',self.root/'missing.sqlite3'):
            self.assertEqual(self.request('/readyz','GET')[0],503)
            self.assertEqual(self.request('/healthz','GET')[0],200)

if __name__=='__main__':unittest.main()
