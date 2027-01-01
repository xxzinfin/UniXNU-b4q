import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from inspect_phone import collect, PROPS, Stop

class Inspection(unittest.TestCase):
    def fake(self,device='b4q',chip='0x07030002'):
        def run(*a):
            if a==('get-state',): return 'device'
            self.assertEqual(a[0],'shell')
            for s in ('su ', 'dd ', 'reboot', 'serialno','imei','pull ','push '):
                self.assertNotIn(s,a[1])
            fields=[device,'SM-F721B']+['']*(len(PROPS)-2)
            fields+=['Physical size: 1080x2640','Adreno 730',chip,'4096','MemTotal: 7600000 kB','boot\ndtbo\nother']
            self.assertEqual(a[1].count('__B4Q_FIELD__'),len(fields)-1)
            return '__B4Q_FIELD__\n'.join(fields)
        return run
    def test_b4q(self):
        r=collect(self.fake())
        self.assertTrue(r['reference_match'])
        self.assertEqual(r['visible_partition_labels'],['boot','dtbo'])
    def test_unknown(self):
        self.assertIsNone(collect(self.fake(chip=''))['reference_match'])
    def test_other_revision(self):
        self.assertFalse(collect(self.fake(chip='0x07030001'))['reference_match'])
    def test_other_product(self):
        with self.assertRaises(Stop): collect(self.fake(device='other'))
    def test_no_authorization(self):
        with self.assertRaises(Stop): collect(lambda *_:'unauthorized')
    def test_invalid(self):
        with self.assertRaises(Stop): collect(lambda *_:'device')
if __name__=='__main__': unittest.main()
