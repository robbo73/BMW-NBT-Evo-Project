/* Controller-test translation unit only. Never compiled into the QNX ELF.
 * Parse libc's declarations before replacing function calls, so inline
 * stat/__xstat/stat64 header implementations cannot bypass the test seam.
 * A function-like macro leaves every "struct stat" type unchanged.
 */
#include <sys/stat.h>
int nbt_host_stat(const char *, struct stat *);
#ifdef stat
#undef stat
#endif
#define stat(path, info) nbt_host_stat((path), (info))
#include "../metadata_trial.c"
#undef stat
