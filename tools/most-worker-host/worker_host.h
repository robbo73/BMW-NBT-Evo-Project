/* Linux host fixture only; not a QNX worker or private DSI declaration. */
#ifndef NBT_WORKER_HOST_H
#define NBT_WORKER_HOST_H
#if defined(__QNX__) || defined(__QNXNTO__)
#error "Host-only queue/containment preparation: no native DSI adapter"
#endif
#include "rpm_policy.h"
#include <pthread.h>
#include <sys/types.h>
#include <time.h>

enum { MW_CAPACITY=8, MW_FULL=1, MW_CONTENDED=2, MW_BAD_EVENT=4, MW_MUTEX=8 };
struct mw_event {
    struct mr_profile profile;
    uint64_t receipt_ms;
    size_t length;
    unsigned char bytes[MR_MAX_REPLY];
};
struct mw_queue {
    pthread_mutex_t mutex;
    struct mw_event events[MW_CAPACITY];
    size_t first, count;
    unsigned fault, accepting;
    int initialized;
};
int mw_queue_init(struct mw_queue *q);
int mw_push(struct mw_queue *q, const struct mr_profile *profile,
            const void *bytes, size_t length, uint64_t receipt_ms);
int mw_take(struct mw_queue *q, struct mw_event *out);
unsigned mw_fault(struct mw_queue *q);
void mw_stop(struct mw_queue *q);
/* Owner must actually join every producer before passing joined=1. */
int mw_destroy(struct mw_queue *q, int joined);

struct mw_child { pid_t pid; int owned, collected, lost, status, wait_error; };
int mw_collect(struct mw_child *c, pid_t (*wait_fn)(pid_t,int *,int));
int mw_signal(struct mw_child *c, int sig, int (*kill_fn)(pid_t,int));
struct mw_clock { uint64_t last; int seen, failed; };
int mw_now(struct mw_clock *c, uint64_t *out,
           int (*read_fn)(clockid_t,struct timespec *));
#endif
