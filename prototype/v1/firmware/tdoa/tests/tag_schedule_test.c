#include <assert.h>
#include <stdio.h>
#include "../tag_schedule.h"

static int32_t delta(uint32_t a,uint32_t b){return (int32_t)(a-b);}
static void bounded(uint32_t target,uint32_t nominal){
    assert(delta(target,nominal)>=(int32_t)-TAG_JITTER_TICKS);
    assert(delta(target,nominal)<=(int32_t)TAG_JITTER_TICKS);
}

static void boot_and_idle(void){
    tag_schedule_t s;
    uint32_t boot=UINT32_MAX-1000u;
    tag_init(&s,boot,1234u);
    assert(delta(tag_target(&s),boot)>0);
    assert(delta(tag_target(&s),boot)<=(int32_t)(2u*TAG_JITTER_TICKS));
    uint32_t first=tag_target(&s);
    tag_attempt(&s,first,true,true,false);
    assert(!tag_fast(&s,first));
    assert(s.nominal==boot+TAG_IDLE_TICKS);
    bounded(tag_target(&s),s.nominal);
    tag_attempt(&s,tag_target(&s),true,true,false);
    assert(s.nominal==boot+2u*TAG_IDLE_TICKS);
    bounded(tag_target(&s),s.nominal);

    // Failed idle TX retries after two seconds; no tight retry loop.
    uint32_t before=s.nominal;
    tag_attempt(&s,tag_target(&s),false,true,false);
    assert(s.nominal==before+TAG_RETRY_TICKS);
    bounded(tag_target(&s),s.nominal);
    tag_attempt(&s,tag_target(&s),true,true,false);
    assert(s.nominal==before+TAG_RETRY_TICKS+TAG_IDLE_TICKS);
}

static void motion_and_stop(uint32_t start){
    tag_schedule_t s;
    tag_init(&s,start,0x12345678u);
    tag_attempt(&s,tag_target(&s),true,true,false); // boot report
    uint32_t motion=start+TAG_RTC_HZ;
    tag_motion(&s,motion);
    assert(s.moving && s.stationary_left==0);
    assert(delta(tag_target(&s),motion)>0);
    assert(delta(tag_target(&s),motion)<=(int32_t)((20u*TAG_RTC_HZ)/1000u));

    uint32_t expected=s.nominal;
    for(unsigned i=0;i<8;i++){
        uint32_t target=tag_target(&s);
        tag_attempt(&s,target,i!=2u,false,false); // one moving TX failure
        expected+=TAG_FAST_TICKS;
        assert(s.nominal==expected);
        assert(tag_fast(&s,target));
        bounded(tag_target(&s),s.nominal);
    }
    // A fresh event postpones the five-second quiet threshold, without
    // forcing an extra TX before the next half-second slot.
    uint32_t repeated=motion+4u*TAG_RTC_HZ;
    uint32_t next=tag_target(&s);
    tag_motion(&s,repeated);
    assert(tag_target(&s)==next);
    assert(tag_moving(&s,repeated+TAG_QUIET_TICKS-1u));
    while(delta(tag_target(&s),repeated+TAG_QUIET_TICKS)<0){
        tag_attempt(&s,tag_target(&s),true,false,false);
    }
    assert(!tag_moving(&s,repeated+TAG_QUIET_TICKS));
    assert(s.stationary_left==10);

    // Ten successful 2 Hz stationary TXs, despite two failed attempts.
    for(unsigned i=0;i<12;i++){
        uint32_t target=tag_target(&s);
        bool success=i!=2u && i!=7u;
        tag_attempt(&s,target,success,true,false);
        assert(s.stationary_left==10u-(i+1u-(i>=2u)-(i>=7u)));
        if(i<11){
            assert(tag_fast(&s,target));
            bounded(tag_target(&s),s.nominal);
        }
    }
    assert(s.stationary_left==0);
    assert(!tag_fast(&s,tag_target(&s)));
    uint32_t last_nominal=s.nominal;
    assert(delta(tag_target(&s),last_nominal)<=(int32_t)TAG_JITTER_TICKS);
    // A new motion episode cancels the minute timer immediately.
    uint32_t wake=last_nominal+TAG_RTC_HZ;
    tag_motion(&s,wake);
    assert(delta(tag_target(&s),wake)>0);
    assert(s.stationary_left==0);
    assert(s.moving);
}

static void deterministic_phase(void){
    tag_schedule_t a,b;
    tag_init(&a,1000u,5u);
    tag_init(&b,1000u,5u);
    assert(tag_target(&a)==tag_target(&b));
    tag_motion(&a,2000u);tag_motion(&b,2000u);
    for(unsigned i=0;i<1000;i++){
        assert(tag_target(&a)==tag_target(&b));
        uint32_t nominal=a.nominal;
        bool stationary=!tag_moving(&a,tag_target(&a));
        tag_attempt(&a,tag_target(&a),true,stationary,false);
        tag_attempt(&b,tag_target(&b),true,stationary,false);
        assert(a.nominal==nominal+TAG_FAST_TICKS ||
               a.nominal==nominal+TAG_IDLE_TICKS);
        bounded(tag_target(&a),a.nominal);
    }
    tag_schedule_t c;
    tag_init(&c,1000u,6u);
    assert(c.random!=a.random);
}

static void late_and_sensor_fallback(void){
    tag_schedule_t s;
    tag_init(&s,1000u,90u);
    uint32_t delayed=tag_target(&s)+2u*TAG_RTC_HZ;
    tag_attempt(&s,delayed,false,true,false);
    assert(delta(tag_target(&s),delayed)>(int32_t)(TAG_RETRY_TICKS-TAG_JITTER_TICKS-1u));

    tag_motion(&s,delayed);
    uint32_t threshold=delayed+TAG_QUIET_TICKS;
    // The packet was encoded moving. Crossing the quiet threshold while
    // the radio wakes and transmits must not consume stationary report 1.
    tag_attempt(&s,threshold+1u,true,false,false);
    assert(s.stationary_left==10);
    assert(delta(tag_target(&s),threshold)>(int32_t)(TAG_FAST_TICKS-TAG_JITTER_TICKS));
    tag_attempt(&s,tag_target(&s),true,true,false);
    assert(s.stationary_left==9);

    // When sensing fails, the caller sends an invalid zero-flag record and
    // keeps real UWB position updates at 2 Hz. It cannot spend the burst.
    uint32_t previous=s.nominal;
    tag_attempt(&s,tag_target(&s),true,false,true);
    assert(s.stationary_left==9);
    assert(s.nominal==previous+TAG_FAST_TICKS);
    bounded(tag_target(&s),s.nominal);
}

int main(void){
    boot_and_idle();
    motion_and_stop(1000u);
    motion_and_stop(UINT32_MAX-3u*TAG_RTC_HZ);
    deterministic_phase();
    late_and_sensor_fallback();
    puts("PASS: boot, minute timing, motion wake, quiet threshold, ten successes, failures, jitter, wrap");
}
