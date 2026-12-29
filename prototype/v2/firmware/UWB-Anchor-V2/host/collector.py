"""Anchor V2 bench receiver. Standard library only. Emits TDoA measurements, never a synthetic fix."""
import argparse
import binascii
import collections
import dataclasses
import ipaddress
import itertools
import json
import math
from pathlib import Path
import socket
import struct
import sys
import time

HEADER = struct.Struct('<4sHBB6I')
WIRE = struct.Struct('<2sBBIII5s6sHBH')
MASK = (1 << 40) - 1
MASK32 = (1 << 32) - 1
PERIOD = 6_389_760_000  # 0.1 s at DW timestamp resolution
METRES = 299_702_547 / 63_897_600_000
HOLD = .45   # 300 ms clock window + allowance for unequal transport delay
MAX_PENDING = 8192


@dataclasses.dataclass(frozen=True, slots=True)
class Record:
    kind: int
    channel: int
    serial: int
    source: int
    seq: int
    stamp: int
    motion: bytes
    drops: int
    domain: int


def decode(raw):
    if len(raw) < 64:
        raise ValueError('short')
    magic, aid, count, version, session, pkt, *counters = HEADER.unpack_from(raw)
    if magic != b'AV2D' or version != 1 or not aid or not 1 <= count <= 40 or len(raw) != 32 + 32 * count:
        raise ValueError('header')
    records = []
    for off in range(32, len(raw), 32):
        sync, k, ch, serial, src, seq, ts, motion, drops, domain, crc = WIRE.unpack_from(raw, off)
        if sync != b'A2' or crc != binascii.crc_hqx(raw[off:off+30], 65535):
            raise ValueError('CRC')
        stamp = int.from_bytes(ts, 'little')
        if not (ch in (5, 9) and (k == 1 and 1 <= src <= 2 or k == 2 and 1 <= src <= 5000
                 or k in (3, 4) and not src or k == 5 and not src and not stamp)):
            raise ValueError('record')
        records.append(Record(k, ch, serial, src, seq, stamp, motion, drops, domain))
    return aid, session, pkt, counters, records


def signed(a, b):
    return ((a - b + (1 << 39)) & MASK) - (1 << 39)


def estimate(marks, tx, stamp, span):
    """Interpolate in the transmitter clock. RX event includes sync propagation."""
    lo = hi = None
    for seq, local in marks.items():
        if seq not in tx:
            continue
        d = signed(stamp, local)
        if d >= 0 and (lo is None or d < lo[0]):
            lo = d, seq
        if d < 0 and (hi is None or -d < hi[0]):
            hi = -d, seq
    if not lo or not hi:
        return None
    steps = (hi[1] - lo[1]) & MASK32
    if not 1 <= steps <= span:
        return None
    remote = (tx[hi[1]] - tx[lo[1]]) & MASK
    local = lo[0] + hi[0]
    if abs(remote - steps*PERIOD) > 1024 or abs(local - remote) > remote * 100e-6:
        return None
    return (tx[lo[1]] + (lo[0] * remote + local//2)//local) & MASK, steps


class Cell:
    def __init__(self, config, span=1):
        self.net = config['domain']
        self.ref = config['reference']
        self.channel = config['channel']
        self.span = span
        self.nodes = {a['id']: a for a in config['anchors']}
        if (len(self.nodes) != len(config['anchors']) or len(self.nodes) < 3
                or self.ref not in self.nodes or self.channel != 5 or span not in (1, 2, 3)
                or type(self.net) is not int or not 0 <= self.net <= 255):
            raise ValueError('cell configuration')
        self.surveyed = all(a['xyz_m'] is not None and a['bias_m'] is not None for a in self.nodes.values())
        ips = set()
        for i, a in self.nodes.items():
            if type(i) is not int or not 1 <= i <= 65535 or a['ip'] in ips:
                raise ValueError('identity')
            ips.add(str(ipaddress.IPv4Address(a['ip'])))
            if self.surveyed and (len(a['xyz_m']) != 3 or
                                  not all(math.isfinite(x) for x in [*a['xyz_m'],a['bias_m']])):
                raise ValueError('survey')
        if self.surveyed:
            p = self.nodes[self.ref]['xyz_m']
            self.adjust = {i: math.dist(a['xyz_m'],p) - a['bias_m'] for i,a in self.nodes.items()}
        self.state = {}
        self.retired = {a: collections.deque(maxlen=8) for a in self.nodes}
        self.stats = collections.Counter()
        self.health = {}
        self.clear()

    def clear(self):
        self.marks = {a: collections.OrderedDict() for a in self.nodes}
        self.mark_times = {a: {} for a in self.nodes}
        self.pending = collections.OrderedDict()

    def receive(self, datagram, addr, now):
        aid, session, pkt, counters, records = datagram
        if aid not in self.nodes or self.nodes[aid]['ip'] != addr:
            raise ValueError('sender')
        if any(r.domain != self.net or r.channel != self.channel for r in records):
            raise ValueError('domain or channel')
        if any(r.kind in (3, 4) and ((r.kind == 4) != (aid == self.ref)) for r in records):
            self.clear()
            raise ValueError('conflicting reference')
        prior = self.state.get(aid)
        if session in self.retired[aid]:
            self.stats['old_session'] += 1
            return
        last = None
        if prior:
            if session != prior[0]:
                self.retired[aid].append(prior[0])
                self.clear()
                self.stats['bridge_restart'] += 1
            else:
                step = (pkt - prior[1]) & MASK32
                if not 0 < step < 1 << 31:
                    self.stats['duplicate_or_late'] += 1
                    return
                self.stats['udp_gap'] += step - 1
                last = prior[2]
                if now - prior[3] > 1:
                    self.clear()
                    self.stats['stream_resumed'] += 1
        self.stats['records'] += len(records)
        for r in records:
            if last is not None:
                step = (r.serial - last) & MASK32
                if not 0 < step < 1 << 31:
                    self.clear()
                    self.stats['radio_discontinuity'] += 1
                else:
                    self.stats['serial_gap'] += step - 1
            last = r.serial
            if r.kind in (3, 4):
                marks = self.marks[aid]
                if r.seq in marks and marks[r.seq] != r.stamp:
                    self.clear()
                    self.stats['conflicting_mark'] += 1
                    marks = self.marks[aid]
                marks[r.seq] = r.stamp
                self.mark_times[aid][r.seq] = now
                if len(marks) > 14:
                    old, _ = marks.popitem(last=False)
                    del self.mark_times[aid][old]
            elif r.kind in (1, 2):
                key = r.kind, r.source, r.seq
                if key not in self.pending and len(self.pending) >= MAX_PENDING:
                    self.pending.popitem(last=False)
                    self.stats['overload'] += 1
                _, copies = self.pending.setdefault(key, (now, {}))
                if aid in copies and copies[aid].stamp != r.stamp:
                    self.stats['id_collision'] += 1
                    copies[None] = r
                copies[aid] = r
        self.state[aid] = (session, pkt, last, now)
        self.health[aid] = dict(zip(('bad_frames','queue_loss','network_loss','uart_errors'),counters),
                                session=session, radio_drops=records[-1].drops, last_rx=now)

    def flush(self, now):
        # A heartbeat may continue when reference RF fails. Do not reuse an old
        # bracket after the 40-bit clock wraps, even if Ethernet remains live.
        for aid, marks in self.marks.items():
            while marks and now-self.mark_times[aid][next(iter(marks))] > 1.1:
                old, _ = marks.popitem(last=False)
                del self.mark_times[aid][old]
        tx = self.marks[self.ref]
        while self.pending:
            key = next(iter(self.pending))
            born, copies = self.pending[key]
            if now - born < HOLD:
                break
            self.pending.popitem(last=False)
            if None in copies or len({r.motion for r in copies.values()}) != 1 or now-born > 1:
                self.stats['ambiguous_or_stale'] += 1
                continue
            aligned = {}
            for i,r in copies.items():
                if now-self.state[i][3] > 1 or self.ref not in self.state or now-self.state[self.ref][3] > 1:
                    continue
                result = estimate(self.marks[i], tx, r.stamp, self.span)
                if result is not None:
                    aligned[i] = result
            if len(aligned) < 3:
                self.stats['insufficient'] += 1
                continue
            pivot = min(aligned)
            ticks = {i:signed(v[0],aligned[pivot][0]) for i,v in aligned.items()}
            if max(map(abs,ticks.values()))*METRES > 1000:
                self.stats['inconsistent'] += 1
                continue
            event = dict(domain=self.net, protocol=key[0]+1, tag=key[1], seq=key[2],
                         hold_ms=round(1000*(now-born),3),
                         motion_hex=next(iter(copies.values())).motion.hex(), pivot=pivot,
                         spans={i:v[1] for i,v in aligned.items()}, raw_delta_ticks=ticks)
            if self.surveyed:
                delta = {i:dt*METRES+self.adjust[i]-self.adjust[pivot] for i,dt in ticks.items()}
                if any(abs(delta[i]-delta[j]) > math.dist(self.nodes[i]['xyz_m'],self.nodes[j]['xyz_m'])+2
                       for i,j in itertools.combinations(delta,2)):
                    self.stats['impossible_geometry'] += 1
                    continue
                event['range_difference_m'] = delta
            self.stats['bracketed'] += 1
            yield event


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('site',type=Path)
    cmd.add_argument('--span', type=int, choices=[1,2,3], default=1)
    cmd.add_argument('--port', type=int, default=47002)
    cmd.add_argument('--bind',default='0.0.0.0')
    opts = cmd.parse_args()
    cells = [Cell(c, opts.span) for c in json.loads(opts.site.read_text())['cells']]
    by_id = {a:c for c in cells for a in c.nodes}
    if not cells or len(by_id) != sum(len(c.nodes) for c in cells) or len({a['ip'] for c in cells for a in c.nodes.values()}) != len(by_id) or len({c.net for c in cells}) != len(cells):
        cmd.error('require unique anchor IDs, IP addresses and cell domains')
    invalid = collections.Counter()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4*1024*1024)
        sock.bind((opts.bind, opts.port))
        sock.settimeout(.02)
        next_report = time.monotonic()+5
        while True:
            try:
                data, (addr, _) = sock.recvfrom(2048)
                msg = decode(data)
                if msg[0] not in by_id:
                    raise ValueError('unknown ID')
                by_id[msg[0]].receive(msg, addr, time.monotonic())
            except socket.timeout:
                pass
            except ValueError as e:
                invalid[str(e)] += 1
            now = time.monotonic()
            for cell in cells:
                for event in cell.flush(now):
                    print(json.dumps(event, separators=(',',':')), flush=True)
            if now>=next_report:
                sys.stdout.flush()
                for c in cells:
                    print(json.dumps(dict(domain=c.net,stats=c.stats,health=c.health,
                            silent=[a for a in c.nodes if a not in c.state or now-c.state[a][3]>2.5],
                            rejected=invalid)),file=sys.stderr)
                next_report = now+5


if __name__ == '__main__':
    main()
