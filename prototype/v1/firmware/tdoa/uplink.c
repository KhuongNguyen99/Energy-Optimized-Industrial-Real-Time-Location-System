#include "uplink.h"

bool uplink_frame_valid(const tag_frame_t *frame, unsigned size){
    const frame_t *f=&frame->header;
    if(f->marker!=0xc5 || f->net!=0xb7 || f->seq!=(uint8_t)f->epoch ||
       f->signature[0]!='U' || f->signature[1]!='2')return false;
    if(f->kind==BEACON)return size==sizeof(frame_t);
    return (f->kind==TAG1 || f->kind==TAG2) && size==sizeof(tag_frame_t);
}

bool uplink_blink(uplink_t *u, uint8_t anchor, const tag_frame_t *frame, uint64_t stamp){
    const frame_t *f=&frame->header;
    if(f->kind!=TAG1 && f->kind!=TAG2)return false;
    unsigned slot=f->kind-TAG1;
    uint8_t mask=1u<<slot;
    for(unsigned i=0;i<u->count;i++){
        const motion_report_t *prior=&u->records[i].motion;
        if(prior->present==mask && prior->epoch==f->epoch)return true;
    }
    if(u->count==BURST_CAPACITY)return false;
    blink_t *b=&u->records[u->count++];
    b->timestamp=stamp;
    b->time=(report_t){{'U','2'},anchor,RADIO_OK|(mask<<1),f->epoch,u->index,0,0};
    b->motion=(motion_report_t){.prefix={'M','2'},.id=anchor,.present=mask,.epoch=f->epoch};
    b->motion.tag[slot]=frame->sample;
    return true;
}

void uplink_mark(uplink_t *u, uint32_t index, uint64_t stamp){
    // Each interval uses a consecutive pair of actual DW timestamps. Fit
    // only within a bracket, never extrapolate through missed reference marks.
    uint64_t span=(stamp-u->start)&MASK40;
    u->paired=u->have_mark && index==u->index+1u &&
              span>99*TICKS_MS && span<101*TICKS_MS;
    u->span_low=u->paired ? (uint32_t)span : 0;
    if(u->paired){
        for(unsigned i=u->pending;i<u->count;i++){
            blink_t *b=&u->records[i];
            uint64_t dt=(b->timestamp-u->start)&MASK40;
            if(dt>=span)continue;
            b->time.flags|=SYNC_OK;
            if(dt>>32)b->time.flags|=DT_HIGH;
            b->time.dt=(uint32_t)dt;
            b->time.span=u->span_low;
        }
    }
    // Unmatched records keep motion but zero timing fields.
    u->pending=u->count;
    u->start=stamp;
    u->index=index;
    u->have_mark=true;
}

void uplink_lost(uplink_t *u){
    u->pending=u->count;
    u->have_mark=u->paired=false;
    u->span_low=0;
}

report_t uplink_heartbeat(const uplink_t *u, uint8_t anchor, bool radio_ok){
    uint8_t flags=radio_ok ? RADIO_OK : 0;
    if(u->paired && radio_ok)flags|=SYNC_OK;
    return (report_t){{'U','2'},anchor,flags,0,u->paired?u->index-1u:u->index,
                      (flags&SYNC_OK)?u->span_low:0,0};
}
