/* Real Linux threads/processes, synthetic packets only. No DSI/network code. */
#define _POSIX_C_SOURCE 200809L
#include "worker_host.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

enum { CHILD_MS=400, OUTPUT_MS=800, HARD_MS=1200, CHILD_SELF_MS=900 };
static volatile sig_atomic_t cancelled;
static const char *scenario;
static unsigned reads_of_clock;
/* Optional test observation pipe. Parent closes its copy; child keeps its
 * copy until _exit, so tests can observe death without /proc or signalling
 * an unowned PID. No descriptor is opened from a user-supplied path. */
static int observe_fd=-1;
static const char positive[]="MWF1 2672\n";
static const struct mr_profile profile={7,0x06f0,0x0050,0x1234,12,0xf0,0x63,0};
static const unsigned char frame[]={0xf0,0x63,0x71,1,0x0f,0x0b,0x12,0,4,0x41,0x0c,0x0a,0x70};
static void interrupt_only(int sig) { (void)sig; }
static void cancel(int sig) { cancelled=sig; }
static void nap(void) { struct timespec t={0,5000000}; (void)nanosleep(&t,0); }
static int parent_clock(clockid_t id,struct timespec *t)
{
    int rc=clock_gettime(id,t);
    reads_of_clock++;
    if (!strcmp(scenario,"clock-start") || (!strcmp(scenario,"clock-mid") && reads_of_clock>=3)) {
        errno=EIO; return -1;
    }
    if (!strcmp(scenario,"clock-back") && reads_of_clock>=3) t->tv_sec=0;
    if (!strcmp(scenario,"frozen-output")) { t->tv_sec=1; t->tv_nsec=0; }
    return rc;
}
static int make_timer(timer_t *timer,int signal_number,long first_ms,long repeat_ms)
{
    struct sigevent event;
    struct itimerspec timing;
    memset(&event,0,sizeof(event)); memset(&timing,0,sizeof(timing));
    event.sigev_notify=SIGEV_SIGNAL; event.sigev_signo=signal_number;
    timing.it_value.tv_sec=first_ms/1000;
    timing.it_value.tv_nsec=(first_ms%1000)*1000000L;
    timing.it_interval.tv_sec=repeat_ms/1000;
    timing.it_interval.tv_nsec=(repeat_ms%1000)*1000000L;
    if (timer_create(CLOCK_MONOTONIC,&event,timer)) return -1;
    if (timer_settime(*timer,0,&timing,0)) { timer_delete(*timer); return -1; }
    return 0;
}
static int action(int sig,void (*fn)(int))
{
    struct sigaction a;
    memset(&a,0,sizeof(a)); sigemptyset(&a.sa_mask); a.sa_handler=fn;
    return sigaction(sig,&a,0);
}

struct producer { struct mw_queue *queue; unsigned id; int result; };
static void *produce(void *ptr)
{
    struct producer *p=ptr;
    unsigned char stack_frame[sizeof(frame)];
    struct mr_profile stack_profile=profile;
    memcpy(stack_frame,frame,sizeof(frame));
    stack_profile.session+=p->id;
    p->result=mw_push(p->queue,&stack_profile,stack_frame,sizeof(stack_frame),600+p->id);
    /* Invalidating both inputs after return tests a true bounded copy. */
    memset(stack_frame,0xee,sizeof(stack_frame)); memset(&stack_profile,0xee,sizeof(stack_profile));
    return 0;
}
static int model_child(const char *name)
{
    struct mw_queue queue;
    struct producer producer;
    struct mw_event event;
    struct mr_trial trial;
    pthread_t thread;
    size_t n=0;
    unsigned char request[MR_REQUEST_BYTES];
    int joined=0,ok=0,j;
    if (mw_queue_init(&queue)) return 1;
    if (!strcmp(name,"queue-full")) {
        for (j=0;j<=MW_CAPACITY;j++) (void)mw_push(&queue,&profile,frame,sizeof(frame),600);
    }
    if (!strcmp(name,"late-callback")) mw_stop(&queue);
    if (!strcmp(name,"queue-contention") && pthread_mutex_lock(&queue.mutex)) return 1;
    producer.queue=&queue; producer.id=0; producer.result=-2;
    if (pthread_create(&thread,0,produce,&producer)) return 1;
    if (pthread_join(thread,0)) return 1; /* Process containment covers a stuck real join. */
    joined=1;
    if (!strcmp(name,"queue-contention") && pthread_mutex_unlock(&queue.mutex)) return 1;
    if (mr_build_request(request,sizeof(request),&n)!=1 || n!=MR_REQUEST_BYTES) goto done;
    (void)mr_start(&trial,&profile,100,1);
    (void)mr_step(&trial,200,1,MR_SERVER_UP,0,0,0);
    (void)mr_step(&trial,300,1,MR_CLIENT_UP,0,0,0);
    (void)mr_step(&trial,400,1,MR_TARGET_UP,0,0,0);
    (void)mr_step(&trial,500,1,MR_SEND_OK,0,0,0);
    if (producer.result!=1 || mw_fault(&queue) || mw_take(&queue,&event)!=1) goto done;
    (void)mr_step(&trial,event.receipt_ms,1,MR_PACKET,&event.profile,event.bytes,event.length);
    mw_stop(&queue);
    /* The fixture's producer has actually joined before model STOP_OK/free. */
    if (mw_fault(&queue) || mw_destroy(&queue,joined)) return 1;
    (void)mr_step(&trial,700,1,MR_STOP_OK,0,0,0);
    (void)mr_step(&trial,800,1,MR_CLEANUP_OK,0,0,0);
    ok=mr_model_complete(&trial) && trial.rpm_quarters==2672;
    return ok ? 0 : 1;
done:
    mw_stop(&queue); (void)mw_destroy(&queue,joined); return 1;
}
static void child_body(int fd)
{
    timer_t hard;
    const char *bytes=positive;
    size_t length=sizeof(positive)-1;
    int result;
    /* Children do not inherit POSIX timers. Arm an independent self-stop. */
    (void)action(SIGTERM,SIG_DFL); (void)action(SIGHUP,SIG_DFL); (void)action(SIGINT,SIG_DFL);
    if (make_timer(&hard,SIGKILL,CHILD_SELF_MS,0)) _exit(2);
    if (observe_fd>=0) {
        pid_t pid=getpid();
        if (write(observe_fd,&pid,sizeof(pid))!=(ssize_t)sizeof(pid)) _exit(2);
    }
    if (!strcmp(scenario,"stuck") || !strcmp(scenario,"clock-mid") || !strcmp(scenario,"clock-back")) {
        (void)action(SIGTERM,SIG_IGN);
        for (;;) pause();
    }
    if (!strcmp(scenario,"no-record")) _exit(0);
    if (!strcmp(scenario,"child-signal")) { (void)kill(getpid(),SIGKILL); _exit(2); }
    result=model_child(scenario);
    if (result) _exit(1);
    if (!strcmp(scenario,"short")) length=4;
    if (!strcmp(scenario,"extra")) { bytes="MWF1 2672\nX"; length=strlen(bytes); }
    if (!strcmp(scenario,"nul")) { bytes="MWF1\0 2672\n"; length=11; }
    if (!strcmp(scenario,"flood")) {
        char flood[4096]; memset(flood,'X',sizeof(flood));
        for (;;) if (write(fd,flood,sizeof(flood))<=0) _exit(1);
    }
    if (write(fd,bytes,length)!=(ssize_t)length) _exit(1);
    (void)close(fd);
    _exit(!strcmp(scenario,"child-error") ? 13 : 0);
}

static int parent_run(void)
{
    struct mw_clock clock_state={0,0,0};
    struct mw_child child={0,0,0,0,0,0};
    timer_t guard,interrupt;
    uint64_t start=0,now=0;
    int fds[2],flags,failed=0,eof=0,killed=0,j,result=1,overflow=0;
    unsigned char capture[64]; size_t used=0;
    char line[512]; int line_length;
    if (action(SIGCHLD,SIG_DFL) || action(SIGPIPE,SIG_IGN) || action(SIGALRM,interrupt_only)
            || action(SIGTERM,cancel) || action(SIGINT,cancel) || action(SIGHUP,cancel)
            || mw_now(&clock_state,&start,parent_clock)) return 2;
    if (make_timer(&guard,SIGKILL,HARD_MS,0)) return 2;
    if (make_timer(&interrupt,SIGALRM,20,20)) { timer_delete(guard); return 2; }
    if (pipe(fds)) { timer_delete(interrupt); timer_delete(guard); return 2; }
    flags=fcntl(fds[0],F_GETFL);
    if (flags<0 || fcntl(fds[0],F_SETFL,flags|O_NONBLOCK)) {
        close(fds[0]); close(fds[1]); timer_delete(interrupt); timer_delete(guard); return 2;
    }
    child.pid=fork();
    if (child.pid<0) { close(fds[0]); close(fds[1]); timer_delete(interrupt); timer_delete(guard); return 2; }
    if (!child.pid) { close(fds[0]); child_body(fds[1]); _exit(2); }
    child.owned=1; close(fds[1]);
    if (observe_fd>=0) { close(observe_fd); observe_fd=-1; }
    for (;;) {
        unsigned char buffer[64];
        ssize_t got=read(fds[0],buffer,sizeof(buffer));
        if (got>0) {
            if ((size_t)got>sizeof(capture)-used) { failed=1; overflow=1; break; }
            memcpy(capture+used,buffer,(size_t)got); used+=(size_t)got;
        } else if (!got) eof=1;
        else if (errno!=EAGAIN && errno!=EWOULDBLOCK && errno!=EINTR) { failed=1; break; }
        if (child.owned && mw_collect(&child,waitpid)<0) { failed=1; break; }
        if (cancelled || mw_now(&clock_state,&now,parent_clock) || now-start>=CHILD_MS) {
            failed=1; break;
        }
        if (!child.owned && eof) break;
        { struct pollfd pfd={fds[0],POLLIN,0};
          int rc=poll(&pfd,1,5);
          if (rc<0 && errno!=EINTR) { failed=1; break; }
          if (rc>0 && (pfd.revents&(POLLERR|POLLNVAL))) { failed=1; break; }
        }
    }
    if (child.owned && !child.lost) {
        if (mw_signal(&child,SIGKILL,kill)) failed=1;
        else killed=1;
        /* Bounded cleanup even when the clock is permanently broken. */
        for (j=0;j<40 && child.owned;j++) { (void)mw_collect(&child,waitpid); if (child.owned) nap(); }
    }
    close(fds[0]);
    if (failed || killed || child.owned || child.lost || child.wait_error || !child.collected
            || !WIFEXITED(child.status) || WEXITSTATUS(child.status)!=0 || !eof
            || used!=sizeof(positive)-1 || memcmp(capture,positive,sizeof(positive)-1)) result=1;
    else result=0;
    if (cancelled || mw_now(&clock_state,&now,parent_clock) || now-start>=OUTPUT_MS) result=3;
    line_length=snprintf(line,sizeof(line),
        "{\"kind\":\"host_worker_fixture\",\"scenario\":\"%s\",\"fixture_complete\":%s,"
        "\"rpm\":%s,\"child_collected\":%s,\"owned_child_kill\":%s,\"overflow\":%s,"
        "\"synthetic_packet\":true,\"native_execution\":false,\"live_RPM_verified\":false}\n",
        scenario,result==0?"true":"false",result==0?"668.0":"null",
        child.collected?"true":"false",killed?"true":"false",overflow?"true":"false");
    if (line_length<0 || (size_t)line_length>=sizeof(line)) result=3;
    else {
        size_t offset=0,total=(size_t)line_length;
        int big=!strcmp(scenario,"blocked-output") || !strcmp(scenario,"frozen-output");
        if (big) total=4*1024*1024; /* Explicit blocked-output fixture, never a normal log. */
        while (offset<total) {
            ssize_t wrote;
            size_t count=big ? (size_t)line_length : total-offset;
            if (mw_now(&clock_state,&now,parent_clock) || now-start>=OUTPUT_MS) { result=3; break; }
            wrote=write(STDOUT_FILENO,line+(big?0:offset),count);
            /* Re-check after a late/partial write too; successful bytes aren't timely success. */
            if (mw_now(&clock_state,&now,parent_clock) || now-start>=OUTPUT_MS) { result=3; break; }
            if (wrote<0) { if (errno==EINTR) continue; result=3; break; }
            if (!wrote) { result=3; break; }
            offset+=(size_t)wrote;
        }
        if (big) result=3; /* This test mode can never be accepted, even with an unlimited reader. */
    }
    if (cancelled || mw_now(&clock_state,&now,parent_clock) || now-start>=OUTPUT_MS) result=3;
    /* Guard remains armed through all capture/output and child cleanup. */
    timer_delete(interrupt); timer_delete(guard);
    return result;
}

/* Namespace-free unit fixtures for queue, ownership and clock failure. */
static int fake_error,kill_calls; static pid_t fake_result;
static pid_t fake_wait(pid_t pid,int *status,int flags)
{ (void)pid; (void)flags; *status=0; errno=fake_error; return fake_result; }
static int fake_kill(pid_t pid,int sig)
{ if (pid!=123 || sig!=SIGKILL) return -1; kill_calls++; return 0; }
static int fake_clock(clockid_t id,struct timespec *t)
{ (void)id; t->tv_sec=2; t->tv_nsec=0; return fake_error ? -1 : 0; }
#define REQUIRE(test) do { if (!(test)) return 1; } while (0)
static int unit(const char *name)
{
    struct mw_queue q; struct mw_event event,before;
    struct mr_profile p=profile; unsigned char bytes[sizeof(frame)];
    struct producer producers[8]; pthread_t threads[8]; int j;
    if (!strcmp(name,"ownership")) {
        struct mw_child c={123,1,0,0,0,0};
        fake_result=-1; fake_error=EINTR; REQUIRE(mw_collect(&c,fake_wait)==0 && c.owned);
        fake_error=EIO; REQUIRE(mw_collect(&c,fake_wait)==-1 && c.owned && c.wait_error);
        REQUIRE(mw_signal(&c,SIGKILL,fake_kill)==0 && kill_calls==1);
        fake_result=123; REQUIRE(mw_collect(&c,fake_wait)==1 && !c.owned);
        REQUIRE(mw_signal(&c,SIGKILL,fake_kill)==-1 && kill_calls==1);
        c=(struct mw_child){123,1,0,0,0,0}; fake_result=-1; fake_error=ECHILD;
        REQUIRE(mw_collect(&c,fake_wait)==-1 && c.lost && !c.owned);
        REQUIRE(mw_signal(&c,SIGKILL,fake_kill)==-1 && kill_calls==1);
        return 0;
    }
    if (!strcmp(name,"clock")) {
        struct mw_clock c={0,0,0}; uint64_t ms=999;
        REQUIRE(mw_now(&c,&ms,fake_clock)==0 && ms==2000);
        c.last=2001; REQUIRE(mw_now(&c,&ms,fake_clock)==-1 && c.failed && ms==2000);
        c=(struct mw_clock){0,0,0}; fake_error=1;
        REQUIRE(mw_now(&c,&ms,fake_clock)==-1 && c.failed);
        fake_error=0; REQUIRE(mw_now(&c,&ms,fake_clock)==-1 && ms==2000);
        return 0;
    }
    REQUIRE(mw_queue_init(&q)==0); memset(&event,0xa5,sizeof(event)); before=event;
    if (!strcmp(name,"copy")) {
        memcpy(bytes,frame,sizeof(bytes));
        REQUIRE(mw_push(&q,&p,bytes,sizeof(bytes),600)==1);
        memset(bytes,0xee,sizeof(bytes)); memset(&p,0xee,sizeof(p));
        REQUIRE(mw_take(&q,&event)==1 && event.length==sizeof(frame)
                && !memcmp(event.bytes,frame,sizeof(frame)) && event.profile.session==7 && event.receipt_ms==600);
    } else if (!strcmp(name,"fifo")) {
        for (j=0;j<MW_CAPACITY;j++) REQUIRE(mw_push(&q,&p,frame,sizeof(frame),600+j)==1);
        for (j=0;j<MW_CAPACITY;j++) REQUIRE(mw_take(&q,&event)==1 && event.receipt_ms==(uint64_t)(600+j));
        REQUIRE(mw_take(&q,&event)==0);
        REQUIRE(mw_push(&q,&p,frame,sizeof(frame),700)==1 && mw_take(&q,&event)==1 && event.receipt_ms==700);
    } else if (!strcmp(name,"full")) {
        for (j=0;j<=MW_CAPACITY;j++) (void)mw_push(&q,&p,frame,sizeof(frame),600+j);
        REQUIRE(mw_fault(&q)&MW_FULL);
        REQUIRE(mw_take(&q,&event)==-1 && !memcmp(&event,&before,sizeof(event)));
    } else if (!strcmp(name,"contention")) {
        REQUIRE(pthread_mutex_lock(&q.mutex)==0);
        producers[0]=(struct producer){&q,0,-2};
        REQUIRE(pthread_create(&threads[0],0,produce,&producers[0])==0);
        REQUIRE(pthread_join(threads[0],0)==0 && producers[0].result==-1);
        REQUIRE(pthread_mutex_unlock(&q.mutex)==0 && (mw_fault(&q)&MW_CONTENDED));
    } else if (!strcmp(name,"invalid")) {
        REQUIRE(mw_push(&q,&p,frame,MR_MAX_REPLY+1,600)==-1 && (mw_fault(&q)&MW_BAD_EVENT));
        REQUIRE(mw_push(&q,&p,frame,sizeof(frame),600)==-1);
        REQUIRE(mw_take(&q,&event)==-1 && !memcmp(&event,&before,sizeof(event)));
    } else if (!strcmp(name,"stop")) {
        mw_stop(&q); REQUIRE(mw_push(&q,&p,frame,sizeof(frame),600)==0 && !mw_fault(&q));
        REQUIRE(mw_take(&q,&event)==0 && !memcmp(&event,&before,sizeof(event)));
    } else if (!strcmp(name,"destroy")) {
        REQUIRE(mw_destroy(&q,1)==-1); mw_stop(&q);
        REQUIRE(mw_destroy(&q,0)==-1 && q.initialized);
    } else if (!strcmp(name,"concurrent")) {
        unsigned seen=0;
        for (j=0;j<8;j++) {
            producers[j]=(struct producer){&q,(unsigned)j,-2};
            REQUIRE(pthread_create(&threads[j],0,produce,&producers[j])==0);
        }
        for (j=0;j<8;j++) REQUIRE(pthread_join(threads[j],0)==0);
        if (!mw_fault(&q)) {
            for (j=0;j<8;j++) {
                unsigned id;
                REQUIRE(mw_take(&q,&event)==1); id=event.profile.session-7;
                REQUIRE(id<8 && !(seen&(1u<<id)) && !memcmp(event.bytes,frame,sizeof(frame)));
                seen|=1u<<id;
            }
            REQUIRE(seen==255);
        } else REQUIRE(mw_take(&q,&event)==-1);
    } else { mw_stop(&q); (void)mw_destroy(&q,1); return 2; }
    mw_stop(&q); REQUIRE(mw_destroy(&q,1)==0); return 0;
}
int main(int argc,char **argv)
{
    const char *const cases[]={"good","queue-full","queue-contention","late-callback","stuck",
        "clock-start","clock-mid","clock-back","short","extra","nul","no-record",
        "child-error","child-signal","flood","blocked-output","frozen-output"};
    size_t j;
    if (argc==1 || (argc==2 && !strcmp(argv[1],"--help"))) {
        puts("Usage: host_fixture --scenario NAME | --unit NAME");
        puts("Linux-only synthetic callbacks/child containment; no DSI, QNX or BMW operation."); return 0;
    }
    if (argc==3 && !strcmp(argv[1],"--unit")) return unit(argv[2]);
    if ((argc!=3 && argc!=5) || strcmp(argv[1],"--scenario")) return 2;
    if (argc==5) {
        char *end=0; long fd;
        if (strcmp(argv[3],"--observe-fd") || !argv[4][0]) return 2;
        errno=0; fd=strtol(argv[4],&end,10);
        if (errno || *end || fd<3 || fd>4096 || fcntl((int)fd,F_GETFD)<0) return 2;
        observe_fd=(int)fd;
    }
    for (j=0;j<sizeof(cases)/sizeof(cases[0]);j++) if (!strcmp(argv[2],cases[j])) {
        scenario=cases[j]; return parent_run();
    }
    return 2;
}
