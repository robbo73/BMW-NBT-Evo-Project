#include "metadata_reply.h"
#include <stdio.h>
#include <string.h>

int nbt_metadata_reply(uint32_t owner_pid, unsigned char *out, size_t capacity,
                     size_t *written)
{
    char path[128];
    int length;
    size_t total, path_bytes;
    if (!out || !written) return NBT_LOOKUP_ARGUMENT;
    if (owner_pid <= 1 || owner_pid > UINT32_C(2147483647))
        return NBT_LOOKUP_PID;
    length = snprintf(path, sizeof(path),
        "/ramdisk/mm/.nbt-lookup-metadata.%lu/dummy-body.bin",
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
