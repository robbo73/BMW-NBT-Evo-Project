#ifndef NBT_METADATA_REPLY_H
#define NBT_METADATA_REPLY_H
#include "redirect_reply.h"
int nbt_metadata_reply(uint32_t owner_pid, unsigned char *out, size_t capacity,
                        size_t *written);
#endif
