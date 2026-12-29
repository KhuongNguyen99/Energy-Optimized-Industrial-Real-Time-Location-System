import binascii
import unittest
import os
import socket
import plan
from collector import Cell, decode, estimate, HEADER, WIRE, MASK32, MASK, PERIOD, METRES


def message(aid, rows, serial=0, session=99, pkt=0, domain=183):
    out=HEADER.pack(b'AV2D',aid,len(rows),1,session,pkt,0,0,0,0)
    for k,seq,t in rows:
        r=WIRE.pack(b'A2',k,5,serial,1 if k<3 else 0,seq,(t&MASK).to_bytes(5,'little'),
                    bytes(6),0,domain,0)[:30]
        out+=r+binascii.crc_hqx(r,65535).to_bytes(2,'little')
        serial+=1
    return out


def make(span=1, survey=False):
    cfg=plan.site(1)['cells'][0]
    if survey:
        for a,xyz in zip(cfg['anchors'],[(0,0,0),(0,3,0),(4,0,0),(4,3,0)]):
            a.update(xyz_m=xyz,bias_m=0)
    return Cell(cfg, span)


def send(cell, aid, rows, time=0, **kwargs):
    cell.receive(decode(message(aid,rows,**kwargs)),cell.nodes[aid]['ip'],time)


class Test(unittest.TestCase):
    def test_known_drift_wrap_and_limits(self):
        tx={MASK32:MASK-PERIOD+1,0:0}
        local={MASK32:0,0:PERIOD+20000}
        self.assertEqual(estimate(local,tx,PERIOD//2+10000,1), ((-PERIOD//2)&MASK,1))
        self.assertIsNone(estimate(local,tx,PERIOD+20001,1))
        local[0]+=1000000
        self.assertIsNone(estimate(local,tx,PERIOD//2,1))

    def test_missing_ref_and_wider_bracket(self):
        for periods,limit,expected in [(1,1,1),(2,1,0),(3,3,1),(4,3,0)]:
            c=make(limit,True)
            send(c,1,[(4,0,0),(4,periods,periods*PERIOD)])
            for i in (2,3,4):
                t=i*100000
                send(c,i,[(3,0,t),(1,2,t+PERIOD//2+i),(3,periods,t+periods*PERIOD)])
            self.assertEqual(list(c.flush(.29)),[])
            events=list(c.flush(.46))
            self.assertEqual(len(events),expected)
            if expected:
                self.assertAlmostEqual(events[0]['range_difference_m'][4],2+2*METRES)
                self.assertEqual(events[0]['pivot'],2)

    def test_identity_and_restarts(self):
        c=make()
        send(c,1,[(4,0,0),(2,1,3)])
        send(c,1,[(4,0,0),(2,1,3)])
        self.assertEqual(c.stats['duplicate_or_late'],1)
        send(c,1,[(4,0,0)],session=100)
        self.assertFalse(c.pending)
        send(c,1,[(4,1,PERIOD)],pkt=1)
        self.assertEqual(c.stats['old_session'],1)
        send(c,1,[(4,3,3*PERIOD)],serial=3,session=100,pkt=3)
        self.assertEqual(c.stats['serial_gap'],2)
        self.assertEqual(c.stats['udp_gap'],2)
        send(c,1,[(4,0,0)],session=100,pkt=4)
        self.assertEqual(c.stats['radio_discontinuity'],1)
        self.assertEqual(len(c.marks[1]),1)
        with self.assertRaises(ValueError):
            send(c,2,[(4,1,0)])
        self.assertFalse(c.marks[1])

    def test_conflict_bad_crc_domain_source_and_length(self):
        c=make()
        good=message(1,[(4,0,0)])
        for raw in [good[:20],good[:-1],good+b'!',good[:-1]+bytes([good[-1]^1])]:
            with self.assertRaises(ValueError): decode(raw)
        with self.assertRaises(ValueError): c.receive(decode(good),'192.168.42.12',0)
        with self.assertRaises(ValueError): send(c,1,[(4,0,0)],domain=184)
        for i in range(1,5):
            send(c,i,[(4 if i==1 else 3,1,0),(1,0,5),(1,0,11),(4 if i==1 else 3,2,PERIOD)])
        self.assertEqual(list(c.flush(.5)),[])

    def test_silent_reference_and_bad_geometry(self):
        for ref in [True,False]:
            c=make(1,True)
            for i in range(1 if ref else 2,5):
                k=4 if i==1 else 3
                send(c,i,[(k,1,0),(1,7,i*5000),(k,2,PERIOD)])
            self.assertEqual(list(c.flush(.51)),[])
            self.assertEqual(c.stats['impossible_geometry' if ref else 'insufficient'],1)

    def test_heartbeat_without_beacon_across_full_dw_wrap(self):
        c=make()
        for i in range(1,5):
            k=4 if i==1 else 3
            send(c,i,[(k,0,0),(k,1,PERIOD)])
        # No marks for a whole DW cycle, yet all transport streams stay active.
        for n in range(1,35):
            for i in range(1,5):
                send(c,i,[(5,n,0)],time=n*.5,serial=n+1,pkt=n)
        for i in range(1,5):
            send(c,i,[(2,7,PERIOD//2)],time=17.26,serial=36,pkt=35)
        self.assertEqual(list(c.flush(17.72)),[])
        self.assertEqual(c.stats['insufficient'],1)
        self.assertFalse(any(c.marks.values()))
        self.assertEqual(c.stats['stream_resumed'],0)
        for i in range(1,5):
            k=4 if i==1 else 3
            send(c,i,[(k,10,10*PERIOD),(2,8,10*PERIOD+500),(k,11,11*PERIOD)],
                 time=17.8,serial=37,pkt=36)
        self.assertEqual([e['seq'] for e in c.flush(18.3)],[8])

    @unittest.skipUnless(os.environ.get('AV2_STREAM'),'Run test.sh for C/UDP pipeline')
    def test_c_radio_to_bridge_to_local_udp(self):
        c=make()
        with open(os.environ['AV2_STREAM'],'rb') as f:
            packets=[]
            while size:=f.read(2):
                packets.append(f.read(int.from_bytes(size,'big')))
        n=len(packets)//4
        self.assertEqual(n*4,len(packets))
        events=[]
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.bind(('127.0.0.1',0))
            s.settimeout(1)
            for i in range(n):
                now=i*12.5/n
                for a in range(4):
                    s.sendto(packets[i+a*n],s.getsockname())
                    msg=decode(s.recv(2048))
                    c.receive(msg,c.nodes[msg[0]]['ip'],now)
                events.extend(c.flush(now))
        events.extend(c.flush(now+.5))
        self.assertEqual(c.stats['records'],4*(5000+126))
        self.assertFalse(c.stats['udp_gap'] or c.stats['serial_gap'])
        self.assertEqual({e['tag'] for e in events},set(range(1,5001)))
        self.assertEqual(len(events),5000)
        self.assertTrue(all(e['raw_delta_ticks']=={1:0,2:4,3:8,4:12} for e in events))
        print('20,504 records through C and UDP. Replayed 5,000 unique synchronized groups.')

    @unittest.skipUnless(os.environ.get('AV2_CELLS'),'Run test.sh for multiple domains')
    def test_five_cells_twenty_anchors(self):
        cells=[Cell(cfg) for cfg in plan.site(5)['cells']]
        streams=[[] for _ in range(20)]
        with open(os.environ['AV2_CELLS'],'rb') as f:
            while size:=f.read(2):
                msg=decode(f.read(int.from_bytes(size,'big')))
                streams[msg[0]-1].append(msg)
        self.assertEqual(len(set(map(len,streams))),1)
        results=[]
        for index,packets in enumerate(zip(*streams)):
            now=index*2.5/len(streams[0])
            for msg in packets:
                cell=cells[(msg[0]-1)//4]
                cell.receive(msg,cell.nodes[msg[0]]['ip'],now)
            for cell in cells:
                results.extend(cell.flush(now))
        for cell in cells:
            results.extend(cell.flush(now+.5))
            self.assertEqual(cell.stats['bracketed'],1000)
            self.assertFalse(cell.stats['udp_gap'] or cell.stats['serial_gap'])
        self.assertEqual(len(results),5000)
        self.assertEqual({e['tag'] for e in results},set(range(1,5001)))
        self.assertTrue(all(e['domain']==183+(e['tag']-1)//1000 for e in results))
        print('Five simulated clock domains, four receivers each, 1,000 unique IDs each.')
