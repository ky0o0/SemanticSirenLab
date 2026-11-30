"""Mock HTTP integration, including a real ZIP CRC check. No network/audio."""
import contextlib
import importlib.util
import io
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('collection',ROOT/'scripts/collect_urtsed_e118.py')
collection=importlib.util.module_from_spec(spec);spec.loader.exec_module(collection)


class Response(io.BytesIO):
    def __init__(self,data,status,content_range):
        super().__init__(data);self.status=status;self.headers={'Content-Range':content_range}


class RangeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'.runtime')
        self.local=patch.object(collection,'LOCAL',Path(self.temp.name));self.local.start()
    def tearDown(self):self.local.stop();self.temp.cleanup()

    def test_exact_suffix_continuation(self):
        asked=[]
        def open(req,timeout):
            asked.append(req.get_header('Range'))
            return Response(b'abcd' if len(asked)==1 else b'efghij',206,
                f'bytes {0 if len(asked)==1 else 4}-9/{collection.SIZE}')
        with patch.object(collection.urllib.request,'urlopen',open):
            stream=collection.Ranges();self.assertEqual(stream.read(10),b'abcdefghij')
        self.assertEqual(asked,['bytes=0-9','bytes=4-9']);self.assertEqual(stream.fetched,10)

    def test_empty_truncation_is_bounded(self):
        with patch.object(collection.urllib.request,'urlopen',lambda *a,**k:Response(b'',206,f'bytes 0-9/{collection.SIZE}')):
            stream=collection.Ranges()
            with self.assertRaises(ValueError):stream.read(10)
        self.assertEqual(stream.requests,3);self.assertEqual(stream.position,0)

    def test_oversized_body_refused(self):
        with patch.object(collection.urllib.request,'urlopen',lambda *a,**k:Response(b'x'*11,206,f'bytes 0-9/{collection.SIZE}')):
            stream=collection.Ranges()
            with self.assertRaises(ValueError):stream.read(10)
        self.assertEqual(stream.position,0)

    def test_ignored_range_refused_before_reading(self):
        response=Response(b'whole archive must not be read',200,None)
        with patch.object(collection.urllib.request,'urlopen',lambda *a,**k:response):
            with self.assertRaises(ValueError):collection.Ranges().read(10)

    def test_archive_size_change_refused(self):
        with patch.object(collection.urllib.request,'urlopen',lambda *a,**k:Response(b'x'*10,206,'bytes 0-9/100')):
            with self.assertRaises(ValueError):collection.Ranges().read(10)

    def test_size_budget_refused_before_network(self):
        with patch.object(collection.urllib.request,'urlopen',side_effect=AssertionError('unexpected network')):
            stream=collection.Ranges();stream.fetched=32*1024*1024
            with self.assertRaises(RuntimeError):stream.read(1)
            with self.assertRaises(ValueError):stream.seek(-1)

    def zip_server(self,corrupt=False):
        memory=io.BytesIO();payload=b'complete verified artificial unit-test payload'*20
        with zipfile.ZipFile(memory,'w',compression=zipfile.ZIP_STORED) as z:z.writestr('audio/test.bin',payload)
        data=bytearray(memory.getvalue())
        if corrupt:data[50]^=1
        calls=[]
        def open(req,timeout):
            start,end=map(int,re.fullmatch(r'bytes=(\d+)-(\d+)',req.get_header('Range')).groups())
            calls.append((start,end));part=bytes(data[start:end+1])
            if len(calls)%2==0 and len(part)>4:part=part[:len(part)//2]
            return Response(part,206,f'bytes {start}-{end}/{len(data)}')
        with patch.object(collection,'SIZE',len(data)),patch.object(collection.urllib.request,'urlopen',open):
            with zipfile.ZipFile(collection.Ranges()) as z:result=z.read('audio/test.bin')
        return result,payload

    def test_real_zip_read_with_truncation(self):
        actual,expected=self.zip_server();self.assertEqual(actual,expected)

    def test_bad_crc_is_not_accepted(self):
        with self.assertRaises(zipfile.BadZipFile):self.zip_server(corrupt=True)


if __name__=='__main__':unittest.main()
