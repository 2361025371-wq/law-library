import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import test_system as fixtures
import data_admin

class DataUpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.incoming=self.root/'incoming.sqlite3'
        fixture=fixtures.QueryTests();fixture.setUp()
        try:
            fixture.db.execute('INSERT INTO metadata VALUES (?,?)',('schema_version',json.dumps('1')))
            fixture.db.commit()
            conn=sqlite3.connect(self.incoming);fixture.db.backup(conn);conn.close()
        finally:fixture.tearDown()
        self.data=self.root/'live';self.data.mkdir();self.live=self.data/'laws.sqlite3'
        self.patches=[patch.object(data_admin,'DATA',self.data),patch.object(data_admin,'DB',self.live)]
        for item in self.patches:item.start()

    def tearDown(self):
        for item in reversed(self.patches):item.stop()
        self.temp.cleanup()

    def test_independent_install_and_manifest(self):
        result=data_admin.install(self.incoming)
        self.assertEqual(result['counts']['versions'],2)
        self.assertEqual(data_admin.sha256(self.live),data_admin.sha256(self.incoming))
        self.assertTrue((self.data/'data-manifest.json').exists())

    def test_invalid_incoming_preserves_live_database(self):
        data_admin.install(self.incoming);before=data_admin.sha256(self.live)
        conn=sqlite3.connect(self.incoming)
        conn.execute("UPDATE sources SET source_rel='../private.txt' WHERE id='s1'")
        conn.commit();conn.close()
        with self.assertRaises(ValueError):data_admin.install(self.incoming)
        self.assertEqual(data_admin.sha256(self.live),before)

    def test_portable_migration_preserves_text_and_ids(self):
        data_admin.install(self.incoming)
        conn=sqlite3.connect(self.live)
        original=conn.execute('SELECT * FROM units ORDER BY id').fetchall();conn.close()
        # prepare_portable uses the live global; call its manifest separately.
        with patch.object(data_admin,'manifest',return_value={}):data_admin.prepare_portable()
        conn=sqlite3.connect(self.live)
        try:
            self.assertEqual(original,conn.execute('SELECT * FROM units ORDER BY id').fetchall())
            self.assertEqual(conn.execute('SELECT count(*) FROM sources WHERE source_path<>source_rel').fetchone()[0],0)
            self.assertEqual(conn.execute('SELECT count(*) FROM unit_fts').fetchone()[0],len(original))
        finally:conn.close()

if __name__=='__main__':unittest.main()
