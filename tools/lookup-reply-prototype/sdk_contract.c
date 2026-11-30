/* Assembly-only SDK binding check. No main(), dispatch or resmgr_attach. */
#include "redirect_reply.h"
#include <stddef.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <sys/iomsg.h>
#include <sys/neutrino.h>

#ifndef SETIOV
#error "SETIOV must be provided by the QNX headers before using _RESMGR_PTR"
#endif

#define CHECK(name, expression) typedef char name[(expression) ? 1 : -1]
CHECK(header_size, sizeof(struct _io_connect_link_reply) == NBT_LOOKUP_HEADER_BYTES);
CHECK(path_length_offset, offsetof(struct _io_connect_link_reply, path_len) == 18);
CHECK(connect_path_offset, offsetof(struct _io_connect, path) == 40);
CHECK(combine_value, _IO_CONNECT_COMBINE == 0);
CHECK(combine_close_value, _IO_CONNECT_COMBINE_CLOSE == 1);
CHECK(open_value, _IO_CONNECT_OPEN == 2);
CHECK(read_value, _IO_FLAG_RD == 1);
CHECK(write_value, _IO_FLAG_WR == 2);
CHECK(status_value, ((_IO_CONNECT_RET_FLAG | _IO_CONNECT_RET_LINK) == 0x80010000U));

/* The future caller must supply the actual received message byte count.
 * This function is not a registered handler; the source capture alone
 * does not establish dispatch-context byte-count semantics.
 */
int nbt_lookup_sdk_request(const io_open_t *msg, size_t received_bytes)
{
    size_t fixed = offsetof(struct _io_connect, path);
    size_t length;
    if (!msg || received_bytes < fixed) return NBT_LOOKUP_ARGUMENT;
    if (msg->connect.type != _IO_CONNECT) return NBT_LOOKUP_ARGUMENT;
    length = msg->connect.path_len;
    if (length > received_bytes - fixed) return NBT_LOOKUP_PATH;
    return nbt_lookup_policy(msg->connect.subtype, msg->connect.ioflag,
        msg->connect.eflag, msg->connect.extra_type, msg->connect.extra_len,
        (const unsigned char *)msg->connect.path, length);
}

/* Macro typing only. No reply is actually sent by this module. */
int nbt_lookup_sdk_reply(resmgr_context_t *context, unsigned char *buffer,
                         unsigned length)
{
    _IO_SET_CONNECT_RET(context, _IO_CONNECT_RET_LINK);
    return _RESMGR_PTR(context, buffer, length);
}
