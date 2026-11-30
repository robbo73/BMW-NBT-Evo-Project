#ifndef NBT_REDIRECT_REPLY_H
#define NBT_REDIRECT_REPLY_H
#include <stddef.h>
#include <stdint.h>

enum { NBT_LOOKUP_HEADER_BYTES = 20, NBT_LOOKUP_REPLY_CAP = 160 };
enum nbt_lookup_result {
    NBT_LOOKUP_OK, NBT_LOOKUP_ARGUMENT, NBT_LOOKUP_PID,
    NBT_LOOKUP_CAPACITY, NBT_LOOKUP_SUBTYPE, NBT_LOOKUP_FLAGS,
    NBT_LOOKUP_EXTRA, NBT_LOOKUP_PATH
};

/* Pure functions only. No path is opened, registered or written. */
int nbt_lookup_reply(uint32_t owner_pid, unsigned char *out, size_t capacity,
                     size_t *written);
int nbt_lookup_policy(unsigned subtype, uint32_t ioflag, unsigned eflag,
                      unsigned extra_type, unsigned extra_length,
                      const unsigned char *path, size_t path_bytes);
#endif
