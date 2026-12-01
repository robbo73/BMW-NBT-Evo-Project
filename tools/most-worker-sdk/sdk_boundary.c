/* Offline SDK declaration capture. No main, DSI binding or execution path. */
#if !defined(__QNX__) && !defined(__QNXNTO__)
#error "Use the QNX SDK for preprocessing/assembly only; this is not a host shim"
#endif
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/neutrino.h>
#include <pthread.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <dlfcn.h>

#define CHECK(name, test) typedef char nbt_check_##name[(test) ? 1 : -1]
CHECK(pointer32, sizeof(void *) == 4);
CHECK(u32, sizeof(uint32_t) == 4);
CHECK(u64, sizeof(uint64_t) == 8);
CHECK(callback_pointer32, sizeof(void (*)(void)) == 4);

/* Public SDK signatures only. These do not describe any private DSI object. */
struct nbt_sdk_api {
    int (*thread_create)(pthread_t *, const pthread_attr_t *,
                         void *(*)(void *), void *);
    int (*thread_join)(pthread_t, void **);
    int (*mutex_init)(pthread_mutex_t *, const pthread_mutexattr_t *);
    int (*mutex_trylock)(pthread_mutex_t *);
    int (*mutex_unlock)(pthread_mutex_t *);
    int (*mutex_destroy)(pthread_mutex_t *);
    int (*clock_read)(clockid_t, struct timespec *);
    int (*clock_resolution)(clockid_t, struct timespec *);
    int (*timer_make)(clockid_t, struct sigevent *, timer_t *);
    int (*timer_arm)(timer_t, int, const struct itimerspec *, struct itimerspec *);
    int (*timer_remove)(timer_t);
    pid_t (*process_fork)(void);
    pid_t (*process_wait)(pid_t, int *, int);
    int (*process_kill)(pid_t, int);
    int (*pipe_make)(int [2]);
    ssize_t (*fd_read)(int, void *, size_t);
    ssize_t (*fd_write)(int, const void *, size_t);
    int (*fd_close)(int);
    int (*signal_action)(int, const struct sigaction *, struct sigaction *);
    void *(*library_open)(const char *, int);
    void *(*library_symbol)(void *, const char *);
    int (*library_close)(void *);
};

const struct nbt_sdk_api nbt_sdk_signatures = {
    pthread_create, pthread_join, pthread_mutex_init, pthread_mutex_trylock,
    pthread_mutex_unlock, pthread_mutex_destroy, clock_gettime, clock_getres,
    timer_create, timer_settime, timer_delete, fork, waitpid, kill, pipe,
    read, write, close, sigaction, dlopen, dlsym, dlclose
};

/* Assembly retains named unsigned constants, avoiding a target execution. */
#define VALUE(name, expression) const unsigned nbt_sdk_##name = (unsigned)(expression)
VALUE(pointer_bytes, sizeof(void *));
VALUE(pthread_bytes, sizeof(pthread_t));
VALUE(mutex_bytes, sizeof(pthread_mutex_t));
VALUE(timer_bytes, sizeof(timer_t));
VALUE(pid_bytes, sizeof(pid_t));
VALUE(timespec_bytes, sizeof(struct timespec));
VALUE(timespec_nsec_offset, offsetof(struct timespec, tv_nsec));
VALUE(sigevent_bytes, sizeof(struct sigevent));
VALUE(sigevent_notify_offset, offsetof(struct sigevent, sigev_notify));
VALUE(sigevent_signo_offset, offsetof(struct sigevent, sigev_signo));
VALUE(itimerspec_bytes, sizeof(struct itimerspec));
VALUE(itimerspec_value_offset, offsetof(struct itimerspec, it_value));
VALUE(pollfd_bytes, sizeof(struct pollfd));
VALUE(pollfd_events_offset, offsetof(struct pollfd, events));
VALUE(pollfd_revents_offset, offsetof(struct pollfd, revents));
VALUE(clock_monotonic, CLOCK_MONOTONIC);
VALUE(clock_realtime, CLOCK_REALTIME);
VALUE(sigev_signal, SIGEV_SIGNAL);
VALUE(sigkill, SIGKILL);
VALUE(sigterm, SIGTERM);
VALUE(sigchld, SIGCHLD);
VALUE(wnohang, WNOHANG);
VALUE(nonblock, O_NONBLOCK);
VALUE(cloexec, FD_CLOEXEC);
VALUE(getfl, F_GETFL);
VALUE(setfl, F_SETFL);
VALUE(getfd, F_GETFD);
VALUE(setfd, F_SETFD);
VALUE(pollin, POLLIN);
VALUE(pollhup, POLLHUP);
VALUE(pollerr, POLLERR);
VALUE(pollnval, POLLNVAL);
VALUE(eagain, EAGAIN);
VALUE(ewouldblock, EWOULDBLOCK);
VALUE(eintr, EINTR);
VALUE(ebusy, EBUSY);
VALUE(echild, ECHILD);
VALUE(rtld_now, RTLD_NOW);
VALUE(rtld_local, RTLD_LOCAL);

/* Variadic/generic interfaces typechecked with ordinary calls, never run. */
int nbt_sdk_poll_capture(struct pollfd *descriptor)
{
    return poll(descriptor, 1, 0);
}
int nbt_sdk_nonblock_capture(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    return flags < 0 ? -1 : fcntl(fd, F_SETFL, flags | O_NONBLOCK);
}
void nbt_sdk_signal_event_capture(struct sigevent *event, int signo)
{
    /* Same member assignment style as the previously compiled supervisor. */
    event->sigev_notify = SIGEV_SIGNAL;
    event->sigev_signo = signo;
}
