/* Linux-only ownership faults. Never linked into the QNX binary. */
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
pid_t __real_waitpid(pid_t, int *, int);
int __real_kill(pid_t, int);
ssize_t __real_write(int, const void *, size_t);
int __real_clock_gettime(clockid_t, struct timespec *);
static int injected, collected;
static int candidate_written;
pid_t __wrap_waitpid(pid_t pid, int *status, int options)
{
    const char *fault = getenv("NBT_TEST_WAIT");
    pid_t result;
    if (!injected && fault) {
        injected = 1;
        if (!strcmp(fault, "ECHILD")) {
            result = __real_waitpid(pid, status, options);
            if (result == pid) collected = 1;
            errno = ECHILD; return -1;
        }
        if (!strcmp(fault, "EIO")) { errno = EIO; return -1; }
    }
    result = __real_waitpid(pid, status, options);
    if (result == pid) collected = 1;
    return result;
}
int __wrap_kill(pid_t pid, int number)
{
    if (pid <= 1 || collected) {
        fputs("HOST_UNOWNED_SIGNAL\n", stderr); errno = EPERM; return -1;
    }
    fprintf(stderr, "HOST_OWNED_SIGNAL number=%d\n", number);
    return __real_kill(pid, number);
}
ssize_t __wrap_write(int fd, const void *buffer, size_t size)
{
    static const char token[] = "RESULT candidate=complete";
    ssize_t result = __real_write(fd, buffer, size);
    if (fd == STDOUT_FILENO && size >= sizeof(token)-1 &&
        !memcmp(buffer, token, sizeof(token)-1) && result > 0)
        candidate_written = 1;
    return result;
}
int __wrap_clock_gettime(clockid_t clock, struct timespec *now)
{
    const char *fault = getenv("NBT_TEST_CLOCK");
    if (candidate_written && fault && !strcmp(fault, "after-result")) {
        errno = EIO; return -1;
    }
    return __real_clock_gettime(clock, now);
}

int nbt_host_stat(const char *path, struct stat *info)
{
    static int done;
    const char *mode = getenv("NBT_TEST_STAT");
    int rc;
    if (!done && mode && strstr(path, "/nbt_lookup_metadata.")) {
        done = 1;
        fprintf(stderr, "HOST_STAT_INJECTED mode=%s\n", mode);
        if (!strcmp(mode, "error")) { errno = EACCES; return -1; }
        rc = stat(path, info);
        if (!rc && !strcmp(mode, "wrong-identity")) ++info->st_ino;
        return rc;
    }
    return stat(path, info);
}
