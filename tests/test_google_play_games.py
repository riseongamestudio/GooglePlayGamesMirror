import io
import json
import tarfile
import unittest
from google_play_games import package_bytes, PREFIX

def unity_package(items):
    buffer=io.BytesIO()
    with tarfile.open(fileobj=buffer,mode='w:gz') as archive:
        for name,data in items:
            entry=tarfile.TarInfo(name);entry.size=len(data);archive.addfile(entry,io.BytesIO(data))
    return buffer.getvalue()

def source_items():
    manifest=json.dumps(dict(name='com.google.play.games',version='2.3.0')).encode()
    items=[]
    for index,(name,data) in enumerate([('package.json',manifest),('LICENSE.txt',b'Apache-2.0'),('Runtime.cs',b'vendor\r\nbytes')]):
        items += [(str(index)+'/pathname',(PREFIX+name).encode()),(str(index)+'/asset',data),(str(index)+'/asset.meta',b'guid: '+str(index).encode())]
    return items

class RepackChecks(unittest.TestCase):
    def test_preserves_vendor_bytes_and_metadata(self):
        result=package_bytes(unity_package(source_items()),'2.3.0')
        with tarfile.open(fileobj=io.BytesIO(result)) as archive:
            self.assertEqual(archive.extractfile('package/Runtime.cs').read(),b'vendor\r\nbytes')
            self.assertEqual(archive.extractfile('package/Runtime.cs.meta').read(),b'guid: 2')
            self.assertEqual(len(archive.getmembers()),6)
        self.assertEqual(result,package_bytes(unity_package(source_items()),'2.3.0'))
    def test_rejects_wrong_identity(self):
        with self.assertRaises(ValueError):package_bytes(unity_package(source_items()),'2.2.0')
    def test_rejects_traversal(self):
        items=source_items()+[('bad/pathname',(PREFIX+'../escape').encode()),('bad/asset',b'bad')]
        with self.assertRaises(ValueError):package_bytes(unity_package(items),'2.3.0')
    def test_rejects_duplicates(self):
        items=source_items()+[('dup/pathname',(PREFIX+'Runtime.cs').encode()),('dup/asset',b'bad')]
        with self.assertRaises(ValueError):package_bytes(unity_package(items),'2.3.0')
    def test_requires_license(self):
        items=[x for x in source_items() if not x[0].startswith('1/')]
        with self.assertRaises(ValueError):package_bytes(unity_package(items),'2.3.0')
