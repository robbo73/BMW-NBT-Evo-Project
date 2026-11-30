#include "redirect_reply.h"
#include <stdio.h>
#include <string.h>

int nbt_lookup_reply(uint32_t owner_pid, unsigned char *out, size_t capacity,
                     size_t *written)
{
    char path[128];
    int length;
    size_t total, path_bytes;
    if (!out || !written) return NBT_LOOKUP_ARGUMENT;
    if (owner_pid == 0 || owner_pid > UINT32_C(2147483647))
        return NBT_LOOKUP_PID;
    length = snprintf(path, sizeof(path),
        "/ramdisk/mm/.nbt-lookup-redirect.%lu/dummy-body.bin",
        (unsigned long)owner_pid);
    if (length < 0 || (size_t)length >= sizeof(path)) return NBT_LOOKUP_CAPACITY;
    path_bytes = (size_t)length + 1;
    total = NBT_LOOKUP_HEADER_BYTES + path_bytes;
    if (path_bytes > UINT16_MAX || total > capacity) return NBT_LOOKUP_CAPACITY;
    /* nentries=0: no 32-byte server-entry vector. The absolute path follows
     * the 20-byte header immediately, including its terminating NUL.
     * Optional flags, chroot, umask and reserved fields remain zero.
     */
    memset(out, 0, NBT_LOOKUP_HEADER_BYTES);
    out[18] = (unsigned char)(path_bytes & 255);
    out[19] = (unsigned char)(path_bytes >> 8);
    memcpy(out + NBT_LOOKUP_HEADER_BYTES, path, path_bytes);
    *written = total;
    return NBT_LOOKUP_OK;
}

int nbt_lookup_policy(unsigned subtype, uint32_t ioflag, unsigned eflag,
                      unsigned extra_type, unsigned extra_length,
                      const unsigned char *path, size_t path_bytes)
{
    /* Captured QNX values: COMBINE=0, COMBINE_CLOSE=1, OPEN=2.
     * Stat-style requests may have ioflag=0; readonly opens use RD=1.
     * Every other flag is refused until reviewed, including write/create.
     */
    if (subtype > 2) return NBT_LOOKUP_SUBTYPE;
    if (ioflag & ~UINT32_C(1)) return NBT_LOOKUP_FLAGS;
    if (eflag || extra_type || extra_length) return NBT_LOOKUP_EXTRA;
    if (!path || path_bytes != 1 || path[0] != 0) return NBT_LOOKUP_PATH;
    return NBT_LOOKUP_OK;
}
