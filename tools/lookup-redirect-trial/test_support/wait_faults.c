/* Linux-only ownership faults. Never linked into the QNX binary. */
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
pid_t __real_waitpid(pid_t, int *, int);
int __real_kill(pid_t, int);
static int injected, collected;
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
