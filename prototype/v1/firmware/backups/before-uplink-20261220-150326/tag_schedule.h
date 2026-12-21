#pragma once
#include <stdbool.h>
#include <stdint.h>

#define TAG_RTC_HZ 32768u
#define TAG_QUIET_TICKS (5u * TAG_RTC_HZ)
#define TAG_STOP_REPORTS 10u

// Zero initialization means a tag that boots at rest sends a single report.
typedef struct {
    uint32_t quiet_at;
    bool moving;
    uint8_t stationary_left;
} tag_schedule_t;

static inline void tag_motion(tag_schedule_t *s, uint32_t now){
    s->quiet_at=now+TAG_QUIET_TICKS;
    s->moving=true;
    s->stationary_left=0;
}

static inline bool tag_moving(tag_schedule_t *s, uint32_t now){
    if(s->moving && (int32_t)(s->quiet_at-now)<=0){
        s->moving=false;
        s->stationary_left=TAG_STOP_REPORTS;
    }
    return s->moving;
}

// A lost reference suspends the burst. Keep the existing low-power search
// interval until A1 returns, then finish the outstanding stationary reports.
static inline bool tag_fast(tag_schedule_t *s, uint32_t now, bool synced){
    return tag_moving(s,now) || (synced && s->stationary_left!=0);
}

static inline void tag_tx_complete(tag_schedule_t *s){
    if(s->stationary_left)s->stationary_left--;
}
