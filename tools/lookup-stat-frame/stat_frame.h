#ifndef NBT_STAT_FRAME_H
#define NBT_STAT_FRAME_H
#include "stat_policy.h"

enum {
    NBT_STAT_FRAME_BYTES = 56,
    /* The car libc allocates requested 2048 + 0x5c + parts*8,
     * then exposes allocation - 0x54 - parts*8 as context capacity.
     * This bounded profile therefore allows at most 2048 + 8 bytes.
     * The complete message is still exactly 56 bytes, not this cap.
     */
    NBT_STAT_FRAME_CAP = 2056,
    NBT_STAT_FRAME_BOUNDS = 7,
    NBT_STAT_FRAME_HEADER = 8,
    NBT_STAT_FRAME_CONTEXT = 9
};

/* Read-only candidate profile over the complete received message.
 * Caller supplies the actual copied byte count and allocated capacity.
 * A full receive buffer is refused rather than presumed untruncated.
 */
int nbt_stat_frame_policy(const unsigned char *message, size_t received,
                          size_t capacity);
int nbt_stat_frame_context(const void *message, const void *context_message,
                           int context_offset, int received, size_t capacity);
#endif
