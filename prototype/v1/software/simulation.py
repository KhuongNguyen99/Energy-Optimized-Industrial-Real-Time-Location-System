"""Local demonstration only. Synthetic U2/M2 frames use the actual parser and EKF."""
import asyncio
import math
import time

import numpy as np

from tracking import IDS, TAGS, UplinkPositionStream, receiver
from fusion import LIGHT_M_PER_S, TICKS_PER_SECOND
from uplink import PACKET, WRAP, parse_uplink_packet

DEMO = ({i: (np.array([x, y, 2.6]), 0.) for i, (x, y) in
         enumerate(((0., 0.), (24., 0.), (24., 14.), (0., 14.)), 1)}, 1.3)


def transmit(session, stream, step, now):
    sites, height = DEMO
    t = step * .5
    for tag in TAGS:
        if tag == 1:
            xy = (8 + 5.7 * math.sin(t * .19), 8 + 3.6 * math.cos(t * .29))
        else:
            xy = (16 + 5.2 * math.cos(t * .22), 6 + 3.3 * math.sin(t * .32))
        point = np.array([*xy, height])
        seq = step + tag * 101
        for i in IDS:
            # The anchor's clock scales its local span and its measured delay.
            rate = TICKS_PER_SECOND * (1 + i * .000016)
            span = round(rate * .1)
            delay = (math.dist(point, sites[i][0]) - math.dist(sites[i][0], sites[1][0])) / LIGHT_M_PER_S
            dt = round((.038 * tag + delay) * rate)
            flags = 9 | (1 << tag) | (16 if dt >= WRAP else 0)
            wire = PACKET.pack(b"U2", i, flags, seq, 5 * step, span-WRAP, dt % WRAP)
            report = parse_uplink_packet(wire, i)
            motion = receiver.MOTION_PACKET.pack(b"M2", i, 1 << (tag-1), seq,
                                                 5, 7, 62, 7, 1100, 3, 6, 61, 7, 1050)
            sample, = receiver.parse_motion_packet(motion, i)
            for item in (report, sample):
                session.emit(item.event())
                stream.add(item, now)
    for event in stream.flush(now):
        session.emit(event)


async def play(session):
    session.set_geometry(DEMO)
    for i in IDS:
        session.link(i, "connected")
    stream = UplinkPositionStream(DEMO, settle_s=0)
    step = 0
    while True:
        transmit(session, stream, step, time.monotonic())
        step += 1
        if step >= 24:
            await asyncio.sleep(.5)
        elif step % 4 == 0:
            await asyncio.sleep(0)
