#include "dsi_message.h"
#include <string.h>

int dm_read(struct dm_cursor *c,void *out,size_t n,unsigned alignment)
{
    size_t aligned;
    if (!c) return -1;
    if (c->failed) return -1;
    if (!out || !c->bytes || !n || n>DM_BODY_CAP || c->size>DM_BODY_CAP
            || c->position>c->size || (alignment!=1 && alignment!=2 && alignment!=4)) {
        c->failed=1; return -1;
    }
    aligned=(c->position+alignment-1)&~((size_t)alignment-1);
    c->position=aligned;
    if (aligned>c->size || n>c->size-aligned) { c->failed=1; return -1; }
    memcpy(out,c->bytes+aligned,n); c->position+=n;
    return (int)n;
}
static uint32_t le32(const unsigned char *p)
{ return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24); }
static uint16_t le16(const unsigned char *p)
{ return (uint16_t)((unsigned)p[0]|((unsigned)p[1]<<8)); }
static int r32(struct dm_cursor *c,uint32_t *out)
{ unsigned char b[4]; if (dm_read(c,b,4,4)!=4) return -1; *out=le32(b); return 0; }
static int r16(struct dm_cursor *c,uint16_t *out)
{ unsigned char b[2]; if (dm_read(c,b,2,2)!=2) return -1; *out=le16(b); return 0; }
int dm_event_copy(const void *header,size_t bytes,struct dm_event *out)
{
    struct dm_event e;
    const unsigned char *p=header;
    if (!p || !out || bytes!=DM_HEADER_BYTES) return DM_MALFORMED;
    e.opaque_word0=le32(p); e.type=le32(p+4); e.id=le32(p+8); e.cookie=le32(p+12);
    *out=e; return DM_DECODED;
}
int dm_decode_message(const void *header,size_t nh,const void *body,size_t nb,struct dm_message *out)
{
    struct dm_message m;
    struct dm_cursor c;
    if (!out) return DM_MALFORMED;
    memset(&m,0,sizeof(m));
    if (dm_event_copy(header,nh,&m.event)!=DM_DECODED) return DM_MALFORMED;
    /* These selectors are from the cached upstream's reconstructed client,
     * not verified native MOSTServer schema. Header guard prohibits deployment. */
    if (m.event.id!=0x80000001u) return DM_IGNORE;
    if (m.event.type==0x201 || m.event.type==0x204 || m.event.type==0x205) return DM_REJECTED;
    if (m.event.type!=0x200) return DM_IGNORE;
    if (!body || nb<DM_PREFIX_BYTES || nb>DM_BODY_CAP) return DM_MALFORMED;
    c.bytes=body; c.size=nb; c.position=0; c.failed=0;
    if (r32(&c,&m.transport) || r32(&c,&m.kind)) return DM_MALFORMED;
    if (m.kind!=1 && m.kind!=2) return DM_IGNORE;
    if (r32(&c,&m.flags) || r16(&c,&m.target) || r16(&c,&m.source)
            || dm_read(&c,&m.fblock,1,1)!=1 || dm_read(&c,&m.instance,1,1)!=1
            || r16(&c,&m.function) || dm_read(&c,&m.operation,1,1)!=1
            || r32(&c,&m.message_client_word) || r32(&c,&m.length)) return DM_MALFORMED;
    m.key=(uint16_t)(((unsigned)m.fblock<<8)|m.instance);
    if (m.length>DM_PAYLOAD_CAP || m.length!=nb-c.position) return DM_MALFORMED;
    if (m.length && dm_read(&c,m.payload,m.length,1)!=(int)m.length) return DM_MALFORMED;
    *out=m; return DM_DECODED;
}
unsigned dm_route_issues(const struct dm_message *m,const struct dm_route *r)
{
    unsigned issues=0;
    if (!m || !r || r->target==r->source || r->operation>15 || r->reserved[0]
            || r->reserved[1] || r->reserved[2]) return DM_BAD_ROUTE;
    if (m->transport!=0) issues|=DM_TR;
    if (m->kind!=2) issues|=DM_KIND;
    if (m->flags!=0) issues|=DM_FLAGS;
    if (m->target!=r->target) issues|=DM_TARGET;
    if (m->source!=r->source) issues|=DM_SOURCE;
    if (m->key!=r->key) issues|=DM_KEY;
    if (m->function!=r->function) issues|=DM_FUNCTION;
    if (m->operation!=r->operation) issues|=DM_OPERATION;
    return issues;
}
