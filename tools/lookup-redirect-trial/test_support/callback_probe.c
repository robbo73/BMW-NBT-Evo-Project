/* Exercise actual callback and SDK wrapper against host-only fixture types. */
#define main nbt_trial_main_not_run
#include "../lookup_trial.c"
#undef main

dispatch_t *dispatch_create(void) { return NULL; }
int dispatch_destroy(dispatch_t *p) { (void)p; return 0; }
dispatch_context_t *dispatch_context_alloc(dispatch_t *p) { (void)p; return NULL; }
void dispatch_context_free(dispatch_context_t *p) { (void)p; }
dispatch_context_t *dispatch_block(dispatch_context_t *p) { (void)p; return NULL; }
int dispatch_handler(dispatch_context_t *p) { (void)p; return -1; }
int dispatch_timeout(dispatch_t *p, struct timespec *t) { (void)p; (void)t; return -1; }
void iofunc_attr_init(iofunc_attr_t *a, mode_t m, iofunc_attr_t *b, void *c)
{ (void)b; (void)c; a->mode = m; }
int resmgr_attach(dispatch_t *a, resmgr_attr_t *b, const char *c, int d, unsigned e,
    const resmgr_connect_funcs_t *f, const resmgr_io_funcs_t *g, iofunc_attr_t *h)
{ (void)a; (void)b; (void)c; (void)d; (void)e; (void)f; (void)g; (void)h; return -1; }
int resmgr_detach(dispatch_t *a, int b, unsigned c)
{ (void)a; (void)b; (void)c; return 0; }

int probe_callback(const char *backing, int variant, unsigned char *packet,
                     long long *values)
{
    struct { io_open_t message; unsigned char attached[32]; } frame;
    io_open_t *msg = &frame.message;
    resmgr_context_t c;
    struct stat info;
    int rc;
    memset(&frame, 0, sizeof(frame)); memset(&c, 0, sizeof(c));
    memset(&provider_identity, 0, sizeof(provider_identity));
    if (lstat(backing, &info)) return -999;
    provider_identity.file_dev = (uint64_t)info.st_dev;
    provider_identity.file_ino = (uint64_t)info.st_ino;
    if (snprintf(provider_paths.backing, sizeof(provider_paths.backing), "%s", backing) < 0)
        return -999;
    if (nbt_lookup_reply(123, reply, sizeof(reply), &reply_length)) return -999;
    accepted = refused = 0;
    c.msg = msg; c.msg_max_size = 2048;
    c.info.msglen = c.info.srcmsglen = 41;
    c.status = 17;
    msg->connect.type = _IO_CONNECT; msg->connect.subtype = _IO_CONNECT_OPEN;
    msg->connect.path_len = 1; msg->connect.ioflag = 1;
    switch (variant) {
    case 1: c.info.msglen = 40; break;
    case 2: c.info.srcmsglen = 40; break;
    case 3: c.msg_max_size = 40; break;
    case 4: c.info.msglen = -1; break;
    case 5: c.info.srcmsglen = -1; break;
    case 6: c.offset = 1; break;
    case 7: c.msg = NULL; break;
    case 8: msg->connect.type = 257; break;
    case 9: msg->connect.subtype = 6; break;
    case 10: msg->connect.ioflag = 3; break;
    case 11: msg->connect.path[0] = 'x'; break;
    case 12: msg->connect.eflag = 1; break;
    case 13: msg->connect.extra_len = 1; break;
    case 14: msg->connect.path_len = 65535; break;
    case 15: accepted = 32; break;
    case 16: provider_identity.file_ino++; break;
    case 17: c.msg_max_size = 0; break;
    case 18: msg->connect.subtype = 0; msg->connect.ioflag = 0; break;
    case 19: msg->connect.subtype = 1; msg->connect.ioflag = 0; break;
    case 20: c.info.srcmsglen = 0; break;
    case 21: c.info.srcmsglen = 2147483647; break;
    case 22:
        msg->connect.subtype = 1;
        c.info.msglen = c.info.srcmsglen = (int)sizeof(frame);
        memset(frame.attached, 0x5a, sizeof(frame.attached));
        break;
    case 23: msg->connect.ioflag = 0; break;
    }
    rc = redirect_open(&c, msg, NULL, NULL);
    values[0] = accepted; values[1] = refused;
    values[2] = (uint32_t)c.status; values[3] = c.iov[0].iov_len;
    values[4] = c.iov[0].iov_base == reply;
    memcpy(packet, reply, reply_length);
    return rc;
}
