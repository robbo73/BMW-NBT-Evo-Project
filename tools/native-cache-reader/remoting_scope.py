"""Read existing remoting RPM subscriptions through the scoped CDS registry."""
import hashlib
import struct

from nbt_native_cache import CacheGraph, pointer, require, u32
from rpm_property_locator import NAME, Snapshot, lower_bound


HANDLER_VTABLE = 0x6b0ab4
SESSION_VTABLE = 0x6b09e0
SESSION_PROVIDER_VTABLE = 0x69ccc0
MAX_PROVIDERS = 4
MAX_SESSIONS = 16
MAX_SUBSCRIPTIONS = 128

# Instruction bytes from the saved 1903 libhmiremoting.so (SHA-256 f5e0c7e7…).
FINGERPRINTS = (
    (0x2f1538, 48, 'd5c9e85e683fe0a886e703cc301888381cb492bef23cd277f0e4e89107d83a6e'),
    (0x19b8a4, 112, 'a3ceea31c8436ac2c0c9d631975a409444e9a1a02ac977f0a83d417a35bb3566'),
    (0x1981c8, 48, '5633034ab717ddc327fb0e0b06ada457bb26164b7bcd0924677151d7275e4dde'),
    (0x2f42a0, 8, '87cee59f804381f70c37b83f232f3073c340134342c9ddb723fc0bb0b04a2c80'),
)


def _sessions(graph, provider):
    end = provider + 0x3c
    _, root, left, right, count = struct.unpack('<5I', graph.read(end, 20))
    require(count <= MAX_SESSIONS, 'CDS session map outside audited bound')
    if not count:
        require((root, left, right) == (0, end, end), 'Empty CDS session map is malformed')
        return []
    require(root and left and right, 'CDS session map is missing root or extrema')

    pending = [(root, end, 0, 0xff000000)]
    visited = set()
    sessions = {}
    while pending:
        node, parent, low, high = pending.pop()
        pointer(node)
        require(node != end and node not in visited and len(visited) < count,
                'CDS session map cycle or count mismatch')
        visited.add(node)
        color, back, child_left, child_right, handler, client = struct.unpack(
            '<6I', graph.read(node, 24))
        require(color in (0, 1) and back == parent and low < handler < high,
                'Invalid CDS session tree node')
        sessions[pointer(handler)] = (node, pointer(client))
        if child_right:
            pending.append((child_right, node, handler, high))
        if child_left:
            pending.append((child_left, node, low, handler))
    require(len(visited) == count and sessions[min(sessions)][0] == left
            and sessions[max(sessions)][0] == right, 'CDS session tree count or extrema mismatch')
    return [(handler, client) for handler, (_, client) in sessions.items()]


def observe_remoting_scope(graph):
    snapshot = Snapshot(graph)
    checked = CacheGraph(snapshot, graph.bases, graph.layout)
    base = checked.bases['remoting']
    for offset, size, expected in FINGERPRINTS:
        require(hashlib.sha256(checked.read(base + offset, size)).hexdigest() == expected,
                'Remoting scope instruction fingerprint mismatch')

    providers = {}
    scopes = {}
    for scope, tls, provider in checked.scope_providers(checked.find_cache()):
        require(scope not in scopes, 'Duplicate CDS scope')
        scopes[scope] = {
            'scope_address': hex(scope),
            'remoting_session_count': 0,
            'rpm_subscription_count': 0,
        }
        providers.setdefault(provider, {}).setdefault(tls, []).append(scopes[scope])
    require(len(providers) <= MAX_PROVIDERS, 'More than four distinct CDS providers')

    for provider, by_tls in providers.items():
        checked.vtable(provider, base + checked.layout['provider_vtable'], 'data server')
        for handler, client in _sessions(checked, provider):
            if checked.word(handler) != base + HANDLER_VTABLE:
                continue
            session = pointer(handler - 0x18)
            checked.vtable(session, base + SESSION_VTABLE, 'remoting session')
            tls = pointer(checked.word(session + 0x148))
            require(tls in by_tls and len(by_tls[tls]) == 1,
                    'Remoting session TLS does not identify a unique scope for its provider')
            checked.vtable(client, base + SESSION_PROVIDER_VTABLE, 'per-session CDS provider')
            _, node, _ = lower_bound(checked, client, header_offset=0x5c,
                                     node_limit=MAX_SUBSCRIPTIONS)
            if node is not None:
                pointer(u32(checked.read(node + 0x14, 4)))
            scope = by_tls[tls][0]
            scope['remoting_session_count'] += 1
            scope['rpm_subscription_count'] += node is not None
    snapshot.verify()
    return {
        'property_name': NAME.decode('ascii'),
        'scopes': list(scopes.values()),
        'snapshot_consistency': 'best_effort_rechecked_not_atomic',
        'aaidrive_attribution_verified': False,
        'live_rpm_verified': False,
    }
