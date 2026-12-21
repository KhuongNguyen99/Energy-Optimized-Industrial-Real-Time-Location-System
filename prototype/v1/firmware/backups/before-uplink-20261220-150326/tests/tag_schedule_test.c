// Host-side tests of the same motion and TX state used by T1 and T2.
#include <assert.h>
#include <stdio.h>
#include "../tag_schedule.h"

static void check_stop(uint32_t last_motion, uint32_t first_slot, int lost_slot){
    tag_schedule_t tag={0};
    tag_motion(&tag,last_motion);
    unsigned successes=0;
    uint32_t now=last_motion+first_slot;
    for(int i=0; i<32; ++i,now+=TAG_RTC_HZ/2){
        if(!tag_fast(&tag,now,true))break;
        bool moving=tag_moving(&tag,now);
        assert(moving==(now-last_motion<5u*TAG_RTC_HZ));
        if(i==lost_slot)continue; // No TXFRS, no tag_tx_complete().
        if(!moving)successes++;
        tag_tx_complete(&tag);
    }
    assert(successes==10);
    assert(!tag_fast(&tag,now,true));
    // A normal once-a-minute report cannot arm another burst or underflow.
    now+=60u*TAG_RTC_HZ;
    tag_tx_complete(&tag);
    assert(!tag_fast(&tag,now,true));
}

int main(void){
    tag_schedule_t tag={0};
    assert(!tag_fast(&tag,0,true));
    // Both slot parities, also crossing a 32-bit RTC extension wrap.
    check_stop(0,0,-1);
    check_stop(0,TAG_RTC_HZ/2,-1);
    check_stop(UINT32_MAX-TAG_RTC_HZ,15,13);
    check_stop(100,0,19);

    tag_motion(&tag,0);
    tag_motion(&tag,4*TAG_RTC_HZ);
    assert(tag_moving(&tag,9*TAG_RTC_HZ-1));
    assert(!tag_moving(&tag,9*TAG_RTC_HZ));
    tag_tx_complete(&tag);
    assert(!tag_fast(&tag,10*TAG_RTC_HZ,false)); // No A1: slow search.
    assert(tag_fast(&tag,70*TAG_RTC_HZ,true));
    assert(tag.stationary_left==9);
    // A second movement cancels this count. The next stop gets all ten.
    tag_motion(&tag,71*TAG_RTC_HZ);
    assert(tag_moving(&tag,71*TAG_RTC_HZ));
    assert(tag.stationary_left==0);
    assert(!tag_moving(&tag,76*TAG_RTC_HZ));
    assert(tag.stationary_left==10);
    puts("PASS: boot, quiet threshold, both slots, wrap, failed TX, lost sync, restart, idle");
}
