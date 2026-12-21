#pragma once
#include <stdbool.h>
#include <stdint.h>

#define TAG_RTC_HZ 32768u
#define TAG_QUIET_TICKS (5u * TAG_RTC_HZ)
#define TAG_FAST_TICKS (TAG_RTC_HZ / 2u)
#define TAG_IDLE_TICKS (60u * TAG_RTC_HZ)
#define TAG_RETRY_TICKS (2u * TAG_RTC_HZ)
#define TAG_JITTER_TICKS ((45u * TAG_RTC_HZ) / 1000u)
#define TAG_STOP_REPORTS 10u

typedef struct {
    uint32_t quiet_at;
    uint32_t nominal;
    uint32_t target;
    uint32_t random;
    bool moving;
    uint8_t stationary_left;
} tag_schedule_t;

static inline uint32_t tag_random(tag_schedule_t *s){
    uint32_t x=s->random;
    x^=x<<13; x^=x>>17; x^=x<<5;
    return s->random=x;
}

static inline void tag_init(tag_schedule_t *s,uint32_t now,uint32_t seed){
    *s=(tag_schedule_t){0};
    s->random=seed ? seed : 0x6d2b79f5u;
    s->nominal=now;
    // Randomize boot phase, including when the sensor is already still.
    s->target=now+1u+tag_random(s)%(2u*TAG_JITTER_TICKS);
}

static inline void tag_motion(tag_schedule_t *s,uint32_t now){
    if(!s->moving){
        // A new motion episode interrupts the minute timer immediately.
        s->nominal=now;
        s->target=now+1u+tag_random(s)%((20u*TAG_RTC_HZ)/1000u);
    }
    s->quiet_at=now+TAG_QUIET_TICKS;
    s->moving=true;
    s->stationary_left=0;
}

static inline bool tag_moving(tag_schedule_t *s,uint32_t now){
    if(s->moving && (int32_t)(now-s->quiet_at)>=0){
        s->moving=false;
        s->stationary_left=TAG_STOP_REPORTS;
    }
    return s->moving;
}

static inline bool tag_fast(tag_schedule_t *s,uint32_t now){
    return tag_moving(s,now) || s->stationary_left!=0;
}

static inline uint32_t tag_target(const tag_schedule_t *s){return s->target;}

// Call once per attempt, including radio startup and TX failures. Count
// only completed frames whose motion bit was clear when they were encoded.
static inline void tag_attempt(tag_schedule_t *s,uint32_t now,bool success,
                               bool stationary_frame,bool force_fast){
    tag_moving(s,now);
    if(success && stationary_frame && s->stationary_left)s->stationary_left--;
    uint32_t interval=(force_fast || tag_fast(s,now)) ? TAG_FAST_TICKS :
                      (success ? TAG_IDLE_TICKS : TAG_RETRY_TICKS);
    s->nominal+=interval;
    if((int32_t)(s->nominal-now)<=(int32_t)(TAG_JITTER_TICKS+TAG_RTC_HZ/100u))
        s->nominal=now+interval;
    // Jitter is relative to the unjittered phase, never added to the last
    // jittered target. This avoids a fixed collision and cumulative drift.
    int32_t jitter=(int32_t)(tag_random(s)%(2u*TAG_JITTER_TICKS+1u))-
                   (int32_t)TAG_JITTER_TICKS;
    s->target=s->nominal+jitter;
}
