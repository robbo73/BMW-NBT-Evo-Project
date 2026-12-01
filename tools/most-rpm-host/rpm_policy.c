/* Fixed-frame implementation informed by the MIT upstream MOST field order.
 * No upstream runtime/DSI/worker code is linked. See PROVENANCE.json. */
#include "rpm_policy.h"
#include <string.h>

int mr_profile_valid(const struct mr_profile *p)
{
    return p && p->session && p->key==0x06f0 && p->function==0x0050 &&
           p->operation<=15 && p->source!=p->destination && !p->reserved;
}
int mr_build_request(unsigned char *out, size_t capacity, size_t *length)
{
    static const unsigned char request[MR_REQUEST_BYTES] =
        {0x63,0xf0,0x31,0x01,0x0f,0x0b,0x12,0x00,0x02,0x01,0x0c};
    if (!out || !length || capacity<sizeof(request)) return 0;
    memcpy(out,request,sizeof(request)); *length=sizeof(request);
    return 1;
}
int mr_classify(const struct mr_profile *e, const struct mr_profile *o,
                const unsigned char *p, size_t n, struct mr_value *out)
{
    size_t inner;
    struct mr_value value;
    if (!mr_profile_valid(e) || !o || !out) return MR_MALFORMED;
    if (o->session!=e->session || o->key!=e->key || o->function!=e->function ||
        o->device!=e->device ||
        o->operation!=e->operation || o->source!=e->source ||
        o->destination!=e->destination || o->reserved) return MR_IGNORE;
    if (!p || n<5 || n>MR_MAX_REPLY) return MR_MALFORMED;
    if (p[0]!=e->source || p[1]!=e->destination) return MR_IGNORE;
    memset(&value,0,sizeof(value));
    if (p[2]==0x7f) {
        if (n!=5 || p[3]!=0x31 || !p[4]) return MR_MALFORMED;
        value.nrc=p[4]; *out=value;
        return p[4]==0x78 ? MR_PENDING : MR_ROUTE_REFUSED;
    }
    if (n<9 || p[2]!=0x71 || p[3]!=0x01 || p[4]!=0x0f ||
        p[5]!=0x0b || p[6]!=0x12) return MR_MALFORMED;
    inner=((size_t)p[7]<<8)|p[8];
    if (inner!=n-9) return MR_MALFORMED;
    if (inner==3 && p[9]==0x7f && p[10]==0x01 && p[11]) {
        value.nrc=p[11]; *out=value;
        return p[11]==0x78 ? MR_PENDING : MR_ECU_REFUSED;
    }
    if (inner!=4 || p[9]!=0x41 || p[10]!=0x0c) return MR_MALFORMED;
    value.rpm_quarters=(uint16_t)(((unsigned)p[11]<<8)|p[12]);
    /* Preserve the current 0..9000 RPM application policy, not the full
     * OBD wire range. Zero is valid; an invalid frame is never zero RPM. */
    if (value.rpm_quarters>36000) return MR_MALFORMED;
    *out=value; return MR_VALUE;
}
static unsigned abandon(struct mr_trial *t, int reason)
{
    t->phase=MR_ABANDONED; t->reason=reason; t->candidate=0;
    return MR_CONTAIN_PROCESS;
}
static unsigned stopping(struct mr_trial *t, uint64_t now, int reason)
{
    t->phase=MR_STOPPING; t->phase_started=now; t->reason=reason;
    if (reason!=MR_SUCCESS) t->candidate=0;
    return MR_STOP_DSI;
}
unsigned mr_start(struct mr_trial *t, const struct mr_profile *p,
                  uint64_t now, int clock_ok)
{
    if (!t) return MR_NONE;
    memset(t,0,sizeof(*t));
    if (!mr_profile_valid(p)) { t->reason=MR_BAD_PROFILE; return MR_NONE; }
    if (!clock_ok) { t->reason=MR_BAD_CLOCK; return MR_NONE; }
    t->profile=*p; t->started=t->last=t->phase_started=now;
    t->phase=MR_WAIT_SERVER; return MR_START_DSI;
}
unsigned mr_step(struct mr_trial *t, uint64_t now, int clock_ok, int event,
                 const struct mr_profile *observed,
                 const unsigned char *packet, size_t length)
{
    struct mr_value value;
    int result;
    if (!t || t->phase==MR_CLOSED || t->phase==MR_ABANDONED) return MR_NONE;
    if (!clock_ok || now<t->last) return abandon(t,MR_BAD_CLOCK);
    t->last=now;
    if (now-t->started>=MR_TOTAL_MS) return abandon(t,MR_TOTAL_TIMEOUT);
    if (t->phase==MR_STOPPING) {
        if (now-t->phase_started>=MR_PHASE_MS) return abandon(t,MR_STOP_ERROR);
        if (event==MR_STOP_OK) {
            t->stop_done=1; t->phase=MR_CLEANING; t->phase_started=now;
            return MR_LOCAL_CLEANUP;
        }
        if (event==MR_STOP_FAILED) return abandon(t,MR_STOP_ERROR);
        if (event==MR_TICK || event==MR_PACKET || event==MR_DISCONNECT) return MR_NONE;
        return abandon(t,MR_ORDER_ERROR);
    }
    if (t->phase==MR_CLEANING) {
        if (now-t->phase_started>=MR_CLEANUP_MS) return abandon(t,MR_CLEANUP_ERROR);
        if (event==MR_CLEANUP_OK) {
            t->cleanup_done=1; t->phase=MR_CLOSED; return MR_NONE;
        }
        if (event==MR_CLEANUP_FAILED) {
            t->phase=MR_CLOSED; t->reason=MR_CLEANUP_ERROR; t->candidate=0;
            return MR_NONE;
        }
        if (event==MR_TICK || event==MR_PACKET || event==MR_DISCONNECT) return MR_NONE;
        return abandon(t,MR_ORDER_ERROR);
    }
    if (t->phase==MR_WAIT_REPLY) {
        if (now-t->sent>=MR_REQUEST_HARD_MS || now-t->quiet_since>=MR_PHASE_MS)
            return stopping(t,now,MR_REPLY_TIMEOUT);
    } else if (now-t->phase_started>=MR_PHASE_MS) {
        return stopping(t,now,MR_PHASE_TIMEOUT);
    }
    if (event==MR_CANCEL) return stopping(t,now,MR_CANCELLED);
    if (event==MR_DISCONNECT) return stopping(t,now,MR_DISCONNECTED);
    if (event==MR_TICK) return MR_NONE;
    if (event==MR_PACKET) {
        /* A future adapter must queue/copy callbacks while a send call is
         * in progress, then feed them after SEND_OK. No threading is modeled. */
        if (t->phase!=MR_WAIT_REPLY) return MR_NONE;
        result=mr_classify(&t->profile,observed,packet,length,&value);
        if (result==MR_IGNORE) return MR_NONE;
        if (result==MR_PENDING) { t->quiet_since=now; return MR_NONE; }
        if (result==MR_VALUE) {
            t->candidate=1; t->rpm_quarters=value.rpm_quarters;
            return stopping(t,now,MR_SUCCESS);
        }
        return stopping(t,now,result==MR_ROUTE_REFUSED ? MR_ROUTE_ERROR :
            result==MR_ECU_REFUSED ? MR_ECU_ERROR : MR_PROTOCOL_ERROR);
    }
    if (event==MR_SEND_FAILED && t->phase==MR_WAIT_SEND)
        return stopping(t,now,MR_SEND_ERROR);
    if (event==MR_SERVER_UP && t->phase==MR_WAIT_SERVER) {
        t->phase=MR_WAIT_CLIENT; t->phase_started=now; return MR_REQUEST_CLIENT;
    }
    if (event==MR_CLIENT_UP && t->phase==MR_WAIT_CLIENT) {
        t->phase=MR_WAIT_TARGET; t->phase_started=now; return MR_REGISTER_TARGET;
    }
    if (event==MR_TARGET_UP && t->phase==MR_WAIT_TARGET) {
        t->phase=MR_WAIT_SEND; t->phase_started=now; return MR_SEND_RPM;
    }
    if (event==MR_SEND_OK && t->phase==MR_WAIT_SEND && !t->sends) {
        t->sends=1; t->phase=MR_WAIT_REPLY; t->phase_started=t->sent=t->quiet_since=now;
        return MR_NONE;
    }
    return stopping(t,now,MR_ORDER_ERROR);
}
int mr_model_complete(const struct mr_trial *t)
{
    return t && t->phase==MR_CLOSED && t->reason==MR_SUCCESS && t->sends==1 &&
           t->candidate==1 && t->stop_done==1 && t->cleanup_done==1;
}
