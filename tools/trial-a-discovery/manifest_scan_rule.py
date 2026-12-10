#!/usr/bin/env python3
"""Linux model of HmiMain3D's rw/Plugins manifest selection (static reading only).

Mirrors the instructions recorded in docs/2026-12-08-discovery-scan-and-trial-plan.md
(addendum): per-root scan 0x2439860 descends only into children that stat as a
directory; per-folder listing 0x24395d4 keeps a name only when the first
strstr(".manifest") hit is the tail (strcmp == 0), stat succeeds (following
symlinks) and the entry is not a directory. The rw/Plugins root has filter
byte 0, so the folder name is not checked.

This is a model for offline tests. It does not run, load or emulate any BMW
binary, and it cannot prove native behaviour beyond the traced instructions
(directory order, '.'/'..' handling and later parsing are not modelled).
"""
import os
import stat

SUFFIX = '.manifest'


def suffix_matches(name):
    """strstr(name, ".manifest") then strcmp(hit, ".manifest") == 0."""
    hit = name.find(SUFFIX)
    return hit >= 0 and name[hit:] == SUFFIX


def manifests_in(folder):
    """Names the per-folder listing would hand to the loader, sorted for tests."""
    selected = []
    for name in os.listdir(folder):
        if not suffix_matches(name):
            continue
        try:
            mode = os.stat(os.path.join(folder, name)).st_mode  # follows symlinks
        except OSError:
            continue
        if stat.S_ISDIR(mode):
            continue
        selected.append(name)
    return sorted(selected)


def scan_root(root):
    """{child_folder: [manifest names]} for the filter-0 rw/Plugins root."""
    found = {}
    for child in os.listdir(root):
        path = os.path.join(root, child)
        try:
            mode = os.stat(path).st_mode
        except OSError:
            continue
        if not stat.S_ISDIR(mode):
            continue  # a *.manifest directly in the root is never seen
        names = manifests_in(path)
        if names:
            found[child] = names
    return dict(sorted(found.items()))
