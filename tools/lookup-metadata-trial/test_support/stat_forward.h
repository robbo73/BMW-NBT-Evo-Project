/* Host regression only: force a header-level forwarding symbol on every libc. */
#ifndef NBT_HOST_STAT_FORWARD_H
#define NBT_HOST_STAT_FORWARD_H
#include <sys/stat.h>
int nbt_forwarded_stat(const char *, struct stat *);
#ifdef stat
#undef stat
#endif
#define stat(path, info) nbt_forwarded_stat((path), (info))
#endif
