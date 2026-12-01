#ifndef NBT_STAT_POLICY_H
#define NBT_STAT_POLICY_H
#include <stddef.h>
#include <stdint.h>

enum {
    NBT_STAT_OK = 0,
    NBT_STAT_ARGUMENT,
    NBT_STAT_SUBTYPE,
    NBT_STAT_FLAGS,
    NBT_STAT_METADATA,
    NBT_STAT_PATH,
    NBT_STAT_OPERATION
};

/* Pure policy over already-bounded fields and one separately bounded tail.
 * No complete-message framing, SDK handler, forwarding, writes or target I/O.
 */
int nbt_stat_policy(unsigned subtype, uint32_t ioflag, unsigned eflag,
                    unsigned extra_type, size_t extra_length,
                    const unsigned char *path, size_t path_length,
                    const unsigned char *operation, size_t operation_length);
#endif
