/* Host-only decoder of copied fixture bytes, not a DSI API/ABI definition. */
#ifndef NBT_DSI_MESSAGE_HOST_H
#define NBT_DSI_MESSAGE_HOST_H
#if defined(__QNX__) || defined(__QNXNTO__)
#error "Host-only copied-message decoder; native DSI mapping remains unverified"
#endif
#include <stddef.h>
#include <stdint.h>
enum { DM_HEADER_BYTES=16, DM_PREFIX_BYTES=32, DM_PAYLOAD_CAP=13,
       DM_BODY_CAP=45, DM_MALFORMED=-1, DM_IGNORE=0, DM_DECODED=1, DM_REJECTED=2 };
struct dm_cursor { const unsigned char *bytes; size_t size,position; int failed; };
/* Restricted owned-buffer cursor, only alignments 1,2,4 and positive counts.
 * Relevant native behavior: align before copying; success returns byte count.
 * It is not a general reimplementation or replacement for DSIRead. */
int dm_read(struct dm_cursor *cursor,void *out,size_t bytes,unsigned alignment);
struct dm_event { uint32_t opaque_word0,type,id,cookie; };
int dm_event_copy(const void *header,size_t bytes,struct dm_event *out);
struct dm_message {
    struct dm_event event;
    uint32_t transport,kind,flags,message_client_word,length;
    uint16_t target,source,key,function;
    uint8_t fblock,instance,operation,reserved;
    unsigned char payload[DM_PAYLOAD_CAP];
};
int dm_decode_message(const void *header,size_t header_bytes,
                      const void *body,size_t body_bytes,struct dm_message *out);
struct dm_route {
    uint16_t target,source,key,function;
    uint8_t operation,reserved[3];
};
enum { DM_TR=1,DM_KIND=2,DM_FLAGS=4,DM_TARGET=8,DM_SOURCE=16,DM_KEY=32,
       DM_FUNCTION=64,DM_OPERATION=128,DM_BAD_ROUTE=256 };
/* Zero means matches this explicitly supplied HOST FIXTURE route only.
 * It never verifies request identity, session echo or measurement freshness. */
unsigned dm_route_issues(const struct dm_message *message,const struct dm_route *route);
#endif
