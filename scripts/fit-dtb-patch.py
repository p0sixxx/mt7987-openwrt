#!/usr/bin/env python3
"""Patch the device tree embedded in an OpenWrt kernel FIT image.

Only the flat_dt sub-image is changed; the kernel sub-image and every other
image are copied byte for byte, so the kernel (and its vermagic) stays the
official one.  Hashes of the changed sub-image are recomputed.

  fit-dtb-patch.py patch IN OUT --delete /dt/path [--delete ...] [--require /dt/path ...]
  fit-dtb-patch.py info  IN [--dump-dtb FILE]
"""
import argparse
import hashlib
import sys
import zlib

import libfdt

Q = (libfdt.NOTFOUND,)


def subnodes(fdt, off):
    sub = fdt.first_subnode(off, quiet=Q)
    while sub >= 0:
        yield sub
        sub = fdt.next_subnode(sub, quiet=Q)


def prop(fdt, off, name):
    p = fdt.getprop(off, name, quiet=Q)
    return None if isinstance(p, int) else p


def image_names(fit):
    images = fit.path_offset("/images")
    return [fit.get_name(o) for o in subnodes(fit, images)]


def image_data(fit, name):
    off = fit.path_offset(f"/images/{name}")
    if prop(fit, off, "data") is None:
        sys.exit(f"/images/{name} uses external data (mkimage -E); not supported")
    return bytes(prop(fit, off, "data"))


def digest(algo, data):
    algo = algo.lower()
    if algo == "crc32":
        return (zlib.crc32(data) & 0xFFFFFFFF).to_bytes(4, "big")
    if algo in ("md5", "sha1", "sha256", "sha384", "sha512"):
        return hashlib.new(algo, data).digest()
    sys.exit(f"unsupported hash algo {algo!r}")


def check_hashes(fit):
    """Verify every hash node of every image; return {image: sha256 of data}."""
    out = {}
    for name in image_names(fit):
        data = image_data(fit, name)
        off = fit.path_offset(f"/images/{name}")
        for h in subnodes(fit, off):
            hname = fit.get_name(h)
            if not hname.startswith("hash"):
                continue
            algo = prop(fit, h, "algo").as_str()
            if bytes(prop(fit, h, "value")) != digest(algo, data):
                sys.exit(f"hash mismatch: /images/{name}/{hname} ({algo})")
        out[name] = hashlib.sha256(data).hexdigest()
    return out


def find_fdt_image(fit):
    names = []
    for name in image_names(fit):
        off = fit.path_offset(f"/images/{name}")
        t = prop(fit, off, "type")
        if t is not None and t.as_str() == "flat_dt":
            names.append(name)
    if len(names) != 1:
        sys.exit(f"expected exactly one flat_dt image, found {names}")
    return names[0]


def no_signatures(fit):
    def walk(off, path):
        for s in subnodes(fit, off):
            n = fit.get_name(s)
            if n.startswith("signature"):
                sys.exit(f"FIT is signed ({path}/{n}); refusing to patch")
            walk(s, f"{path}/{n}")
    walk(0, "")


def load(path):
    with open(path, "rb") as f:
        return libfdt.Fdt(bytearray(f.read()))


def cmd_info(a):
    fit = load(a.input)
    hashes = check_hashes(fit)
    fdt_name = find_fdt_image(fit)
    for name, h in hashes.items():
        print(f"{name}: sha256={h}" + ("  (device tree)" if name == fdt_name else ""))
    if a.dump_dtb:
        with open(a.dump_dtb, "wb") as f:
            f.write(image_data(fit, fdt_name))
    dtb = libfdt.Fdt(bytearray(image_data(fit, fdt_name)))
    for p in a.check or []:
        print(f"{p}: {'present' if dtb.path_offset(p, quiet=Q) >= 0 else 'absent'}")


def cmd_patch(a):
    fit = load(a.input)
    no_signatures(fit)
    before = check_hashes(fit)
    fdt_name = find_fdt_image(fit)

    dtb = libfdt.Fdt(bytearray(image_data(fit, fdt_name)))
    for p in a.delete:
        off = dtb.path_offset(p, quiet=Q)
        if off < 0:
            sys.exit(f"node to delete not found in device tree: {p}")
        dtb.del_node(off)
        print(f"deleted {p}")
    for p in a.require or []:
        if dtb.path_offset(p, quiet=Q) < 0:
            sys.exit(f"required node missing after patch: {p}")
        print(f"kept    {p}")
    dtb.pack()
    new = bytes(dtb.as_bytearray())

    fit.resize(fit.totalsize() + len(new) + 4096)
    fit.setprop(fit.path_offset(f"/images/{fdt_name}"), "data", new)
    img = fit.path_offset(f"/images/{fdt_name}")
    for h in [fit.get_name(o) for o in subnodes(fit, img)]:
        if not h.startswith("hash"):
            continue
        hoff = fit.path_offset(f"/images/{fdt_name}/{h}")
        algo = prop(fit, hoff, "algo").as_str()
        fit.setprop(hoff, "value", digest(algo, new))
    fit.pack()

    after = check_hashes(fit)
    for name in before:
        same = before[name] == after[name]
        if name != fdt_name and not same:
            sys.exit(f"BUG: image {name} changed")
        print(f"{name}: {'unchanged' if same else 'patched'}")
    with open(a.output, "wb") as f:
        f.write(fit.as_bytearray())
    print(f"written {a.output}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("patch")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--delete", action="append", required=True)
    p.add_argument("--require", action="append")
    p.set_defaults(func=cmd_patch)
    i = sp.add_parser("info")
    i.add_argument("input")
    i.add_argument("--dump-dtb")
    i.add_argument("--check", action="append")
    i.set_defaults(func=cmd_info)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
