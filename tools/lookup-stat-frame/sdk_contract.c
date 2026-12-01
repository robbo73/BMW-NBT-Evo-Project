/* Offline SDK binding only. No registered callback or target executable. */
#include "stat_frame.h"
#include <stddef.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <sys/resmgr.h>
#include <sys/iomsg.h>
#include <sys/neutrino.h>

#define CHECK(name, expression) typedef char name[(expression) ? 1 : -1]
CHECK(pointer_size, sizeof(void *) == 4);
CHECK(connect_type_offset, offsetof(struct _io_connect, type) == 0);
CHECK(connect_subtype_offset, offsetof(struct _io_connect, subtype) == 2);
CHECK(connect_file_type_offset, offsetof(struct _io_connect, file_type) == 4);
CHECK(connect_flags_offset, offsetof(struct _io_connect, ioflag) == 20);
CHECK(connect_mode_offset, offsetof(struct _io_connect, mode) == 24);
CHECK(connect_sflag_offset, offsetof(struct _io_connect, sflag) == 28);
CHECK(connect_access_offset, offsetof(struct _io_connect, access) == 30);
CHECK(connect_zero_offset, offsetof(struct _io_connect, zero) == 32);
CHECK(connect_path_length_offset, offsetof(struct _io_connect, path_len) == 34);
CHECK(connect_eflag_offset, offsetof(struct _io_connect, eflag) == 36);
CHECK(connect_extra_type_offset, offsetof(struct _io_connect, extra_type) == 37);
CHECK(connect_extra_length_offset, offsetof(struct _io_connect, extra_len) == 38);
CHECK(connect_path_offset, offsetof(struct _io_connect, path) == 40);
CHECK(connect_type, _IO_CONNECT == 0x100);
CHECK(stat_type, _IO_STAT == 0x104);
CHECK(stat_size, sizeof(struct _io_stat) == 8);
CHECK(stat_subtype, _IO_CONNECT_COMBINE_CLOSE == 1);
CHECK(message_alignment, _QNX_MSG_ALIGN == 8);
CHECK(context_received_offset, offsetof(resmgr_context_t, info.msglen) == 32);
CHECK(context_message_offset, offsetof(resmgr_context_t, msg) == 52);
CHECK(context_capacity_offset, offsetof(resmgr_context_t, msg_max_size) == 68);
CHECK(context_offset_offset, offsetof(resmgr_context_t, offset) == 76);
CHECK(iov_size, sizeof(iov_t) == 8);
CHECK(context_iov_offset, offsetof(resmgr_context_t, iov) == 84);
CHECK(context_size, sizeof(resmgr_context_t) == 92);
CHECK(resource_requested_capacity_offset, offsetof(resmgr_attr_t, msg_max_size) == 8);

const unsigned nbt_stat_frame_sdk_values[] = {
    sizeof(void *), offsetof(struct _io_connect, type),
    offsetof(struct _io_connect, subtype), offsetof(struct _io_connect, file_type),
    offsetof(struct _io_connect, ioflag), offsetof(struct _io_connect, mode),
    offsetof(struct _io_connect, sflag), offsetof(struct _io_connect, access),
    offsetof(struct _io_connect, zero), offsetof(struct _io_connect, path_len),
    offsetof(struct _io_connect, eflag), offsetof(struct _io_connect, extra_type),
    offsetof(struct _io_connect, extra_len), offsetof(struct _io_connect, path),
    _IO_CONNECT, _IO_STAT, sizeof(struct _io_stat), _IO_CONNECT_COMBINE_CLOSE,
    _QNX_MSG_ALIGN, offsetof(resmgr_context_t, info.msglen),
    offsetof(resmgr_context_t, msg), offsetof(resmgr_context_t, msg_max_size),
    offsetof(resmgr_context_t, offset), sizeof(iov_t),
    offsetof(resmgr_context_t, iov), sizeof(resmgr_context_t),
    offsetof(resmgr_attr_t, msg_max_size)
};

int nbt_stat_sdk_frame(const resmgr_context_t *context, const io_open_t *message)
{
    if (!context) return NBT_STAT_FRAME_CONTEXT;
    return nbt_stat_frame_context(message, context->msg, context->offset,
                                  context->info.msglen, context->msg_max_size);
}
