#include "stat_frame.h"

static unsigned little16(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}
static uint32_t little32(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

int nbt_stat_frame_policy(const unsigned char *message, size_t received,
                          size_t capacity)
{
    size_t path_length, operation_offset;
    if (!message || capacity > NBT_STAT_FRAME_CAP ||
        received != NBT_STAT_FRAME_BYTES || received >= capacity)
        return NBT_STAT_FRAME_BOUNDS;
    /* All fixed fields are inside the established 56 copied bytes.
     * Reply limits, route key and handle at +8..+19 are opaque transport
     * fields; they neither select an operation nor grant authorization.
     */
    if (little16(message) != 0x100 || little32(message + 4) != 0 ||
        little32(message + 24) != 0 || little16(message + 28) != 0x40 ||
        little16(message + 30) != 0 || little16(message + 32) != 0)
        return NBT_STAT_FRAME_HEADER;
    path_length = little16(message + 34);
    if (path_length != 1) return NBT_STAT_PATH;
    operation_offset = (40 + path_length + 7) & ~(size_t)7;
    if (operation_offset > received || received - operation_offset != 8)
        return NBT_STAT_FRAME_BOUNDS;
    /* Padding +41..+47 is not an I/O operation and need not be zero.
     * Exact total length and the non-chained tail exclude an appended op.
     */
    return nbt_stat_policy(little16(message + 2), little32(message + 20),
        message[36], message[37], little16(message + 38),
        message + 40, path_length, message + operation_offset,
        received - operation_offset);
}

int nbt_stat_frame_context(const void *message, const void *context_message,
                           int context_offset, int received, size_t capacity)
{
    if (!message || message != context_message || context_offset != 0 || received < 0)
        return NBT_STAT_FRAME_CONTEXT;
    return nbt_stat_frame_policy((const unsigned char *)message,
                                  (size_t)received, capacity);
}
