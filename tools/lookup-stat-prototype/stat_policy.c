#include "stat_policy.h"

int nbt_stat_policy(unsigned subtype, uint32_t ioflag, unsigned eflag,
                    unsigned extra_type, size_t extra_length,
                    const unsigned char *path, size_t path_length,
                    const unsigned char *operation, size_t operation_length)
{
    /* stat() in the captured libc constructs COMBINE_CLOSE with a single
     * eight-byte _IO_STAT: type 0x104, length 8, reserved word zero.
     * O_NOCTTY | O_NONBLOCK is 0x880; unlike an ordinary open, access is 0.
     * Exact runtime framing and fields have not been observed on the car.
     */
    if (!path || !operation) return NBT_STAT_ARGUMENT;
    if (subtype != 1) return NBT_STAT_SUBTYPE;
    if (ioflag != UINT32_C(0x880)) return NBT_STAT_FLAGS;
    if (eflag || extra_type || extra_length != 8) return NBT_STAT_METADATA;
    if (path_length != 1 || path[0] != 0) return NBT_STAT_PATH;
    if (operation_length != 8) return NBT_STAT_OPERATION;
    if (operation[0] != 0x04 || operation[1] != 0x01 ||
        operation[2] != 0x08 || operation[3] != 0x00 ||
        operation[4] || operation[5] || operation[6] || operation[7])
        return NBT_STAT_OPERATION;
    return NBT_STAT_OK;
}
