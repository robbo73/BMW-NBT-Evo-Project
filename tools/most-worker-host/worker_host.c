#define _POSIX_C_SOURCE 200809L
#include "worker_host.h"
#include <errno.h>
#include <signal.h>
#include <string.h>
#include <sys/wait.h>

/* All accesses to these two shared words use atomic builtins. A volatile
 * flag would not be a cross-thread publication mechanism. Native lowering
 * is deliberately unreviewed and blocked by the host-only header. */
static unsigned load(unsigned *p) { return __atomic_load_n(p,__ATOMIC_SEQ_CST); }
static void latch(struct mw_queue *q,unsigned f)
{ (void)__atomic_fetch_or(&q->fault,f,__ATOMIC_SEQ_CST); }

int mw_queue_init(struct mw_queue *q)
{
    if (!q) return -1;
    memset(q,0,sizeof(*q));
    if (pthread_mutex_init(&q->mutex,0)) return -1;
    q->initialized=1;
    __atomic_store_n(&q->accepting,1,__ATOMIC_SEQ_CST);
    return 0;
}
unsigned mw_fault(struct mw_queue *q) { return q ? load(&q->fault) : MW_BAD_EVENT; }
void mw_stop(struct mw_queue *q)
{ if (q) __atomic_store_n(&q->accepting,0,__ATOMIC_SEQ_CST); }

int mw_push(struct mw_queue *q,const struct mr_profile *p,const void *bytes,
            size_t n,uint64_t stamp)
{
    int rc;
    struct mw_event *event;
    if (!q) return -1;
    if (!load(&q->accepting)) return 0;
    if (!p || !bytes || !n || n>MR_MAX_REPLY || !mr_profile_valid(p)) {
        latch(q,MW_BAD_EVENT); return -1;
    }
    rc=pthread_mutex_trylock(&q->mutex);
    if (rc) { latch(q,rc==EBUSY ? MW_CONTENDED : MW_MUTEX); return -1; }
    if (!load(&q->accepting)) rc=0;
    else if (load(&q->fault)) rc=-1;
    else if (q->count==MW_CAPACITY) { latch(q,MW_FULL); rc=-1; }
    else {
        event=&q->events[(q->first+q->count)%MW_CAPACITY];
        memset(event,0,sizeof(*event));
        event->profile=*p;
        event->receipt_ms=stamp;
        event->length=n;
        memcpy(event->bytes,bytes,n);
        q->count++;
        rc=1;
    }
    if (pthread_mutex_unlock(&q->mutex)) { latch(q,MW_MUTEX); return -1; }
    return rc;
}
int mw_take(struct mw_queue *q,struct mw_event *out)
{
    int rc;
    if (!q || !out || !q->initialized || mw_fault(q)) return -1;
    rc=pthread_mutex_trylock(&q->mutex);
    if (rc) { latch(q,rc==EBUSY ? MW_CONTENDED : MW_MUTEX); return -1; }
    if (load(&q->fault)) rc=-1;
    else if (!q->count) rc=0;
    else {
        *out=q->events[q->first];
        memset(&q->events[q->first],0,sizeof(q->events[q->first]));
        q->first=(q->first+1)%MW_CAPACITY; q->count--; rc=1;
    }
    if (pthread_mutex_unlock(&q->mutex)) { latch(q,MW_MUTEX); return -1; }
    return rc;
}
int mw_destroy(struct mw_queue *q,int joined)
{
    if (!q || !q->initialized || !joined || load(&q->accepting)) return -1;
    if (pthread_mutex_destroy(&q->mutex)) return -1;
    q->initialized=0;
    return 0;
}

int mw_collect(struct mw_child *c,pid_t (*wait_fn)(pid_t,int *,int))
{
    pid_t got;
    int status=0;
    if (!c || !wait_fn || !c->owned || c->pid<=0) return -1;
    got=wait_fn(c->pid,&status,WNOHANG);
    if (got==0) return 0;
    if (got==c->pid) {
        c->status=status; c->owned=0; c->collected=1; return 1;
    }
    if (got<0 && errno==EINTR) return 0;
    c->wait_error=1;
    if (got<0 && errno==ECHILD) { c->owned=0; c->lost=1; }
    return -1;
}
int mw_signal(struct mw_child *c,int sig,int (*kill_fn)(pid_t,int))
{
    if (!c || !kill_fn || !c->owned || c->pid<=0 || c->collected || c->lost) return -1;
    return kill_fn(c->pid,sig);
}
int mw_now(struct mw_clock *c,uint64_t *out,
           int (*read_fn)(clockid_t,struct timespec *))
{
    struct timespec t;
    uint64_t now;
    if (!c || !out || !read_fn || c->failed) return -1;
    if (read_fn(CLOCK_MONOTONIC,&t) || t.tv_sec<0 || t.tv_nsec<0 || t.tv_nsec>=1000000000L
            || (uint64_t)t.tv_sec>UINT64_MAX/1000-1) { c->failed=1; return -1; }
    now=(uint64_t)t.tv_sec*1000+(uint64_t)t.tv_nsec/1000000;
    if (c->seen && now<c->last) { c->failed=1; return -1; }
    c->seen=1; c->last=now; *out=now; return 0;
}
