/* Real filesystem semantics through an alternate API, outside --wrap=stat. */
#include <fcntl.h>
#include <sys/stat.h>
int nbt_forwarded_stat(const char *path, struct stat *info)
{
    return fstatat(AT_FDCWD, path, info, 0);
}
