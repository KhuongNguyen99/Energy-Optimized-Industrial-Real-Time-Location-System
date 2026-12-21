"""R3RX v1 decoder and capture for a trusted test LAN. Python 3.10+."""
from __future__ import annotations
import argparse
from collections import OrderedDict
from dataclasses import dataclass
import json
import socket
import struct
import time

HEADER = struct.Struct('>4sBBBBIIIHHII')
OBS = struct.Struct('>II5sBHIhhI6s6s')
RX, REFERENCE, SYNC, STS, PHASE, MOTION, BENCH = (1 << i for i in range(7))
MASK = (1 << 32) - 1

@dataclass(frozen=True)
class Observation:
    source: int
    seq: int
    ticks: int
    channel: int
    flags: int
    status: int
    quality: int
    phase_q11: int
    reference_seq: int
    motion: bytes

@dataclass(frozen=True)
class Packet:
    anchor: int
    session: int
    seq: int
    drops: int
    errors: int
    records: tuple[Observation, ...]

def decode(payload: bytes) -> Packet:
    if len(payload) < HEADER.size:
        raise ValueError('short header')
    magic,v,hs,rs,r0,anchor,session,seq,n,r1,drops,errors = HEADER.unpack_from(payload)
    if (magic,v,hs,rs,r0,r1) != (b'R3RX',1,32,40,0,0):
        raise ValueError('wrong header')
    if not 1 <= n <= 29 or len(payload) != hs+n*rs:
        raise ValueError('bad length')
    out=[]
    for src,c,ticks,ch,f,status,q,ph,ref,motion,pad in OBS.iter_unpack(payload[hs:]):
        if ch not in (5,9) or not f & RX or f & ~127 or (f & PHASE and not f & STS) or any(pad):
            raise ValueError('invalid record')
        out.append(Observation(src,c,int.from_bytes(ticks,'big'),ch,f,status,q,ph,ref,motion))
    return Packet(anchor,session,seq,drops,errors,tuple(out))

class SequenceMonitor:
    """Track a high water mark per anchor/session. Forward gaps may include reordering."""
    def __init__(self, limit=1024):
        self.limit=limit
        self.sessions=OrderedDict()
    def observe(self, p: Packet):
        key=p.anchor,p.session
        if key in self.sessions:
            self.sessions.move_to_end(key)
            d=(p.seq-self.sessions[key]) & MASK
            if d==0 or d >= 1<<31:
                return 'late_or_duplicate',0
        else:
            if len(self.sessions)>=self.limit:
                self.sessions.popitem(last=False)
            d=0
        self.sessions[key]=p.seq
        return ('first',0) if not d else ('gap' if d>1 else 'next',d-1)

def stream(f):
    """Read the length-prefixed datagrams produced by the companion C generator."""
    while prefix:=f.read(2):
        if len(prefix)!=2: raise ValueError('truncated prefix')
        n=int.from_bytes(prefix,'big')
        if n>1192: raise ValueError('oversize')
        buf=f.read(n)
        if len(buf)!=n: raise ValueError('truncated packet')
        yield decode(buf)

def capture(ip,port,path,seconds):
    monitor=SequenceMonitor()
    counts=dict(datagrams=0,records=0,malformed=0,forward_gaps=0,late_or_duplicate=0)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,2**20)
        s.bind((ip,port))
        s.settimeout(.25)
        with open(path,'xb') as f:
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                try: data,_=s.recvfrom(65535)
                except socket.timeout: continue
                try: packet=decode(data)
                except ValueError:
                    counts['malformed']+=1
                    continue
                order,gap=monitor.observe(packet)
                counts['datagrams']+=1
                counts['records']+=len(packet.records)
                counts['forward_gaps']+=gap
                counts['late_or_duplicate']+=int(order=='late_or_duplicate')
                f.write(len(data).to_bytes(2,'big')+data)
    return counts

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_capture')
    parser.add_argument('--bind',default='127.0.0.1')
    parser.add_argument('--port',default=4242,type=int)
    parser.add_argument('--seconds',default=60,type=float)
    args=parser.parse_args()
    if not 0<args.seconds<=86400: parser.error('duration out of bounds')
    print(json.dumps(capture(args.bind,args.port,args.new_capture,args.seconds)))

