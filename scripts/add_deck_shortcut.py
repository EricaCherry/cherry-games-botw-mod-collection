"""Safely add Savage Wind and Savage Wind Configuration to Steam's binary shortcuts.vdf on Steam Deck."""
import os
import shutil
import struct
import zlib

VDF_PATH = "/home/deck/.local/share/Steam/userdata/<YOUR_STEAM_USER_ID>/config/shortcuts.vdf"
BAK_PATH = VDF_PATH + ".bak_pre_savagewind"
GRID_DIR = "/home/deck/.local/share/Steam/userdata/<YOUR_STEAM_USER_ID>/config/grid"
ICON_SRC = "/home/deck/Applications/SavageWind/usr/bin/icon.png"
ICON_DST = "/home/deck/.local/share/savagewind/steam-icon.png"
SPLASH_SRC = "/home/deck/.local/share/savagewind/splash.png"


def parse_map(data: bytes, pos: int):
    items = []
    while pos < len(data):
        kind = data[pos]
        pos += 1
        if kind == 0x08:
            return items, pos
        end = data.index(0, pos)
        key = data[pos:end]
        pos = end + 1
        if kind == 0x00:
            val, pos = parse_map(data, pos)
            items.append((kind, key, val))
        elif kind == 0x01:
            vend = data.index(0, pos)
            val = data[pos:vend]
            pos = vend + 1
            items.append((kind, key, val))
        elif kind in (0x02, 0x03, 0x04, 0x06):
            items.append((kind, key, data[pos:pos + 4]))
            pos += 4
        elif kind in (0x07, 0x0A):
            items.append((kind, key, data[pos:pos + 8]))
            pos += 8
        else:
            raise ValueError(f"Unknown VDF type {kind:#x} at {pos}")
    return items, pos


def write_map(items, out: bytearray):
    for kind, key, val in items:
        out.append(kind)
        out.extend(key)
        out.append(0)
        if kind == 0x00:
            write_map(val, out)
            out.append(0x08)
        elif kind == 0x01:
            out.extend(val)
            out.append(0)
        else:
            out.extend(val)


def steam_shortcut_appid(exe: str, appname: str) -> int:
    crc = zlib.crc32((exe + appname).encode("utf-8")) & 0xFFFFFFFF
    return crc | 0x80000000


def make_entry(appname: str, exe: str, startdir: str, icon: str, launch_opts: str):
    appid = steam_shortcut_appid(exe, appname)
    return [
        (0x02, b"appid", struct.pack("<I", appid)),
        (0x01, b"AppName", appname.encode("utf-8")),
        (0x01, b"Exe", exe.encode("utf-8")),
        (0x01, b"StartDir", startdir.encode("utf-8")),
        (0x01, b"icon", icon.encode("utf-8")),
        (0x01, b"ShortcutPath", b""),
        (0x01, b"LaunchOptions", launch_opts.encode("utf-8")),
        (0x02, b"IsHidden", struct.pack("<I", 0)),
        (0x02, b"AllowDesktopConfig", struct.pack("<I", 1)),
        (0x02, b"AllowOverlay", struct.pack("<I", 1)),
        (0x02, b"OpenVR", struct.pack("<I", 0)),
        (0x02, b"Devkit", struct.pack("<I", 0)),
        (0x01, b"DevkitGameID", b""),
        (0x02, b"DevkitOverrideAppID", struct.pack("<I", 0)),
        (0x02, b"LastPlayTime", struct.pack("<I", 0)),
        (0x01, b"FlatpakAppID", b""),
        (0x00, b"tags", []),
    ], appid


def main():
    if os.path.exists(ICON_SRC):
        shutil.copy2(ICON_SRC, ICON_DST)
    raw = open(VDF_PATH, "rb").read()
    if not os.path.exists(BAK_PATH):
        shutil.copy2(VDF_PATH, BAK_PATH)

    root, end_pos = parse_map(raw, 0)
    assert len(root) >= 1 and root[0][1].lower() == b"shortcuts", "Unexpected shortcuts.vdf root"
    shortcuts = root[0][2]

    # Remove any prior Savage Wind entries so running twice is idempotent
    filtered = []
    for kind, key, val in shortcuts:
        if kind != 0x00:
            filtered.append((kind, key, val))
            continue
        name = ""
        for fk, fkey, fval in val:
            if fk == 0x01 and fkey.lower() == b"appname":
                name = fval.decode("utf-8", "replace")
                break
        if name in ("Savage Wind", "Savage Wind Configuration"):
            continue
        filtered.append((kind, key, val))

    exe = '"/home/deck/Applications/SavageWind/AppRun"'
    startdir = '"/home/deck/Applications/SavageWind/"'
    e_game, appid_game = make_entry("Savage Wind", exe, startdir, ICON_DST, "--game")
    e_cfg, appid_cfg = make_entry("Savage Wind Configuration", exe, startdir, ICON_DST, "--config")

    filtered.append((0x00, b"", e_game))
    filtered.append((0x00, b"", e_cfg))

    # Re-index sequentially "0", "1", ...
    reindexed = [(k, str(i).encode("ascii"), v) for i, (k, _, v) in enumerate(filtered)]
    root[0] = (0x00, root[0][1], reindexed)

    out = bytearray()
    write_map(root, out)
    out.append(0x08)

    # Round-trip verify before writing!
    check, _ = parse_map(bytes(out), 0)
    assert len(check[0][2]) == len(reindexed), "Round-trip count mismatch"

    tmp = VDF_PATH + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, VDF_PATH)

    # Copy Linkle splash as Gaming Mode hero & capsule artwork if grid dir exists
    os.makedirs(GRID_DIR, exist_ok=True)
    if os.path.exists(SPLASH_SRC):
        for suffix in (f"{appid_game}_hero.png", f"{appid_game}.png"):
            shutil.copy2(SPLASH_SRC, os.path.join(GRID_DIR, suffix))
    if os.path.exists(ICON_SRC):
        shutil.copy2(ICON_SRC, os.path.join(GRID_DIR, f"{appid_game}_logo.png"))

    print(f"Wrote {len(reindexed)} shortcuts to {VDF_PATH} ({len(out)} bytes)")
    print(f"  Savage Wind appid={appid_game} (0x{appid_game:08x}) -> {exe} --game")
    print(f"  Savage Wind Configuration appid={appid_cfg} (0x{appid_cfg:08x}) -> {exe} --config")


if __name__ == "__main__":
    main()
