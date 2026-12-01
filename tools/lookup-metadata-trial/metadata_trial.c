/* Separate dummy metadata redirect trial. No plugin, XML, HMI or diagnostic operation. */
#include "redirect_reply.h"
#include "metadata_reply.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifdef NBT_LOOKUP_HOST_TEST
#include <stdlib.h>
#ifndef NBT_TEST_ROOT
#error "Host tests require a private compiled-in fixture root"
#endif
#define RAM_ROOT NBT_TEST_ROOT
#define DEV_ROOT NBT_TEST_ROOT
#define LEASE_MS 100
#define ABSENCE_MS 100
#define CHILD_ALARM 1
#define TRIAL_ALARM 3
#define RESULT_KIND "host-standin"
#else
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <sys/iomsg.h>
#define RAM_ROOT "/ramdisk/mm"
#define DEV_ROOT "/dev"
#define LEASE_MS 10000
#define ABSENCE_MS 1000
#define CHILD_ALARM 15
#define TRIAL_ALARM 25
#define RESULT_KIND "native"
int nbt_lookup_sdk_request(const io_open_t *, size_t);
int nbt_stat_sdk_frame(const resmgr_context_t *, const io_open_t *);
int nbt_lookup_sdk_reply(resmgr_context_t *, unsigned char *, unsigned);
#endif

enum { BODY_BYTES = 586 };
struct paths { char directory[192], backing[224], endpoint[192]; };
struct ready {
    uint32_t magic;
    uint64_t directory_dev, directory_ino, file_dev, file_ino;
};

static int record(const char *format, ...)
{
    char line[512];
    size_t used = 0;
    int length;
    va_list args;
    va_start(args, format);
    length = vsnprintf(line, sizeof(line), format, args);
    va_end(args);
    if (length < 0 || (size_t)length >= sizeof(line)) return -1;
    while (used < (size_t)length) {
        ssize_t n = write(STDOUT_FILENO, line + used, (size_t)length - used);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return -1;
        used += (size_t)n;
    }
    return 0;
}
static int clock_ms(long long *out)
{
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now)) return -1;
    *out = (long long)now.tv_sec * 1000 + now.tv_nsec / 1000000;
    return 0;
}
static int signals_default(void)
{
    const int numbers[] = { SIGALRM, SIGCHLD, SIGHUP, SIGINT, SIGTERM };
    struct sigaction action;
    sigset_t set;
    size_t i;
    memset(&action, 0, sizeof(action));
    action.sa_handler = SIG_DFL;
    if (sigemptyset(&action.sa_mask) || sigemptyset(&set)) return -1;
    for (i = 0; i < sizeof(numbers)/sizeof(numbers[0]); ++i)
        if (sigaction(numbers[i], &action, NULL) || sigaddset(&set, numbers[i]))
            return -1;
    if (sigprocmask(SIG_UNBLOCK, &set, NULL)) return -1;
    action.sa_handler = SIG_IGN;
    return sigaction(SIGPIPE, &action, NULL);
}
static int make_paths(pid_t pid, struct paths *p)
{
    int a, b, c;
    if (pid <= 1) return -1;
    a = snprintf(p->directory, sizeof(p->directory),
                 RAM_ROOT "/.nbt-lookup-metadata.%lu", (unsigned long)pid);
    b = snprintf(p->backing, sizeof(p->backing), "%s/dummy-body.bin", p->directory);
    c = snprintf(p->endpoint, sizeof(p->endpoint),
                 DEV_ROOT "/nbt_lookup_metadata.%lu", (unsigned long)pid);
    return a < 0 || (size_t)a >= sizeof(p->directory) ||
           b < 0 || (size_t)b >= sizeof(p->backing) ||
           c < 0 || (size_t)c >= sizeof(p->endpoint) ? -1 : 0;
}
static int directory(const char *path)
{
    struct stat info;
    return lstat(path, &info) == 0 && S_ISDIR(info.st_mode);
}
static int absent(const char *path)
{
    struct stat info;
    errno = 0;
    return lstat(path, &info) < 0 && errno == ENOENT;
}
static int wait_absent(const char *path)
{
    struct timespec pause_time = { 0, 20000000 };
    long long started, now;
    if (clock_ms(&started)) return -1;
    for (;;) {
        if (absent(path)) return 0;
        if (clock_ms(&now) || now < started || now-started >= ABSENCE_MS) return -1;
        if (nanosleep(&pause_time, NULL) && errno != EINTR) return -1;
    }
}
static unsigned char expected_byte(size_t i)
{
    return (unsigned char)((i * 37u + 11u) & 255u);
}
static int exact_bytes(const unsigned char *bytes, size_t n, size_t offset)
{
    size_t i;
    for (i = 0; i < n; ++i) if (bytes[i] != expected_byte(offset + i)) return 0;
    return 1;
}
static int transfer(int fd, void *buffer, size_t n, int writing)
{
    size_t at = 0;
    while (at < n) {
        ssize_t count = writing ? write(fd, (char *)buffer + at, n - at)
                                : read(fd, (char *)buffer + at, n - at);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return -1;
        at += (size_t)count;
    }
    return 0;
}
static int file_matches(const struct stat *s, const struct ready *r)
{
    return S_ISREG(s->st_mode) && s->st_size == BODY_BYTES &&
           (s->st_mode & 0777) == 0444 && s->st_uid == geteuid() &&
           s->st_nlink == 1 && (uint64_t)s->st_dev == r->file_dev &&
           (uint64_t)s->st_ino == r->file_ino;
}
static int directory_matches(const struct stat *s, const struct ready *r)
{
    return S_ISDIR(s->st_mode) && s->st_uid == geteuid() &&
           (s->st_mode & 0777) == 0700 &&
           (uint64_t)s->st_dev == r->directory_dev &&
           (uint64_t)s->st_ino == r->directory_ino;
}
static int prepare_backing(const struct paths *p, struct ready *r)
{
    unsigned char bytes[BODY_BYTES];
    struct stat d, f;
    size_t i;
    int fd, failed = 0;
    if (!directory(RAM_ROOT) || !directory(DEV_ROOT) ||
        !absent(p->endpoint) || mkdir(p->directory, 0700)) return -1;
    if (lstat(p->directory, &d) || !S_ISDIR(d.st_mode) ||
        (d.st_mode & 0777) != 0700 || d.st_uid != geteuid()) return -1;
    fd = open(p->backing, O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (fd < 0) return -1;
    for (i = 0; i < sizeof(bytes); ++i) bytes[i] = expected_byte(i);
    if (transfer(fd, bytes, sizeof(bytes), 1) || fchmod(fd, 0444) || fstat(fd, &f))
        failed = 1;
    if (close(fd)) failed = 1;
    if (failed) return -1;
    memset(r, 0, sizeof(*r));
    r->magic = UINT32_C(0x4c4b5031);
    r->directory_dev = (uint64_t)d.st_dev; r->directory_ino = (uint64_t)d.st_ino;
    r->file_dev = (uint64_t)f.st_dev; r->file_ino = (uint64_t)f.st_ino;
    return file_matches(&f, r) ? 0 : -1;
}

#ifndef NBT_LOOKUP_HOST_TEST
static unsigned char reply[NBT_LOOKUP_REPLY_CAP];
static size_t reply_length;
static struct paths provider_paths;
static struct ready provider_identity;
static unsigned accepted, refused, opened, statted;
enum { STAT_SNAPSHOT_CAP = 128 };
static struct {
    unsigned char bytes[STAT_SNAPSHOT_CAP];
    unsigned seen, capacity, captured, clipped;
    int policy, msglen, offset;
} stat_snapshot;
static int last_policy, last_msglen;
static unsigned last_subtype, last_flags;
static volatile sig_atomic_t helper_stopped;
static void helper_stop(int number) { helper_stopped = number; }

static int redirect_open(resmgr_context_t *ctp, io_open_t *msg,
                          iofunc_attr_t *attr, void *extra)
{
    struct stat info;
    size_t available;
    int policy;
    (void)attr; (void)extra;
    if (!ctp || !msg || (void *)msg != (void *)ctp->msg || ctp->offset != 0 ||
        ctp->info.msglen < 0) {
        if (refused < 32) ++refused;
        return EINVAL;
    }
    available = (size_t)ctp->info.msglen;
    if (available > ctp->msg_max_size) available = ctp->msg_max_size;
    if (available >= 4 && msg->connect.subtype <= 1) {
        policy = nbt_stat_sdk_frame(ctp, msg);
        if (!stat_snapshot.seen) {
            size_t count = available < STAT_SNAPSHOT_CAP ? available : STAT_SNAPSHOT_CAP;
            stat_snapshot.seen = 1;
            stat_snapshot.policy = policy;
            stat_snapshot.msglen = ctp->info.msglen;
            stat_snapshot.capacity = ctp->msg_max_size;
            stat_snapshot.offset = ctp->offset;
            stat_snapshot.captured = (unsigned)count;
            stat_snapshot.clipped = (size_t)ctp->info.msglen != count;
            memcpy(stat_snapshot.bytes, msg, count);
        }
    } else if (available == 41 && (size_t)ctp->info.msglen < ctp->msg_max_size) {
        policy = nbt_lookup_sdk_request(msg, available);
    } else {
        policy = NBT_LOOKUP_ARGUMENT;
    }
    last_policy = policy; last_msglen = ctp->info.msglen;
    last_subtype = last_flags = ~0U;
    if (available >= 40) { last_subtype = msg->connect.subtype; last_flags = msg->connect.ioflag; }
    if (policy != NBT_LOOKUP_OK || accepted + refused >= 32 ||
        lstat(provider_paths.backing, &info) || !file_matches(&info, &provider_identity)) {
        if (refused < 32) ++refused;
        return EACCES;
    }
    ++accepted;
    if (msg->connect.subtype == 1) ++statted; else ++opened;
    return nbt_lookup_sdk_reply(ctp, reply, (unsigned)reply_length);
}
static int provider(int ready_fd)
{
    dispatch_t *dpp = NULL;
    dispatch_context_t *context = NULL, *next;
    resmgr_connect_funcs_t connect;
    resmgr_io_funcs_t io;
    resmgr_attr_t resource;
    iofunc_attr_t attr;
    struct timespec poll;
    struct sigaction action;
    long long started, now;
    int id = -1, failed = 1, error;
    alarm(CHILD_ALARM);
    memset(&action, 0, sizeof(action));
    action.sa_handler = helper_stop;
    if (sigemptyset(&action.sa_mask) || sigaction(SIGTERM, &action, NULL)) goto done;
    if (make_paths(getpid(), &provider_paths) ||
        prepare_backing(&provider_paths, &provider_identity) ||
        nbt_metadata_reply((uint32_t)getpid(), reply, sizeof(reply), &reply_length) ||
        strcmp((char *)reply + NBT_LOOKUP_HEADER_BYTES, provider_paths.backing)) goto done;
    dpp = dispatch_create();
    if (!dpp) goto done;
    memset(&resource, 0, sizeof(resource));
    resource.nparts_max = 1; resource.msg_max_size = 2048;
    memset(&connect, 0, sizeof(connect)); memset(&io, 0, sizeof(io));
    connect.nfuncs = _RESMGR_CONNECT_NFUNCS; connect.open = redirect_open;
    io.nfuncs = _RESMGR_IO_NFUNCS;
    iofunc_attr_init(&attr, S_IFREG | 0444, NULL, NULL);
    id = resmgr_attach(dpp, &resource, provider_paths.endpoint, _FTYPE_ANY, 0,
                       &connect, &io, &attr);
    if (id < 0) goto done;
    poll.tv_sec = 0; poll.tv_nsec = 100000000;
    if (dispatch_timeout(dpp, &poll) || !(context = dispatch_context_alloc(dpp)) ||
        clock_ms(&started) || transfer(ready_fd, &provider_identity, sizeof(provider_identity), 1))
        goto done;
    if (close(ready_fd)) { ready_fd = -1; goto done; }
    ready_fd = -1;
    for (;;) {
        if (helper_stopped) goto done;
        if (clock_ms(&now) || now < started) goto done;
        if (now - started >= LEASE_MS) break;
        errno = 0; next = dispatch_block(context); error = errno;
        if (next) context = next;
        if (!next || context->resmgr_context.rcvid < 0) {
            if (error == EINTR || error == ETIMEDOUT) continue;
            goto done;
        }
        if (dispatch_handler(context) < 0) goto done;
    }
    failed = refused || !opened || !statted;
done:
    if (ready_fd >= 0) close(ready_fd);
    if (id >= 0 && resmgr_detach(dpp, id, _RESMGR_DETACH_ALL)) failed = 1;
    if (context) dispatch_context_free(context);
    if (dpp && dispatch_destroy(dpp)) failed = 1;
    if (stat_snapshot.seen) {
        static const char digits[] = "0123456789abcdef";
        char hex[STAT_SNAPSHOT_CAP * 2 + 1];
        unsigned i;
        for (i = 0; i < stat_snapshot.captured; ++i) {
            hex[i*2] = digits[stat_snapshot.bytes[i] >> 4];
            hex[i*2+1] = digits[stat_snapshot.bytes[i] & 15];
        }
        hex[stat_snapshot.captured*2] = 0;
        if (record("STAT_FRAME policy=%d msglen=%d capacity=%u offset=%d captured=%u clipped=%u hex=%s\n",
            stat_snapshot.policy, stat_snapshot.msglen, stat_snapshot.capacity,
            stat_snapshot.offset, stat_snapshot.captured, stat_snapshot.clipped, hex)) failed = 1;
    }
    if (record("HELPER exit=%d accepted=%u opens=%u stats=%u refused=%u last_policy=%d subtype=%u flags=%u msglen=%d backing=preserved\n",
        failed, accepted, opened, statted, refused, last_policy, last_subtype, last_flags,
        last_msglen)) failed = 1;
    return failed;
}
#else
/* Linux test double only: a symlink is not a process-owned QNX namespace. */
static int provider(int ready_fd)
{
    struct paths p;
    struct ready r;
    const char *mode = getenv("NBT_TEST_CASE");
    struct timespec pause_time = { 0, 10000000 };
    long long started, now;
    alarm(CHILD_ALARM);
    if (make_paths(getpid(), &p) || prepare_backing(&p, &r) ||
        symlink(p.backing, p.endpoint)) return 1;
    if (mode && !strcmp(mode, "no-ready")) for (;;) pause();
    if (mode && !strcmp(mode, "bad-body")) {
        unsigned char bad = 0;
        int fd;
        if (chmod(p.backing, 0600) || (fd = open(p.backing, O_WRONLY)) < 0) return 1;
        if (write(fd, &bad, 1) != 1 || close(fd) || chmod(p.backing, 0444)) return 1;
    }
    if (clock_ms(&started) || transfer(ready_fd, &r, sizeof(r), 1) || close(ready_fd)) return 1;
    do {
        if (nanosleep(&pause_time, NULL) || clock_ms(&now) || now < started) return 1;
    } while (now - started < LEASE_MS);
    if (!(mode && !strcmp(mode, "keep-name")) && unlink(p.endpoint)) return 1;
    return mode && !strcmp(mode, "error-exit") ? 1 : 0;
}
#endif

/* Only an exact successful wait or ECHILD ends ownership. */
static int reap(pid_t child, int *owned, int *status)
{
    pid_t result;
    do result = waitpid(child, status, 0); while (result < 0 && errno == EINTR);
    if (result == child) { *owned = 0; return 0; }
    if (result < 0 && errno == ECHILD) *owned = 0;
    return -1;
}
static int direct_check(const struct paths *p, const struct ready *r)
{
    unsigned char bytes[BODY_BYTES];
    struct stat info;
    int fd, failed = 0;
    if (lstat(p->directory, &info) || !directory_matches(&info, r) ||
        lstat(p->backing, &info) || !file_matches(&info, r)) return -1;
    fd = open(p->backing, O_RDONLY);
    if (fd < 0) return -1;
    if (fstat(fd, &info) || !file_matches(&info, r) ||
        transfer(fd, bytes, sizeof(bytes), 0) || !exact_bytes(bytes, sizeof(bytes), 0)) failed = 1;
    if (close(fd)) failed = 1;
    return failed ? -1 : 0;
}
static void usage(const char *name)
{
    printf("Usage: %s --normal-expiry\n", name);
    puts("Revision: lookup-metadata-2; default/help creates nothing.");
    puts("Fixed dummy RAM file metadata and open-handle test; no plugin, XML, HMI or RPM.");
    puts("Offline review build: do not run on the car before target package review.");
}
int main(int argc, char **argv)
{
    struct paths p;
    struct ready ready;
    struct stat info;
    unsigned char bytes[BODY_BYTES];
    long long started, now;
    int pipes[2] = {-1, -1}, owned = 0, status = 0, fd = -1;
    int error, unexpected, failed = 1, error_snapshot;
    FILE *stream = NULL;
    pid_t child = -1;
    const char *phase = "setup";
    if (argc == 1 || (argc == 2 && !strcmp(argv[1], "--help"))) { usage(argv[0]); return 0; }
    if (argc != 2 || strcmp(argv[1], "--normal-expiry")) {
        usage(argv[0]); return 2;
    }
    if (signals_default()) return 1;
    alarm(TRIAL_ALARM);
    if (clock_ms(&started) || !directory(RAM_ROOT) || !directory(DEV_ROOT) ||
        record("BEGIN kind=%s mode=%s pid=%ld\n", RESULT_KIND, argv[1]+2, (long)getpid()) ||
        pipe(pipes)) goto done;
    child = fork();
    if (child < 0) goto done;
    if (!child) {
        int result;
        close(pipes[0]); result = provider(pipes[1]); _exit(result);
    }
    owned = 1;
    close(pipes[1]); pipes[1] = -1;
    if (make_paths(child, &p) || transfer(pipes[0], &ready, sizeof(ready), 0) ||
        ready.magic != UINT32_C(0x4c4b5031)) goto done;
    close(pipes[0]); pipes[0] = -1;
    phase = "direct-control";
    if (direct_check(&p, &ready) ||
        record("READY provider=%ld endpoint=%s backing=%s\n", (long)child, p.endpoint, p.backing)) goto done;
    phase = "metadata-control";
    if (stat(p.endpoint, &info) || !file_matches(&info, &ready) ||
        record("STAT_BEFORE bytes=586 mode=0444 identity=backing\n")) goto done;
    phase = "held-controls";
    fd = open(p.endpoint, O_RDONLY);
    if (fd < 0 || fstat(fd, &info) || !file_matches(&info, &ready) ||
        transfer(fd, bytes, 100, 0) || !exact_bytes(bytes, 100, 0) ||
        lseek(fd, 0, SEEK_CUR) != 100) goto done;
    stream = fopen(p.endpoint, "rb");
    if (!stream || setvbuf(stream, NULL, _IONBF, 0) ||
        fstat(fileno(stream), &info) || !file_matches(&info, &ready) ||
        fseek(stream, 0, SEEK_END) || ftell(stream) != BODY_BYTES ||
        fseek(stream, 0, SEEK_SET) || fread(bytes, 100, 1, stream) != 1 ||
        !exact_bytes(bytes, 100, 0) ||
        record("HELD raw_offset=100 stdio=unbuffered identity=backing\n")) goto done;
    phase = "provider-exit";
    if (reap(child, &owned, &status)) goto done;
    if (!(WIFEXITED(status) && WEXITSTATUS(status) == 0)) goto done;
    if (record("REAPED provider=%ld expected=exit0\n", (long)child)) goto done;
    phase = "new-open-refusal";
    if (wait_absent(p.endpoint)) goto done;
    errno = 0; unexpected = open(p.endpoint, O_RDONLY); error = errno;
    if (unexpected >= 0) { close(unexpected); goto done; }
    if (error != ENOENT || record("NEW_OPEN refused errno=%d\n", error)) goto done;
    phase = "new-stat-refusal";
    errno = 0; unexpected = stat(p.endpoint, &info); error = errno;
    if (unexpected != -1 || error != ENOENT || record("STAT_AFTER refused errno=%d\n", error)) goto done;
    phase = "held-survival";
    if (fstat(fd, &info) || !file_matches(&info, &ready) ||
        lseek(fd, 0, SEEK_SET) != 0 || transfer(fd, bytes, sizeof(bytes), 0) ||
        !exact_bytes(bytes, sizeof(bytes), 0)) goto done;
    error = close(fd); fd = -1;
    if (error || record("RAW_AFTER bytes=586 seek=0 close=0\n")) goto done;
    if (fstat(fileno(stream), &info) || !file_matches(&info, &ready) ||
        fseek(stream, 0, SEEK_END) || ftell(stream) != BODY_BYTES ||
        fseek(stream, 0, SEEK_SET) || fread(bytes, sizeof(bytes), 1, stream) != 1 ||
        !exact_bytes(bytes, sizeof(bytes), 0) || ferror(stream)) goto done;
    error = fclose(stream); stream = NULL;
    if (error || record("STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes\n")) goto done;
    phase = "backing-and-cleanup";
    if (direct_check(&p, &ready) || lstat(p.directory, &info) ||
        !directory_matches(&info, &ready) || lstat(p.backing, &info) ||
        !file_matches(&info, &ready) || unlink(p.backing) || rmdir(p.directory) ||
        record("CLEANED backing=exact-owned-file directory=exact-owned-directory\n")) goto done;
    if (clock_ms(&now) || now < started || now - started >= TRIAL_ALARM * 1000LL ||
        record("RESULT candidate=complete revision=lookup-metadata-2 kind=%s mode=%s elapsed_ms=%lld\n", RESULT_KIND, argv[1]+2, now-started) ||
        clock_ms(&now) || now < started || now-started >= TRIAL_ALARM * 1000LL) goto done;
    failed = 0;
done:
    /* The whole-trial alarm stays armed across output, close, kill and wait.
     * Aborts preserve backing fixtures for inspection; SIGALRM may terminate
     * before this path. The helper has its own independent termination alarm.
     */
    error_snapshot = errno;
    if (stream) fclose(stream);
    if (fd >= 0) close(fd);
    if (pipes[0] >= 0) close(pipes[0]);
    if (pipes[1] >= 0) close(pipes[1]);
    if (owned) { kill(child, SIGTERM); reap(child, &owned, &status); }
    if (failed) record("STOP phase=%s errno_snapshot=%d fixtures=preserved-if-created\n", phase, error_snapshot);
    if (!failed) alarm(0);
    return failed ? 1 : 0;
}
