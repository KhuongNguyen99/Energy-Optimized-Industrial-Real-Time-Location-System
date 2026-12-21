from pathlib import Path
import io, unittest, sys, dataclasses
from collections import Counter
from brackets import bracket, PERIOD, MOD
from collector import decode, stream, SequenceMonitor, REFERENCE, MASK
from slot_plan import allocate,check

ROOT=Path(__file__).resolve().parents[1]
GOLD=bytes.fromhex((ROOT/'firmware/tests/golden.hex').read_text())
class System(unittest.TestCase):
    def test_format(self):
        p=decode(GOLD)
        r,=p.records
        self.assertEqual((p.anchor,p.session,p.seq),(0x01020304,0x11223344,0))
        self.assertEqual((r.source,r.seq,r.ticks,r.flags,r.status,r.quality,r.phase_q11,r.motion.hex()),
            (0x89abcdef,0x10203040,0xabcdef0123,0x3d,0x55667788,-2,-4096,'010203073412'))
    def test_reject(self):
        for bad in [GOLD[:7],GOLD[:-1],GOLD+b'x',b'Z'+GOLD[1:]]:
            with self.assertRaises(ValueError):decode(bad)
        for i,v in [(5,31),(7,1),(21,0),(45,8),(47,17),(71,1)]:
            with self.assertRaises(ValueError):decode(GOLD[:i]+bytes([v])+GOLD[i+1:])
        with self.assertRaises(ValueError):list(stream(io.BytesIO(b'\x00\x48'+GOLD[:-1])))
    def test_seq(self):
        p=decode(GOLD)
        m=SequenceMonitor(2)
        result=[m.observe(dataclasses.replace(p,seq=x)) for x in [MASK,0,3,2,3]]
        self.assertEqual(result,[('first',0),('next',0),('gap',2),('late_or_duplicate',0),('late_or_duplicate',0)])
        self.assertEqual(m.observe(dataclasses.replace(p,session=1)),('first',0))
    def test_brackets(self):
        patch=dataclasses.replace
        p=decode(GOLD)
        tag=patch(p.records[0],ticks=20,flags=1)
        a=patch(tag,source=15,seq=MASK,flags=1|REFERENCE,ticks=MOD-20)
        b=patch(a,seq=0,ticks=PERIOD-20)
        packets=[patch(p,seq=i,records=(o,)) for i,o in enumerate((a,tag,b))]
        row,=bracket(packets,15)
        self.assertEqual((row['elapsed_ticks'],row['phase_q11']),(40,None))
        for invalid in [patch(packets[2],seq=4),patch(packets[2],session=2),
                        patch(packets[2],records=(patch(b,seq=1),)),patch(packets[2],records=(patch(b,ticks=100),))]:
            self.assertEqual(list(bracket(packets[:2]+[invalid],15)),[])
        self.assertEqual(list(bracket(packets,999)),[])
    def test_schedule(self):
        rows=list(allocate())
        self.assertAlmostEqual(check(rows),117.755)
        self.assertEqual(len(rows),5000)
        self.assertEqual(Counter(r[1] for r in rows),{5:2500,9:2500})
        self.assertEqual(set(Counter(r[1:3] for r in rows[:1000]).values()),{20})
        with self.assertRaises(ValueError):check(rows,air_us=463.527)
        with self.assertRaises(ValueError):check(rows,error_us=200)
        with self.assertRaises(ValueError):check(rows[:-1]+[(5000,*rows[0][1:])])
        with self.assertRaises(ValueError):list(allocate(5001))
    def test_C_integration(self):
        with open(FIXTURE,'rb') as f:packets=list(stream(f))
        self.assertEqual(len(packets),808)
        self.assertEqual(sum(len(p.records) for p in packets),20208)
        self.assertTrue(all(p.errors==p.drops==0 for p in packets))
        rows=list(bracket(packets,90001))
        self.assertEqual(len(rows),20000)
        index={i:(c,t,s) for i,c,t,s,_ in allocate()}
        hits=Counter()
        for r in rows:
            i=r['tag']
            ch,epoch,slot=index[i]
            self.assertEqual((r['channel'],r['seq'],r['ref']),(ch,i+10000,(MASK-10+epoch)&MASK))
            self.assertLess(abs(r['nominal_offset_ns']-(2000+950*slot)*1000),0.01)
            hits[i,r['anchor']]+=1
        expected={(i,100+k):1 for i in range(1,5001) for k in range((i-1)%2,8,2)}
        self.assertEqual(hits,expected)
if __name__=='__main__':
    FIXTURE=sys.argv.pop(1)
    unittest.main(verbosity=2)

