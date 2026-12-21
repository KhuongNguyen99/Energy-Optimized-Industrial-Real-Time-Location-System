// Test the firmware's actual 40-bit clock arithmetic and BLE serialization.
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "../uplink.h"

static tag_frame_t packet(uint8_t kind,uint32_t n){
    return (tag_frame_t){.header={0xc5,(uint8_t)n,0xb7,kind,n,{'U','2'}},
                         .sample={-3,2,62,6,1010}};
}

static void check(void){
    uplink_t u={0};
    const uint64_t span=100*TICKS_MS, start=MASK40-10*TICKS_MS;
    tag_frame_t tag=packet(TAG1,UINT32_MAX), other=packet(TAG2,UINT32_MAX);
    tag_frame_t beacon=packet(BEACON,2);
    assert(uplink_frame_valid(&tag,sizeof(tag)));
    assert(uplink_frame_valid(&beacon,sizeof(frame_t)));
    assert(!uplink_frame_valid(&tag,sizeof(frame_t)));
    assert(!uplink_frame_valid(&beacon,sizeof(tag)));
    beacon.header.signature[1]='1';
    assert(!uplink_frame_valid(&beacon,sizeof(frame_t)));
    beacon.header.signature[1]='2';
    beacon.header.seq++;
    assert(!uplink_frame_valid(&beacon,sizeof(frame_t)));
    assert(uplink_blink(&u,3,&tag,start-500));
    uplink_mark(&u,UINT32_MAX,start);
    assert(!u.paired && !u.records[0].time.dt);
    assert(uplink_blink(&u,3,&other,(start+88*TICKS_MS)&MASK40));
    assert(uplink_blink(&u,3,&other,(start+89*TICKS_MS)&MASK40));
    assert(u.count==2);
    tag=packet(TAG1,0);
    assert(uplink_blink(&u,3,&tag,(start+span)&MASK40));
    uplink_mark(&u,0,(start+span)&MASK40);
    assert(u.paired && !(u.records[0].time.flags&SYNC_OK));
    const blink_t *b=&u.records[1];
    assert(b->time.flags==(RADIO_OK|HAS_T2|SYNC_OK|DT_HIGH));
    assert(b->time.sequence==UINT32_MAX && b->time.beacon==UINT32_MAX);
    assert(b->time.dt==(uint32_t)(88*TICKS_MS) && b->time.span==(uint32_t)span);
    assert(b->motion.tag[1].x==-3 && b->motion.tag[0].flags==0);
    assert(u.records[2].time.flags==(RADIO_OK|HAS_T1)); // dt == span
    assert(uplink_heartbeat(&u,3,true).beacon==UINT32_MAX);
    tag=packet(TAG1,1);
    assert(uplink_blink(&u,3,&tag,start+span+400));
    uplink_mark(&u,2,(start+2*span)&MASK40); // skipped counter, plausible duration
    assert(!u.paired && !(u.records[3].time.flags&SYNC_OK));
    uplink_mark(&u,3,(start+2*span+97*TICKS_MS)&MASK40);
    assert(!u.paired);
    uplink_lost(&u);
    assert(!u.have_mark && !uplink_heartbeat(&u,3,false).flags);
    for(unsigned i=u.count;i<BURST_CAPACITY;i++){
        tag=packet(TAG1,100+i);
        assert(uplink_blink(&u,3,&tag,500));
    }
    tag=packet(TAG2,33);
    assert(!uplink_blink(&u,3,&tag,600) && u.count==BURST_CAPACITY);
}

// Output real 20-byte firmware records for the Python receiver. The anchors
// wrap at different instants, have different oscillators, and see propagation
// delays from both A1 and the tags. Both tags deliberately use the same IDs
// for their packet counters. Neither sends in a legacy 20/50 ms slot.
static void emit_frames(void){
    const double xy[][2]={{0,0},{6,0},{0,6},{6,6}};
    const double tags[][2]={{2,3},{4,1}};
    const int ppm[]={0,105,-137,61};
    for(unsigned a=0;a<4;a++){
        uplink_t u={0};
        double scale=1+ppm[a]/1e6;
        uint64_t start=(MASK40-(7+20*a)*TICKS_MS);
        double reference=hypot(xy[a][0],xy[a][1]);
        for(unsigned n=0;n<10;n++){
            uint64_t stamp=start+llround((double)n*100*TICKS_MS*scale);
            uplink_mark(&u,100+n,stamp&MASK40);
            if(n!=1 && n!=6)continue;
            for(unsigned t=0;t<2;t++){
                double range=hypot(hypot(tags[t][0]-xy[a][0],tags[t][1]-xy[a][1]),0.6);
                double delay=(range-reference)*63897600000.0/299792458.0;
                double offset=(t==0 ? 82.25 : 14.37)+(n==1 ? 0 : 3.25);
                uint64_t ts=stamp+llround((offset*TICKS_MS+delay)*scale);
                tag_frame_t tag=packet(TAG1+t,n==1?UINT32_MAX:0);
                assert(uplink_blink(&u,a+1,&tag,ts&MASK40));
            }
        }
        assert(u.count==4 && u.paired);
        report_t beat=uplink_heartbeat(&u,a+1,true);
        assert(fwrite(&beat,sizeof(beat),1,stdout)==1);
        for(unsigned i=0;i<u.count;i++){
            assert(fwrite(&u.records[i].time,20,1,stdout)==1);
            assert(fwrite(&u.records[i].motion,20,1,stdout)==1);
        }
    }
}

int main(int argc,char **argv){
    check();
    if(argc==2 && !strcmp(argv[1],"--frames"))emit_frames();
    else puts("PASS: UWB signature, sequence and DW clock wrap, unsynced motion, gaps, overflow");
}
