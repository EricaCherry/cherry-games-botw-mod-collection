# -*- coding: utf-8 -*-
"""
Polycule House Romance Expansion Mod Builder (Switch Atmosphere / SWMM+)
v2:
  - Leaves 100% of original NPC dialogue intact & expands existing vanilla choice boxes in-place
    (GeneralChoice2 -> GeneralChoice3, GeneralChoice3 -> GeneralChoice4, GeneralChoice4 -> "More topics..."
    submenu preserving every original option & Linkle_Dialogue_Fix_EN text).
  - For linear NPCs with 0 vanilla choice menus, plays her full original greeting first, then offers
    a crisp natural choice before closing.
  - Enforces <= 22 chars on EVERY choice button so Linkle's dialogue options NEVER overflow BotW's UI pills.
  - Registers all 15 quests in Pack/TitleBG.pack//Quest/QuestProduct.sbquestpack + QuestMsg/QL_Poly_*.msbt
    so real BotW Side Quest Started / Updated / Complete golden banners, chimes, Adventure Log entries,
    and yellow map markers fire automatically!
"""
import gc
import io
import os
import shutil
import struct
import textwrap
import zipfile
import zlib
import oead
import evfl
from evfl import Actor, ActorIdentifier, Container, EntryPoint, Event, EventFlow, Flowchart
from evfl.common import StringHolder, make_index, make_rindex
from evfl.event import ActionEvent, SwitchEvent, SubFlowEvent

from partners_data import (
    PARTNERS,
    PURAH_DIALOGUE,
    KASS_WALKIN_SPOT,
    house_local_to_world,
)

BASE_DIR = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind'
VAN_ROMFS = os.path.join(BASE_DIR, 'extracted', 'romfs')
VAN_AOC1 = os.path.join(BASE_DIR, 'extracted', 'aoc1')
LINKLE_FIX_ZIP = r'C:\Users\etert\AppData\Local\SWMM\mods\Linkle_Dialogue_Fix_EN.zip'
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE_ROOT = os.path.join(OUT_DIR, 'Polycule_House_Switch')
BASE_STAGE = os.path.join(STAGE_ROOT, '01007EF00011E000', 'romfs')
DLC_STAGE = os.path.join(STAGE_ROOT, '01007EF00011F001', 'romfs')
ZIP_OUT = os.path.join(OUT_DIR, 'Polycule_House_Switch.zip')

MAX_CHOICE_LEN = 22

# Valid vanilla QuestProduct Location keys
VALID_QUEST_LOC = {
    'Gerudo': 'Gerudo',
    'Eldin': 'DeathMountainHatago',
    'Akkala': 'TamourHatago',
    'Faron': 'FaronHatago001',
    'Kakariko': 'Kakariko',
    'Goron': 'Goron',
    'HyruleField': 'HyruleDepthHatago',
    'Zora': 'WhiteZora',
    'Rito': 'Rito',
    'Hateno': 'Hateno',
}

# Exact natural vanilla choice SwitchEvents to expand on each choice-having NPC
# (excludes Paya's Diary, Purah's Snap/Rune confirmation dialogs, etc.)
NATURAL_CHOICE_TARGETS = {
    'Npc_AncientDoctor': ['Event305', 'Event325', 'Event329', 'Event331', 'Event333', 'Event335', 'Event337', 'Event341', 'Event343', 'Event462', 'Event483'],
    'Npc_Kakariko002':   ['Event57', 'Event65', 'Event98', 'Event109', 'Event212', 'Event216'],
    'Npc_Road_011':      ['Event94', 'Event114'],
    'Npc_Goron018':      ['Event34', 'Event96', 'Event144', 'Event166', 'Event184'],
    'Npc_Zora037':       ['Event54'],
    'Npc_HighMountain012': ['Event5', 'Event59', 'Event61', 'Event74'],
    'Npc_HighMountain036': ['Event23', 'Event48'],
}

# Companion quest .sbeventpack files that bundle their own embedded copy of an NPC's .bfevfl!
# Patching ONLY <Npc>.sbeventpack is ignored whenever BotW dispatches via one of these quest packs!
COMPANION_EVENTPACKS = {
    'Npc_AncientDoctor':   ['Hateno_SheikPad_PowerUp', 'CarryingBlueFireEXMini'],
    'Npc_Goron018':        ['GoronMini_ImportGem'],
    'Npc_HighMountain012': ['RitoSongMystery'],
    'Npc_Kakariko002':     ['Find_Impa'],
    'Npc_Kakariko016':     ['Kakariko_Ch_004', 'StolenBook'],
}


def s32_crc32(name: str) -> oead.S32:
    u = zlib.crc32(name.encode('utf-8')) & 0xFFFFFFFF
    if u >= 0x80000000:
        u -= 0x100000000
    return oead.S32(u)


def u32_hash(seed: str) -> oead.U32:
    h = zlib.crc32(seed.encode('utf-8')) & 0x00FFFFFF
    return oead.U32(0xF8000000 | h)


# ==============================================================================
# MSBT Read / Edit / Write Helpers (exact BotW Switch LE UTF-16LE format)
# ==============================================================================
def _msbt_hash(label: str, num_buckets: int) -> int:
    h = 0
    for b in label.encode('ascii'):
        h = (h * 0x492 + b) & 0xFFFFFFFF
    return h % num_buckets


def parse_msbt(raw: bytes):
    assert raw[:8] == b'MsgStdBn', 'Not an MSBT file'
    pos = 0x20
    lbl_map = {}
    num_buckets = 101
    txt_chunks = []
    extra_sections = []
    while pos + 16 <= len(raw):
        magic = raw[pos:pos + 4]
        sz = struct.unpack_from('<I', raw, pos + 4)[0]
        body = raw[pos + 16:pos + 16 + sz]
        if magic == b'LBL1':
            num_buckets = struct.unpack_from('<I', body, 0)[0]
            for b in range(num_buckets):
                cnt, off = struct.unpack_from('<II', body, 4 + b * 8)
                p = off
                for _ in range(cnt):
                    sl = body[p]
                    nm = body[p + 1:p + 1 + sl].decode('ascii')
                    idx = struct.unpack_from('<I', body, p + 1 + sl)[0]
                    lbl_map[idx] = nm
                    p += 1 + sl + 4
        elif magic == b'TXT2':
            n = struct.unpack_from('<I', body, 0)[0]
            offs = struct.unpack_from(f'<{n}I', body, 4)
            for i in range(n):
                end = offs[i + 1] if i + 1 < n else len(body)
                txt_chunks.append(body[offs[i]:end])
        else:
            extra_sections.append((magic, body))
        pos = ((pos + 16 + sz + 15) // 16) * 16
    entries = [(lbl_map.get(i, f'__idx_{i}'), txt_chunks[i]) for i in range(len(txt_chunks))]
    return raw[:0x20], num_buckets, extra_sections, entries


def build_msbt(header: bytes, num_buckets: int, extra_sections, entries, default_atr_str: str = '') -> bytes:
    buckets = [[] for _ in range(num_buckets)]
    for idx, (label, _) in enumerate(entries):
        buckets[_msbt_hash(label, num_buckets)].append((label, idx))

    table_size = 4 + num_buckets * 8
    str_blob = bytearray()
    bucket_hdr = bytearray(struct.pack('<I', num_buckets))
    for b in range(num_buckets):
        off = table_size + len(str_blob)
        bucket_hdr += struct.pack('<II', len(buckets[b]), off)
        for label, idx in buckets[b]:
            lb = label.encode('ascii')
            str_blob.append(len(lb))
            str_blob += lb
            str_blob += struct.pack('<I', idx)
    lbl1_body = bytes(bucket_hdr) + bytes(str_blob)

    n = len(entries)
    off_table_size = 4 + n * 4
    txt_blob = bytearray()
    offs = []
    for _, raw_txt in entries:
        offs.append(off_table_size + len(txt_blob))
        txt_blob += raw_txt
    txt2_body = struct.pack('<I', n) + struct.pack(f'<{n}I', *offs) + bytes(txt_blob)

    sections = [(b'LBL1', lbl1_body)]
    for magic, body in extra_sections:
        if magic == b'ATR1':
            old_n, esz = struct.unpack_from('<II', body, 0)
            if esz == 0:
                body = struct.pack('<II', n, 0)
            elif esz == 4 and len(body) > 8 + old_n * 4:
                old_offs = struct.unpack_from(f'<{old_n}I', body, 8)
                atr_raws = []
                for o in old_offs:
                    k = o
                    while k + 2 <= len(body):
                        if body[k] == 0 and body[k + 1] == 0:
                            k += 2
                            break
                        k += 2
                    atr_raws.append(body[o:k])
                default_raw = default_atr_str.encode('utf-16-le') + b'\x00\x00'
                if len(atr_raws) < n:
                    atr_raws.extend([default_raw] * (n - len(atr_raws)))
                atr_raws = atr_raws[:n]
                atr_tbl_sz = 8 + n * 4
                atr_blob = bytearray()
                new_offs = []
                for ar in atr_raws:
                    new_offs.append(atr_tbl_sz + len(atr_blob))
                    atr_blob += ar
                body = struct.pack('<II', n, 4) + struct.pack(f'<{n}I', *new_offs) + bytes(atr_blob)
            else:
                old_arr = body[8:8 + old_n * esz]
                if n > old_n:
                    old_arr = old_arr + bytes((n - old_n) * esz)
                body = struct.pack('<II', n, esz) + old_arr[:n * esz]
        sections.append((magic, body))
    sections.append((b'TXT2', txt2_body))

    out = bytearray(header)
    struct.pack_into('<H', out, 0x0E, len(sections))
    for magic, body in sections:
        out += magic + struct.pack('<I', len(body)) + bytes(8) + body
        pad = (-len(body)) % 16
        if pad:
            out += bytes([0xAB] * pad)
    struct.pack_into('<I', out, 0x12, len(out))
    return bytes(out)


def make_empty_msbt_template(van_msg_sarc: oead.Sarc, sample_path: str = 'EventFlowMsg/Npc_OasisMilk_D.msbt', atr_esz: int = 4):
    raw = bytes(van_msg_sarc.get_file(sample_path).data)
    hdr, nb, extras, _ = parse_msbt(raw)
    clean_extras = []
    for m, b in extras:
        if m == b'ATR1':
            if atr_esz == 0:
                clean_extras.append((b'ATR1', struct.pack('<II', 0, 0)))
            else:
                clean_extras.append((b'ATR1', struct.pack('<II', 0, 4) + b'\x00\x00'))
        else:
            clean_extras.append((m, b))
    return hdr, nb, clean_extras


def load_linkle_msbt_map() -> dict:
    """Load Linkle_Dialogue_Fix_EN MSBT text from current merged SWMM overlay so expanded vanilla choice lines keep 'Linkle' intact!"""
    out = {}
    ov_usen = r'C:\Users\etert\AppData\Local\SWMM\overlay\Pack\Bootup_USen.pack'
    if not os.path.exists(ov_usen):
        return out
    try:
        us = oead.Sarc(open(ov_usen, 'rb').read())
        msg = oead.Sarc(oead.yaz0.decompress(us.get_file('Message/Msg_USen.product.ssarc').data))
        for f in msg.get_files():
            if f.name.startswith('EventFlowMsg/') and 'Npc_Poly_' not in f.name:
                _, _, _, entries = parse_msbt(bytes(f.data))
                out[f.name] = {lbl: raw for lbl, raw in entries if not lbl.startswith('Poly_')}
    except Exception as e:
        print(f'  [warn] Could not read overlay Bootup_USen.pack: {e}')
    return out


def wrap_botw_text(text: str, width: int = 44) -> str:
    lines = []
    for para in text.split('\n'):
        lines.extend(textwrap.wrap(para, width=width, break_long_words=False) or [''])
    return '\n'.join(lines)


def paginate_botw_text(text: str, max_lines: int = 3, width: int = 44):
    wrapped = wrap_botw_text(text, width=width).split('\n')
    return ['\n'.join(wrapped[i:i + max_lines]) for i in range(0, len(wrapped), max_lines)]


def encode_msbt_plain(text: str, sound2_hex: str = None) -> bytes:
    prefix = b''
    if sound2_hex:
        b = bytes.fromhex(sound2_hex)
        prefix = struct.pack('<HHHH', 0x000E, 3, 1, len(b)) + b
    return prefix + text.encode('utf-16-le') + b'\x00\x00'


def encode_msbt_with_choice(text: str, choice_ids, cancel_idx=None, sound2_hex: str = None) -> bytes:
    n = len(choice_ids)
    assert n in (2, 3, 4)
    tag_type = {2: 4, 3: 5, 4: 6}[n]
    if cancel_idx is None:
        cancel_idx = n - 1
    prefix = b''
    if sound2_hex:
        b = bytes.fromhex(sound2_hex)
        prefix = struct.pack('<HHHH', 0x000E, 3, 1, len(b)) + b
    payload = struct.pack(f'<{n}HBB', *choice_ids, 0, cancel_idx)
    tag = struct.pack('<HHHH', 0x000E, 1, tag_type, len(payload)) + payload
    return prefix + text.encode('utf-16-le') + tag + b'\x00\x00'


# Species-matched expressive BotW Sound2 voice tags (flustered_gasp, warm_giggle, blush_after)
SPECIES_VOICE_TAGS = {
    'Sheikah': ('0a2a', '0501', '0414'),
    'Gerudo':  ('0414', '0825', '0825'),
    'Hylian':  ('0402', '0700', '0700'),
    'Zora':    ('0901', '0010', '0010'),
    'Rito':    ('0413', '0109', '0109'),
}


def rewrite_choice_tag_in_raw(raw_entry: bytes, transform_fn):
    """
    Finds the Choice2/3/4 (group=1, type in 4,5,6) or simple ChoiceExclude (group=1, type=8, dlen=18)
    control tag inside raw MSBT UTF-16LE bytes,
    calls transform_fn(choice_ids, sel_idx, cancel_idx) -> (new_ids, new_sel, new_cancel),
    and returns (new_raw_entry, old_choice_ids) or (None, None) if no choice tag present.
    """
    k = 0
    while k + 2 <= len(raw_entry):
        u = struct.unpack_from('<H', raw_entry, k)[0]
        if u == 0:
            break
        if u == 0x000E and k + 8 <= len(raw_entry):
            g, t, dlen = struct.unpack_from('<HHH', raw_entry, k + 2)
            tag_end = k + 8 + dlen
            if g == 1 and t in (4, 5, 6) and tag_end <= len(raw_entry):
                cnt = t - 2
                old_ids = list(struct.unpack_from(f'<{cnt}H', raw_entry, k + 8))
                sel_idx, cancel_idx = struct.unpack_from('<BB', raw_entry, k + 8 + cnt * 2)
                new_ids, new_sel, new_cancel = transform_fn(old_ids, sel_idx, cancel_idx)
                new_n = len(new_ids)
                new_type = {2: 4, 3: 5, 4: 6}[new_n]
                new_payload = struct.pack(f'<{new_n}HBB', *new_ids, new_sel, new_cancel)
                new_tag = struct.pack('<HHHH', 0x000E, 1, new_type, len(new_payload)) + new_payload
                return raw_entry[:k] + new_tag + raw_entry[tag_end:], old_ids
            elif g == 1 and t == 8 and dlen == 18 and tag_end <= len(raw_entry):
                # ChoiceExclude with 4 entries of (u16 msg_id, u16 0) + (u8 sel, u8 cancel)
                pay = raw_entry[k + 8:tag_end]
                old_ids = []
                ok_simple = True
                for i in range(4):
                    mid, flen = struct.unpack_from('<HH', pay, i * 4)
                    if flen != 0:
                        ok_simple = False
                        break
                    old_ids.append(mid)
                if ok_simple:
                    sel_idx, cancel_idx = struct.unpack_from('<BB', pay, 16)
                    new_ids, new_sel, new_cancel = transform_fn(old_ids, sel_idx, cancel_idx)
                    new_n = len(new_ids)
                    new_type = {2: 4, 3: 5, 4: 6}[new_n]
                    new_payload = struct.pack(f'<{new_n}HBB', *new_ids, new_sel, new_cancel)
                    new_tag = struct.pack('<HHHH', 0x000E, 1, new_type, len(new_payload)) + new_payload
                    return raw_entry[:k] + new_tag + raw_entry[tag_end:], old_ids
            k = tag_end
        elif u == 0x000F:
            k += 6
        else:
            k += 2
    return None, None


def msbt_add_entries(raw_msbt: bytes, additions: dict) -> bytes:
    hdr, nb, extras, entries = parse_msbt(raw_msbt)
    idx_by_lbl = {lbl: i for i, (lbl, _) in enumerate(entries)}
    for lbl, val in additions.items():
        if lbl in idx_by_lbl:
            entries[idx_by_lbl[lbl]] = (lbl, val)
        else:
            idx_by_lbl[lbl] = len(entries)
            entries.append((lbl, val))
    return build_msbt(hdr, nb, extras, entries)


# ==============================================================================
# EventFlow Builder Helpers (evfl 1.3.0)
# ==============================================================================
class FlowBuilder:
    def __init__(self, flow: EventFlow, msg_file_name: str, msbt_additions: dict, prefix: str = 'PolyEv'):
        self.flow = flow
        self.fc = flow.flowchart
        self.msg_file_name = msg_file_name
        self.msbt = msbt_additions
        self.prefix = prefix
        self.ev_counter = 0
        self.choice_id_counter = 8000
        self.msg_counter = 0
        self.existing_ev_names = {e.name for e in self.fc.events}
        self._actors = {(a.identifier.name, a.identifier.sub_name): a for a in self.fc.actors}

    def ensure_actor(self, name: str, sub_name: str = '') -> Actor:
        key = (name, sub_name)
        if key not in self._actors:
            a = Actor()
            a.identifier = ActorIdentifier(name, sub_name)
            a.argument_name = ''
            a.argument_entry_point = make_index(None)
            # BotW requires standard actor spawn params (especially for Fader!) so EventMgr binds the actor!
            pc = Container()
            pc.data = {
                'CreateMode': 0, 'IsGrounding': False, 'IsWorld': False,
                'PosX': 0.0, 'PosY': 0.0, 'PosZ': 0.0,
                'RotX': 0.0, 'RotY': 0.0, 'RotZ': 0.0,
            }
            a.params = pc
            self.fc.actors.append(a)
            self._actors[key] = a
        return self._actors[key]

    def ensure_action(self, actor: Actor, action_name: str) -> StringHolder:
        for sh in actor.actions:
            if sh.v == action_name:
                return sh
        sh = StringHolder(action_name)
        actor.actions.append(sh)
        return sh

    def ensure_query(self, actor: Actor, query_name: str) -> StringHolder:
        for sh in actor.queries:
            if sh.v == query_name:
                return sh
        sh = StringHolder(query_name)
        actor.queries.append(sh)
        return sh

    def _new_ev_name(self, hint: str = '') -> str:
        while True:
            self.ev_counter += 1
            nm = f'{self.prefix}_{hint}_{self.ev_counter}' if hint else f'{self.prefix}_{self.ev_counter}'
            if nm not in self.existing_ev_names:
                self.existing_ev_names.add(nm)
                return nm

    def _new_msg_lbl(self, hint: str = 't') -> str:
        self.msg_counter += 1
        return f'Poly_{hint}_{self.msg_counter:03d}'

    def alloc_single_choice(self, text: str) -> int:
        assert len(text) <= MAX_CHOICE_LEN, f'Choice button too long ({len(text)} > {MAX_CHOICE_LEN}): {text!r}'
        cid = self.choice_id_counter
        self.choice_id_counter += 1
        self.msbt[f'{cid:04d}'] = encode_msbt_plain(text)
        return cid

    def alloc_choice_labels(self, texts):
        return [self.alloc_single_choice(t) for t in texts]

    def add_action(self, actor_name: str, action_name: str, params_dict: dict = None, nxt: Event = None, hint: str = 'act') -> Event:
        a = self.ensure_actor(actor_name)
        act = self.ensure_action(a, action_name)
        ev = Event()
        ev.name = self._new_ev_name(hint)
        data = ActionEvent()
        data.actor = make_rindex(a)
        data.actor_action = make_rindex(act)
        if params_dict is not None:
            c = Container()
            c.data = dict(params_dict)
            data.params = c
        data.nxt = make_index(nxt)
        ev.data = data
        self.fc.events.append(ev)
        return ev

    def add_switch(self, actor_name: str, query_name: str, cases: dict, params_dict: dict = None, hint: str = 'sw') -> Event:
        a = self.ensure_actor(actor_name)
        qry = self.ensure_query(a, query_name)
        ev = Event()
        ev.name = self._new_ev_name(hint)
        data = SwitchEvent()
        data.actor = make_rindex(a)
        data.actor_query = make_rindex(qry)
        if params_dict is not None:
            c = Container()
            c.data = dict(params_dict)
            data.params = c
        data.cases = {k: make_index(v) for k, v in cases.items()}
        ev.data = data
        self.fc.events.append(ev)
        return ev

    def add_subflow(self, res_name: str, ep_name: str, params_dict: dict = None, nxt: Event = None, hint: str = 'sub') -> Event:
        ev = Event()
        ev.name = self._new_ev_name(hint)
        data = SubFlowEvent()
        data.res_flowchart_name = res_name
        data.entry_point_name = ep_name
        if params_dict is not None:
            c = Container()
            c.data = dict(params_dict)
            data.params = c
        data.nxt = make_index(nxt)
        ev.data = data
        self.fc.events.append(ev)
        return ev

    def add_talk_pages(self, speaker: str, text: str, nxt: Event = None, close_last: bool = True,
                       choice_texts=None, choice_cancel_idx=None, hint: str = 'say', sound2_hex: str = None):
        pages = paginate_botw_text(text, max_lines=3, width=44)
        choice_ids = self.alloc_choice_labels(choice_texts) if choice_texts else None
        ev_list = []
        for idx, page in enumerate(pages):
            is_last = (idx == len(pages) - 1)
            lbl = self._new_msg_lbl(hint)
            s2 = sound2_hex if idx == 0 else None
            if is_last and choice_ids is not None:
                self.msbt[lbl] = encode_msbt_with_choice(page, choice_ids, cancel_idx=choice_cancel_idx, sound2_hex=s2)
                close_flag = False
            else:
                self.msbt[lbl] = encode_msbt_plain(page, sound2_hex=s2)
                close_flag = close_last if is_last else False
            ev = self.add_action(
                speaker, 'Demo_Talk',
                {
                    'IsWaitFinish': True, 'ASName': '',
                    'IsCloseMessageDialog': close_flag,
                    'IsBecomingSpeaker': True,
                    'IsOverWriteLabelActorName': False,
                    'MessageId': f'{self.msg_file_name}:{lbl}',
                },
                nxt=None, hint=hint,
            )
            ev_list.append(ev)
        for i in range(len(ev_list) - 1):
            ev_list[i].data.nxt = make_index(ev_list[i + 1])
        ev_list[-1].data.nxt = make_index(nxt)
        return ev_list[0], ev_list[-1]

    def add_choice_prompt(self, speaker: str, prompt_text: str, choice_texts, case_events: dict,
                          cancel_idx=None, hint: str = 'ch', sound2_hex: str = None) -> Event:
        n = len(choice_texts)
        qry = {2: 'GeneralChoice2', 3: 'GeneralChoice3', 4: 'GeneralChoice4'}[n]
        sw = self.add_switch('EventSystemActor', qry, case_events, params_dict=None, hint=hint + '_sw')
        first, _ = self.add_talk_pages(
            speaker, prompt_text, nxt=sw, close_last=False,
            choice_texts=choice_texts, choice_cancel_idx=cancel_idx, hint=hint, sound2_hex=sound2_hex
        )
        return first

    def add_check_flag(self, flag_name: str, on_true: Event, on_false: Event, hint: str = 'chk') -> Event:
        return self.add_switch('EventSystemActor', 'CheckFlag', {1: on_true, 0: on_false}, {'FlagName': flag_name}, hint=hint)

    def add_flag_on(self, flag_name: str, nxt: Event = None, hint: str = 'flon') -> Event:
        return self.add_action('EventSystemActor', 'Demo_FlagON', {'FlagName': flag_name, 'IsWaitFinish': True}, nxt=nxt, hint=hint)

    def add_has_item(self, item_name: str, count: int, on_yes: Event, on_no: Event, hint: str = 'has') -> Event:
        return self.add_switch('EventSystemActor', 'HasPorchItem', {1: on_yes, 0: on_no}, {'PorchItemName': item_name, 'Count': count}, hint=hint)

    def add_inc_item(self, item_name: str, delta: int, nxt: Event = None, hint: str = 'inc') -> Event:
        return self.add_action('EventSystemActor', 'Demo_IncreasePorchItem', {'PorchItemName': item_name, 'Value': delta, 'IsWaitFinish': True}, nxt=nxt, hint=hint)

    def add_give_cook_item(self, item_name: str, count: int = 1, nxt: Event = None, hint: str = 'gck') -> Event:
        return self.add_action(
            'EventSystemActor', 'Demo_GiveCookResultForNpc',
            {'IsWaitFinish': True, 'PorchItemName': item_name, 'Count': count, 'CookEffectType': 'AllOK'},
            nxt=nxt, hint=hint
        )

    def add_close_msg(self, nxt: Event = None, hint: str = 'cmsg') -> Event:
        return self.add_action('EventSystemActor', 'Demo_CloseMessageDialog', {'IsWaitFinish': True}, nxt=nxt, hint=hint)

    def add_fade_out(self, nxt: Event = None, hint: str = 'fout', frame: int = 2) -> Event:
        return self.add_action('Fader', 'Demo_FadeOut', {'IsWaitFinish': True, 'Frame': frame, 'Color': 1, 'DispMode': ''}, nxt=nxt, hint=hint)

    def add_fade_in(self, nxt: Event = None, hint: str = 'fin', frame: int = 2) -> Event:
        return self.add_action('Fader', 'Demo_FadeIn', {'IsWaitFinish': True, 'Frame': frame, 'Color': 1, 'DispMode': ''}, nxt=nxt, hint=hint)

    def add_wait(self, frames: int, nxt: Event = None, hint: str = 'wait') -> Event:
        return self.add_action('EventSystemActor', 'Demo_WaitFrame', {'Frame': frames, 'IsWaitFinish': True}, nxt=nxt, hint=hint)


# ==============================================================================
# Natural In-Place Choice Expansion + End-of-Greeting Hook
# ==============================================================================
def base_msbt_preserving_linkle(lbl: str, van_entries: dict, linkle_entries: dict):
    """Take Linkle text if present, but ALWAYS restore the original vanilla Choice tag so re-runs stay idempotent."""
    van_raw = van_entries.get(lbl)
    lnk_raw = linkle_entries.get(lbl)
    if not lnk_raw or not van_raw:
        return van_raw or lnk_raw
    # Extract original vanilla choice tag (if any) and splice it onto lnk_raw
    van_tag = None
    k = 0
    while k + 2 <= len(van_raw):
        u = struct.unpack_from('<H', van_raw, k)[0]
        if u == 0: break
        if u == 0x000E and k + 8 <= len(van_raw):
            g, t, dlen = struct.unpack_from('<HHH', van_raw, k + 2)
            if g == 1 and t in (4, 5, 6, 8):
                van_tag = van_raw[k:k + 8 + dlen]
                break
            k += 8 + dlen
        elif u == 0x000F: k += 6
        else: k += 2
    if van_tag is None:
        return lnk_raw
    # Replace whatever choice tag is in lnk_raw with the pristine vanilla choice tag
    k = 0
    while k + 2 <= len(lnk_raw):
        u = struct.unpack_from('<H', lnk_raw, k)[0]
        if u == 0: break
        if u == 0x000E and k + 8 <= len(lnk_raw):
            g, t, dlen = struct.unpack_from('<HHH', lnk_raw, k + 2)
            if g == 1 and t in (4, 5, 6, 8):
                return lnk_raw[:k] + van_tag + lnk_raw[k + 8 + dlen:]
            k += 8 + dlen
        elif u == 0x000F: k += 6
        else: k += 2
    return van_raw


def expand_vanilla_choices(flow: EventFlow, fb: FlowBuilder, npc: str,
                           van_entries: dict, linkle_entries: dict,
                           target_sw_names, new_btn_text: str, new_branch_ev: Event,
                           submenu_prompt: str = "What else is on your mind?",
                           more_btn_text: str = "More topics...",
                           msg_file_override: str = None):
    """
    Expands existing vanilla GeneralChoice2/3/4 menus IN-PLACE without touching the NPC's
    original greeting:
      - GeneralChoice2 -> GeneralChoice3 (inserts new_btn_text before the last option)
      - GeneralChoice3 -> GeneralChoice4 (inserts new_btn_text before the last option)
      - GeneralChoice4 with empty/excluded slot 0 (ChoiceExclude 0xFFFF, e.g. Purah Event462/483) ->
        inserts new_btn_text DIRECTLY into slot 0 at top level!
      - GeneralChoice4 with all 4 slots used -> turns slot 2 into more_btn_text -> 3-choice submenu with
        [new_btn_text, Original slot 2, 'Never mind.'] so ZERO vanilla options are lost and new option is first!
    Preserves Linkle_Dialogue_Fix_EN text on every modified MSBT label.
    """
    ev_by_name = {e.name: e for e in flow.flowchart.events}
    sys_actor = fb.ensure_actor('EventSystemActor')
    msg_ns = msg_file_override or f'EventFlowMsg/{npc}'
    new_btn_id = fb.alloc_single_choice(new_btn_text)
    more_btn_id = None
    nevermind_id = None

    expanded_count = 0
    patched_labels = set()
    for sw_name in target_sw_names:
        sw = ev_by_name.get(sw_name)
        if not sw or not isinstance(sw.data, SwitchEvent):
            continue
        qname = sw.data.actor_query.v.v if sw.data.actor_query and sw.data.actor_query.v else ''
        if qname not in ('GeneralChoice2', 'GeneralChoice3', 'GeneralChoice4'):
            continue

        # Find all Demo_Talk events that jump into this choice switch
        feeders = []
        for e in flow.flowchart.events:
            d = e.data
            if isinstance(d, ActionEvent) and d.nxt and d.nxt.v == sw:
                mid = d.params.data.get('MessageId', '') if d.params else ''
                if ':' in mid:
                    feeders.append((e, mid.split(':', 1)[1]))
        if not feeders:
            continue

        if qname == 'GeneralChoice2':
            # Upgrade 2 -> 3: [0=orig0, 1=NEW, 2=orig1]
            orig0 = sw.data.cases.get(0).v if 0 in sw.data.cases else None
            orig1 = sw.data.cases.get(1).v if 1 in sw.data.cases else None
            sw.data.actor_query = make_rindex(fb.ensure_query(sys_actor, 'GeneralChoice3'))
            sw.data.cases = {0: make_index(orig0), 1: make_index(new_branch_ev), 2: make_index(orig1)}

            for _, lbl in feeders:
                if lbl in patched_labels:
                    continue
                base_raw = base_msbt_preserving_linkle(lbl, van_entries, linkle_entries)
                if not base_raw:
                    continue
                upd, _ = rewrite_choice_tag_in_raw(
                    base_raw,
                    lambda ids, sel, canc: ([ids[0], new_btn_id, ids[1]], sel, 2)
                )
                if upd is not None:
                    fb.msbt[lbl] = upd
                    patched_labels.add(lbl)
            expanded_count += 1

        elif qname == 'GeneralChoice3':
            # Upgrade 3 -> 4: [0=orig0, 1=orig1, 2=NEW, 3=orig2]
            orig0 = sw.data.cases.get(0).v if 0 in sw.data.cases else None
            orig1 = sw.data.cases.get(1).v if 1 in sw.data.cases else None
            orig2 = sw.data.cases.get(2).v if 2 in sw.data.cases else None
            sw.data.actor_query = make_rindex(fb.ensure_query(sys_actor, 'GeneralChoice4'))
            sw.data.cases = {
                0: make_index(orig0), 1: make_index(orig1),
                2: make_index(new_branch_ev), 3: make_index(orig2)
            }

            for _, lbl in feeders:
                if lbl in patched_labels:
                    continue
                base_raw = base_msbt_preserving_linkle(lbl, van_entries, linkle_entries)
                if not base_raw:
                    continue
                upd, _ = rewrite_choice_tag_in_raw(
                    base_raw,
                    lambda ids, sel, canc: ([ids[0], ids[1], new_btn_id, ids[2]], sel, 3)
                )
                if upd is not None:
                    fb.msbt[lbl] = upd
                    patched_labels.add(lbl)
            expanded_count += 1

        elif qname == 'GeneralChoice4' and 0 not in sw.data.cases:
            # Slot 0 is excluded (0xFFFF in ChoiceExclude tag)! Fill slot 0 DIRECTLY at top level!
            patched_any = False
            for _, lbl in feeders:
                if lbl in patched_labels:
                    patched_any = True
                    continue
                base_raw = base_msbt_preserving_linkle(lbl, van_entries, linkle_entries)
                if not base_raw:
                    continue
                upd, old_ids = rewrite_choice_tag_in_raw(
                    base_raw,
                    lambda ids, sel, canc: ([new_btn_id, ids[1], ids[2], ids[3]], 0, canc)
                )
                if upd is not None and old_ids and len(old_ids) == 4 and old_ids[0] == 0xFFFF:
                    fb.msbt[lbl] = upd
                    patched_labels.add(lbl)
                    patched_any = True
            if patched_any:
                sw.data.cases[0] = make_index(new_branch_ev)
                expanded_count += 1

        elif qname == 'GeneralChoice4':
            # Already at BotW's 4-button max: replace slot 2 with more_btn_text -> 3-choice submenu
            # [0=NEW, 1=orig slot 2, 2="Never mind." -> orig slot 3]
            if more_btn_id is None:
                more_btn_id = fb.alloc_single_choice(more_btn_text)
                nevermind_id = fb.alloc_single_choice("Never mind.")
            orig2 = sw.data.cases.get(2).v if 2 in sw.data.cases else None
            orig3 = sw.data.cases.get(3).v if 3 in sw.data.cases else None

            # Extract the original slot-2 choice ID from the first feeder's MSBT tag
            orig2_cid = None
            for _, lbl in feeders:
                if lbl in patched_labels:
                    continue
                base_raw = base_msbt_preserving_linkle(lbl, van_entries, linkle_entries)
                if not base_raw:
                    continue
                upd, old_ids = rewrite_choice_tag_in_raw(
                    base_raw,
                    lambda ids, sel, canc: ([ids[0], ids[1], more_btn_id, ids[3]], sel, canc)
                )
                if upd is not None and old_ids and len(old_ids) == 4:
                    fb.msbt[lbl] = upd
                    patched_labels.add(lbl)
                    if orig2_cid is None:
                        orig2_cid = old_ids[2]

            if orig2_cid is None:
                continue

            sub_sw = fb.add_switch(
                'EventSystemActor', 'GeneralChoice3',
                {0: new_branch_ev, 1: orig2, 2: orig3},
                hint=f'more_{sw_name}'
            )
            sub_lbl = fb._new_msg_lbl(f'more_{sw_name}')
            fb.msbt[sub_lbl] = encode_msbt_with_choice(
                wrap_botw_text(submenu_prompt), [new_btn_id, orig2_cid, nevermind_id], cancel_idx=2
            )
            sub_talk = fb.add_action(
                npc, 'Demo_Talk',
                {
                    'IsWaitFinish': True, 'ASName': '',
                    'IsCloseMessageDialog': False,
                    'IsBecomingSpeaker': True,
                    'IsOverWriteLabelActorName': False,
                    'MessageId': f'{msg_ns}:{sub_lbl}',
                },
                nxt=sub_sw, hint=f'moret_{sw_name}'
            )
            sw.data.cases[2] = make_index(sub_talk)
            expanded_count += 1

    return expanded_count


def append_after_vanilla_talk(flow: EventFlow, fb: FlowBuilder, npc: str, hook_ev: Event):
    """
    For linear NPCs with 0 vanilla choice points: leaves her 100% original Talk greeting untouched,
    walks ONLY events reachable from the 'Talk' entry point, and chains terminal Demo_Talk events
    (whose nxt is None) directly into hook_ev!
    """
    talk_ep = next((ep for ep in flow.flowchart.entry_points if ep.name == 'Talk'), None)
    assert talk_ep is not None and talk_ep.main_event.v is not None

    # Collect all events reachable from Talk (ignoring Near / Terror / other entry points)
    visited = set()
    stack = [talk_ep.main_event.v]
    terminals = []
    while stack:
        ev = stack.pop()
        if ev is None or ev.name in visited:
            continue
        visited.add(ev.name)
        d = ev.data
        if isinstance(d, ActionEvent):
            act_name = d.actor_action.v.v if d.actor_action and d.actor_action.v else ''
            act_actor = d.actor.v.identifier.name if d.actor and d.actor.v else ''
            if d.nxt and d.nxt.v:
                stack.append(d.nxt.v)
            else:
                if act_name == 'Demo_Talk' and act_actor == npc:
                    terminals.append(ev)
        elif isinstance(d, SwitchEvent):
            for c in d.cases.values():
                if c and c.v:
                    stack.append(c.v)
        elif isinstance(d, SubFlowEvent):
            if d.nxt and d.nxt.v:
                stack.append(d.nxt.v)

    if terminals:
        for t in terminals:
            t.data.nxt = make_index(hook_ev)
        return len(terminals)

    # Fallback: if Talk only invokes a SubFlowEvent with no direct terminal Demo_Talk (e.g. Npc_Road_*
    # delegating to Road_Talk subflow!), chain after the terminal SubFlowEvent in Talk!
    sub_terms = []
    for nm in visited:
        ev = next(e for e in flow.flowchart.events if e.name == nm)
        if isinstance(ev.data, SubFlowEvent) and (not ev.data.nxt or ev.data.nxt.v is None):
            sub_terms.append(ev)
    for st in sub_terms:
        st.data.nxt = make_index(hook_ev)
    return len(sub_terms)


def rewrite_sbeventpack(src_path: str, flow_filename: str, flow: EventFlow, dst_path: str):
    raw = oead.yaz0.decompress(open(src_path, 'rb').read())
    sarc = oead.Sarc(raw)
    w = oead.SarcWriter.from_sarc(sarc)
    buf = io.BytesIO()
    flow.write(buf)
    w.files[f'EventFlow/{flow_filename}.bfevfl'] = buf.getvalue()
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    _, out_sarc = w.write()
    open(dst_path, 'wb').write(oead.yaz0.compress(out_sarc))


def create_clean_sbeventpack(template_path: str, new_flow_name: str, flow: EventFlow, dst_path: str):
    raw = oead.yaz0.decompress(open(template_path, 'rb').read())
    sarc = oead.Sarc(raw)
    w = oead.SarcWriter(endian=oead.Endianness.Little)
    for f in sarc.get_files():
        if f.name.startswith('EventFlow/Npc_'):
            continue
        w.files[f.name] = bytes(f.data)
    buf = io.BytesIO()
    flow.write(buf)
    w.files[f'EventFlow/{new_flow_name}.bfevfl'] = buf.getvalue()
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    _, out_sarc = w.write()
    open(dst_path, 'wb').write(oead.yaz0.compress(out_sarc))


# ==============================================================================
# 1. Purah (Npc_AncientDoctor) — Natural Choice Expansion (Zero Upfront Interrupt!)
# ==============================================================================
def build_purah(msg_files: dict, linkle_map: dict):
    npc = 'Npc_AncientDoctor'
    src_ev = os.path.join(VAN_ROMFS, 'Event', f'{npc}.sbeventpack')
    sarc = oead.Sarc(oead.yaz0.decompress(open(src_ev, 'rb').read()))
    flow = EventFlow()
    flow.read(bytes(sarc.get_file(f'EventFlow/{npc}.bfevfl').data))

    msbt_key = f'EventFlowMsg/{npc}.msbt'
    _, _, _, van_list = parse_msbt(msg_files[msbt_key])
    van_entries = dict(van_list)
    linkle_entries = linkle_map.get(msbt_key, {})

    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{npc}', msbt_add, prefix='PolyPurah')

    outro_ev, _ = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Outro'], nxt=None, close_last=True, hint='outro')
    tip_gerudo, tip_g_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Gerudo'], nxt=None, close_last=False, hint='tger')
    tip_sheikah, tip_s_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Sheikah'], nxt=None, close_last=False, hint='tshe')
    tip_hylian, tip_h_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Hylian'], nxt=None, close_last=False, hint='thyl')
    tip_zora, tip_z_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Zora'], nxt=None, close_last=False, hint='tzor')
    tip_rito, tip_r_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Rito'], nxt=None, close_last=False, hint='trit')

    menu2_sw = fb.add_switch(
        'EventSystemActor', 'GeneralChoice4',
        {0: tip_zora, 1: tip_rito, 2: outro_ev, 3: outro_ev},
        hint='m2sw'
    )
    menu2_ev, _ = fb.add_talk_pages(
        npc, PURAH_DIALOGUE['Poly_Purah_Menu2'], nxt=menu2_sw, close_last=False,
        choice_texts=[
            PURAH_DIALOGUE['Poly_Purah_Sp_Zora'],
            PURAH_DIALOGUE['Poly_Purah_Sp_Rito'],
            PURAH_DIALOGUE['Poly_Purah_Sp_Back'],
            PURAH_DIALOGUE['Poly_Purah_Sp_Done'],
        ],
        choice_cancel_idx=3, hint='m2'
    )
    menu1_ev = fb.add_choice_prompt(
        npc, PURAH_DIALOGUE['Poly_Purah_Menu1'],
        [
            PURAH_DIALOGUE['Poly_Purah_Sp_Gerudo'],
            PURAH_DIALOGUE['Poly_Purah_Sp_Sheikah'],
            PURAH_DIALOGUE['Poly_Purah_Sp_Hylian'],
            PURAH_DIALOGUE['Poly_Purah_Sp_More'],
        ],
        {0: tip_gerudo, 1: tip_sheikah, 2: tip_hylian, 3: menu2_ev},
        cancel_idx=3, hint='m1'
    )
    menu2_sw.data.cases[2] = make_index(menu1_ev)
    tip_g_end.data.nxt = make_index(menu1_ev)
    tip_s_end.data.nxt = make_index(menu1_ev)
    tip_h_end.data.nxt = make_index(menu1_ev)
    tip_z_end.data.nxt = make_index(menu2_ev)
    tip_r_end.data.nxt = make_index(menu2_ev)

    n_exp = expand_vanilla_choices(
        flow, fb, npc, van_entries, linkle_entries,
        NATURAL_CHOICE_TARGETS[npc],
        PURAH_DIALOGUE['Poly_Purah_Btn'],
        menu1_ev,
        submenu_prompt="Snap! What else did you want to ask me, Linkle?",
        more_btn_text="Dating & more...",
    )

    # Export a clean EntryPoint so CarryingBlueFireEXMini can also jump directly into Purah's dating advice!
    ep_dating = EntryPoint('PolyPurahDating')
    ep_dating.main_event = make_index(menu1_ev)
    flow.flowchart.entry_points.append(ep_dating)

    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{npc}.sbeventpack')
    rewrite_sbeventpack(src_ev, npc, flow, dst_ev)
    msg_files[msbt_key] = msbt_add_entries(msg_files[msbt_key], msbt_add)

    # Propagate patched Npc_AncientDoctor.bfevfl into Hateno_SheikPad_PowerUp & CarryingBlueFireEXMini
    # (BotW loads Purah's Talk through those quest packs until every rune upgrade is finished!)
    for comp in COMPANION_EVENTPACKS.get(npc, []):
        comp_src = os.path.join(VAN_ROMFS, 'Event', f'{comp}.sbeventpack')
        comp_dst = os.path.join(BASE_STAGE, 'Event', f'{comp}.sbeventpack')
        if comp == 'CarryingBlueFireEXMini':
            # Also hook Carry (Event57) & Camera (Event439) choices inside CarryingBlueFireEXMini.bfevfl!
            csarc = oead.Sarc(oead.yaz0.decompress(open(comp_src, 'rb').read()))
            cflow = EventFlow()
            cflow.read(bytes(csarc.get_file(f'EventFlow/{comp}.bfevfl').data))
            cmsbt_key = f'EventFlowMsg/{comp}.msbt'
            _, _, _, cvan_list = parse_msbt(msg_files[cmsbt_key])
            cvan_entries = dict(cvan_list)
            clinkle_entries = linkle_map.get(cmsbt_key, {})
            cmsbt_add = {}
            cfb = FlowBuilder(cflow, f'EventFlowMsg/{comp}', cmsbt_add, prefix='PolyPurahBF')
            sub_dating = cfb.add_subflow(npc, 'PolyPurahDating', nxt=None, hint='dating')
            c_exp = expand_vanilla_choices(
                cflow, cfb, npc, cvan_entries, clinkle_entries,
                ['Event57', 'Event439'],
                PURAH_DIALOGUE['Poly_Purah_Btn'],
                sub_dating,
                submenu_prompt="Snap! What else did you want to ask me, Linkle?",
                more_btn_text="Dating & more...",
                msg_file_override=f'EventFlowMsg/{comp}',
            )
            cw = oead.SarcWriter.from_sarc(csarc)
            cbuf = io.BytesIO()
            cflow.write(cbuf)
            cw.files[f'EventFlow/{comp}.bfevfl'] = cbuf.getvalue()
            pbuf = io.BytesIO()
            flow.write(pbuf)
            cw.files[f'EventFlow/{npc}.bfevfl'] = pbuf.getvalue()
            os.makedirs(os.path.dirname(comp_dst), exist_ok=True)
            _, cout_sarc = cw.write()
            open(comp_dst, 'wb').write(oead.yaz0.compress(cout_sarc))
            msg_files[cmsbt_key] = msbt_add_entries(msg_files[cmsbt_key], cmsbt_add)
            print(f'  [Purah] Patched {comp}.sbeventpack (embedded {npc}.bfevfl + {c_exp} early-quest menus)')
        else:
            rewrite_sbeventpack(comp_src, npc, flow, comp_dst)
            print(f'  [Purah] Propagated patched {npc}.bfevfl into {comp}.sbeventpack')
    print(f'  [Purah] Expanded {n_exp} natural choice menus in {npc}.sbeventpack (+{len(msbt_add)} MSBT)')


# ==============================================================================
# 2. Patch All 15 Vanilla NPCs — Natural Choice Expansion OR Post-Greeting Hook
# ==============================================================================
def build_vanilla_partner_hook(p: dict, msg_files: dict, linkle_map: dict):
    key = p['key']
    npc = p['orig_npc']
    flag_date = f'Poly_{key}_Date'
    flag_home = f'Poly_{key}_Home'

    src_ev = os.path.join(VAN_ROMFS, 'Event', f'{npc}.sbeventpack')
    sarc = oead.Sarc(oead.yaz0.decompress(open(src_ev, 'rb').read()))
    flow = EventFlow()
    flow.read(bytes(sarc.get_file(f'EventFlow/{npc}.bfevfl').data))

    msbt_key = f'EventFlowMsg/{npc}.msbt'
    _, _, _, van_list = parse_msbt(msg_files[msbt_key])
    van_entries = dict(van_list)
    linkle_entries = linkle_map.get(msbt_key, {})

    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{npc}', msbt_add, prefix=f'Poly{key}')
    intro = p['intro']

    # Build the 3-step charismatic dating tree (all choices <= 22 chars!)
    # Fire _Ready -> _Date -> _Activated so BotW's QuestMgr ALWAYS fires the golden Side Quest banner even on existing saves!
    fl_act_on = fb.add_flag_on(f'Poly_{key}_Activated', nxt=None, hint='acton')
    fl_date_on = fb.add_flag_on(flag_date, nxt=fl_act_on, hint='dateon')
    fl_rdy_on = fb.add_flag_on(f'Poly_{key}_Ready', nxt=fl_date_on, hint='rdyon')
    accept_ev, _ = fb.add_talk_pages(npc, intro['accept'], nxt=fl_rdy_on, close_last=True, hint='acc')
    fail3_ev, _ = fb.add_talk_pages(npc, intro['fail3'], nxt=None, close_last=True, hint='f3')
    q3_ev = fb.add_choice_prompt(
        npc, intro['q3'],
        [intro['c3_good'], intro['c3_bad']],
        {0: accept_ev, 1: fail3_ev},
        cancel_idx=1, hint='q3'
    )

    fail2_ev, _ = fb.add_talk_pages(npc, intro['fail2'], nxt=None, close_last=True, hint='f2')
    q2_ev = fb.add_choice_prompt(
        npc, intro['q2'],
        [intro['c2_good'], intro['c2_bad']],
        {0: q3_ev, 1: fail2_ev},
        cancel_idx=1, hint='q2'
    )

    fail1_ev, _ = fb.add_talk_pages(npc, intro['fail1'], nxt=None, close_last=True, hint='f1')
    q1_ev = fb.add_choice_prompt(
        npc, intro['hook'],
        [intro['c1_good'], intro['c1_bad']],
        {0: q2_ev, 1: fail1_ev},
        cancel_idx=1, hint='q1'
    )

    remind_ev, _ = fb.add_talk_pages(npc, intro['remind'], nxt=None, close_last=True, hint='rem')
    already_home_ev, _ = fb.add_talk_pages(
        npc, f"See you back at our house in Hateno Village, Linkle!",
        nxt=None, close_last=True, hint='ahom'
    )

    # Smart romance entry node: if already home -> sweet note; if dating -> remind; else -> 3-step flirt!
    chk_date = fb.add_check_flag(flag_date, on_true=remind_ev, on_false=q1_ev, hint='chkdate')
    romance_entry = fb.add_check_flag(flag_home, on_true=already_home_ev, on_false=chk_date, hint='chkhome')

    # Pick natural integration strategy!
    targets = NATURAL_CHOICE_TARGETS.get(npc)
    default_btn = "Flirt with Ramella!" if npc == 'Npc_Goron018' else f"Ask {p['name']} out?"
    btn = p.get('menu_btn') or default_btn
    if targets:
        n_exp = expand_vanilla_choices(
            flow, fb, npc, van_entries, linkle_entries,
            targets, btn, romance_entry,
            submenu_prompt="Um... was there something else you wanted to ask?"
        )
        # Also for Kyra (repeat talks) or if an NPC's MSBT choice tag wasn't inline (e.g. Dunma), hook end!
        if npc == 'Npc_Road_011' or n_exp == 0:
            post_new = fb.add_choice_prompt(
                npc, "Care to talk a little longer?",
                [btn, "See ya!"],
                {0: q1_ev, 1: None}, cancel_idx=1, hint='postn'
            )
            post_dat = fb.add_choice_prompt(
                npc, f"Heading to {p['spot_name']} soon?",
                ["About our date?", "See ya!"],
                {0: remind_ev, 1: None}, cancel_idx=1, hint='postd'
            )
            post_chk_d = fb.add_check_flag(flag_date, on_true=post_dat, on_false=post_new, hint='pckd')
            post_chk_h = fb.add_check_flag(flag_home, on_true=None, on_false=post_chk_d, hint='pckh')
            n_t = append_after_vanilla_talk(flow, fb, npc, post_chk_h)
            if n_exp == 0:
                print(f"  [{p['name']:8s}] Fallback post-greeting hook attached to {n_t} terminals in {npc}")
        print(f"  [{p['name']:8s}] Expanded {n_exp} natural choice menus in {npc}")
    else:
        # 0 vanilla choices -> play 100% original greeting FIRST, then offer natural short choice!
        post_new = fb.add_choice_prompt(
            npc, "Care to stay and chat a moment?",
            [btn, "See ya!"],
            {0: q1_ev, 1: None}, cancel_idx=1, hint='postn'
        )
        post_dat = fb.add_choice_prompt(
            npc, f"Heading to {p['spot_name']} soon?",
            ["About our date?", "See ya!"],
            {0: remind_ev, 1: None}, cancel_idx=1, hint='postd'
        )
        post_chk_d = fb.add_check_flag(flag_date, on_true=post_dat, on_false=post_new, hint='pckd')
        post_chk_h = fb.add_check_flag(flag_home, on_true=None, on_false=post_chk_d, hint='pckh')
        n_term = append_after_vanilla_talk(flow, fb, npc, post_chk_h)
        print(f"  [{p['name']:8s}] Appended natural post-greeting choice to {n_term} terminals in {npc}")

    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{npc}.sbeventpack')
    rewrite_sbeventpack(src_ev, npc, flow, dst_ev)
    for comp in COMPANION_EVENTPACKS.get(npc, []):
        comp_src = os.path.join(VAN_ROMFS, 'Event', f'{comp}.sbeventpack')
        comp_dst = os.path.join(BASE_STAGE, 'Event', f'{comp}.sbeventpack')
        rewrite_sbeventpack(comp_src, npc, flow, comp_dst)
    msg_files[msbt_key] = msbt_add_entries(msg_files[msbt_key], msbt_add)


# ==============================================================================
# 3. Cloned ActorPacks (Npc_Poly_<Key> & Npc_Poly_Kass)
# ==============================================================================
def make_stationary_baischedule(wait_as: str = 'Wait') -> bytes:
    node = oead.byml.Hash({
        'AIName': 'Action1', 'CanBeAwaken': True, 'Emotion': 'Normal', 'EndTime': oead.S32(24),
        'IsAlignmentWaitPosition': False, 'IsEnableMoveNext': True,
        'IsInheritWaitASToTalk': False, 'IsRainAlignmentWaitPosition': False,
        'IsRainInheritWaitASToTalk': False, 'MeetingASName': 'Meeting',
        'MeetingReactionType': oead.S32(1), 'MoveEquipment': 'Invisible',
        'MoveGreetingType': 'NotAndNot', 'MovePosture': oead.S32(0),
        'MoveReactionType': oead.S32(0), 'MoveTalkTurn': oead.S32(2),
        'MoveToAnchorASName': 'Walk', 'MoveToAnchorRainASName': 'Run_Rain',
        'RainEmotion': 'Normal', 'ReactionToApproach': 'None',
        'ReactionToApproachDist': oead.S32(5), 'ReactionToApproachRain': 'None',
        'ReactionToApproachTurnASName': 'Turn', 'ReactionToApproachWaitASName': 'Wait',
        'ReturnActionRainTimeAfterTalk': oead.S32(-1), 'ReturnActionTimeAfterTalk': oead.S32(-1),
        'ReturnMoveTimeAfterTalk': oead.S32(60), 'SleepOnBed': False, 'StartTime': oead.S32(0),
        'WaitAnchorASName': wait_as, 'WaitAnchorRainASName': wait_as,
        'WaitEquipment': 'Invisible', 'WaitForScheduleMoveASName': 'Wait',
        'WaitGreetingType': 'NotAndNot', 'WaitPosture': oead.S32(0),
        'WaitRainEquipment': 'Invisible', 'WaitRainPosture': oead.S32(0),
        'WaitRainReactionType': oead.S32(0), 'WaitRainTalkTurn': oead.S32(2),
        'WaitReactionType': oead.S32(0), 'WaitTalkTurn': oead.S32(2),
    })
    trigger_events = oead.byml.Array([
        oead.byml.Hash({
            'EvflEntry': 'Talk',
            'IsPauseOtherActors': True,
            'Trigger': 'Talk',
        })
    ])
    doc = oead.byml.Hash({
        'DefaultTimeline': oead.byml.Hash({
            'Nodes': oead.byml.Array([node]),
            'TriggerEvents': trigger_events,
        }),
        'DisplayDistanceMode': 'Auto',
    })
    return oead.byml.to_binary(doc, big_endian=False, version=2)


def clone_actor_pack(orig_npc: str, new_npc: str, npc_baiprog_bytes: bytes, wait_as: str = 'Wait'):
    src_path = os.path.join(VAN_ROMFS, 'Actor', 'Pack', f'{orig_npc}.sbactorpack')
    src_sarc = oead.Sarc(oead.yaz0.decompress(open(src_path, 'rb').read()))
    w = oead.SarcWriter(endian=oead.Endianness.Little)
    has_npc_baiprog = False
    for f in src_sarc.get_files():
        if f.name == f'Actor/ActorLink/{orig_npc}.bxml':
            pio = oead.aamp.ParameterIO.from_binary(bytes(f.data))
            lt = pio.objects['LinkTarget']
            lt.params['AIScheduleUser'] = oead.aamp.Parameter(new_npc)
            lt.params['AIProgramUser'] = oead.aamp.Parameter('Npc')
            if 'EventUser' in lt.params:
                lt.params['EventUser'] = oead.aamp.Parameter('Dummy')
            w.files[f'Actor/ActorLink/{new_npc}.bxml'] = pio.to_binary()
        elif f.name.startswith('Actor/AISchedule/'):
            continue
        elif f.name == 'Actor/AIProgram/Npc.baiprog':
            has_npc_baiprog = True
            w.files[f.name] = bytes(f.data)
        elif f.name.startswith('Actor/AIProgram/'):
            continue
        else:
            w.files[f.name] = bytes(f.data)
    if not has_npc_baiprog:
        w.files['Actor/AIProgram/Npc.baiprog'] = npc_baiprog_bytes
    w.files[f'Actor/AISchedule/{new_npc}.baischedule'] = make_stationary_baischedule(wait_as=wait_as)
    dst_path = os.path.join(BASE_STAGE, 'Actor', 'Pack', f'{new_npc}.sbactorpack')
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    _, out_sarc = w.write()
    open(dst_path, 'wb').write(oead.yaz0.compress(out_sarc))


# ==============================================================================
# 4. Dedicated Date + Polycule House EventFlow for Npc_Poly_<Key> & Kass
# ==============================================================================
def build_poly_partner_eventflow(p: dict, msbt_hdr, msbt_nb, msbt_extras, msg_files: dict):
    key = p['key']
    actor_name = f'Npc_Poly_{key}'
    flag_dish = f'Poly_{key}_DishShown'
    flag_shared = f'Poly_{key}_DishShared'
    flag_home = f'Poly_{key}_Home'

    flow = EventFlow()
    flow.name = actor_name
    flow.flowchart = Flowchart()
    flow.flowchart.name = actor_name

    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{actor_name}', msbt_add, prefix=f'P{key}')
    fb.ensure_actor(actor_name)
    fb.ensure_actor('EventSystemActor')
    fb.ensure_actor('Fader')

    # House mode (Poly_<Key>_Home == True):
    #   - If ANY other partner also lives at Linkle's house (2+ girls) -> Polycule House lines (home_lines)
    #   - If NO other partner lives at Linkle's house yet (ONLY 1 girl!) -> Solo "just the two of us" lines (solo_home_lines)
    m_txt, a_txt, e_txt = p['home_lines']
    m_ev, _ = fb.add_talk_pages(actor_name, m_txt, nxt=None, close_last=True, hint='hm')
    a_ev, _ = fb.add_talk_pages(actor_name, a_txt, nxt=None, close_last=True, hint='ha')
    e_ev, _ = fb.add_talk_pages(actor_name, e_txt, nxt=None, close_last=True, hint='he')
    poly_home_time_sw = fb.add_switch(
        'EventSystemActor', 'CheckTimeType',
        {0: m_ev, 1: m_ev, 2: a_ev, 3: a_ev, 4: a_ev, 5: e_ev, 6: e_ev, 7: e_ev},
        hint='htime'
    )

    sm_txt, sa_txt, se_txt = p.get('solo_home_lines') or p['home_lines']
    sm_ev, _ = fb.add_talk_pages(actor_name, sm_txt, nxt=None, close_last=True, hint='shm')
    sa_ev, _ = fb.add_talk_pages(actor_name, sa_txt, nxt=None, close_last=True, hint='sha')
    se_ev, _ = fb.add_talk_pages(actor_name, se_txt, nxt=None, close_last=True, hint='she')
    solo_home_time_sw = fb.add_switch(
        'EventSystemActor', 'CheckTimeType',
        {0: sm_ev, 1: sm_ev, 2: sa_ev, 3: sa_ev, 4: sa_ev, 5: se_ev, 6: se_ev, 7: se_ev},
        hint='shtime'
    )

    # Chain CheckFlag over the other 14 partners: first True -> polycule lines; all False -> solo lines!
    home_entry = solo_home_time_sw
    for other_p in reversed(PARTNERS):
        if other_p['key'] == key:
            continue
        home_entry = fb.add_check_flag(
            f"Poly_{other_p['key']}_Home",
            on_true=poly_home_time_sw,
            on_false=home_entry,
            hint=f"oth_{other_p['key'][:4]}"
        )

    # Date mode (Poly_<Key>_Home == False)
    dl = p['date_lines']
    fin_ev = fb.add_fade_in(nxt=None, hint='fin')
    wait_ev = fb.add_wait(30, nxt=fin_ev, hint='wt')
    qfin_on_ev = fb.add_flag_on(f'Poly_{key}_Finish', nxt=wait_ev, hint='qfon')
    home_on_ev = fb.add_flag_on(flag_home, nxt=qfin_on_ev, hint='hon')
    fout_ev = fb.add_fade_out(nxt=home_on_ev, hint='fout')

    if 'kass_divorce' in p:
        kd = p['kass_divorce']
        kass_actor = 'Npc_Poly_Kass'
        fb.ensure_actor(kass_actor)
        a3_ev, _ = fb.add_talk_pages(actor_name, kd['amali_3'], nxt=fout_ev, close_last=True, hint='ka3')
        k4_ev, _ = fb.add_talk_pages(kass_actor, kd['kass_4'], nxt=a3_ev, close_last=False, hint='kk4')
        k3_ev, _ = fb.add_talk_pages(kass_actor, kd['kass_3'], nxt=k4_ev, close_last=False, hint='kk3')
        a2_ev, _ = fb.add_talk_pages(actor_name, kd['amali_2'], nxt=k3_ev, close_last=False, hint='ka2')
        k2_ev, _ = fb.add_talk_pages(kass_actor, kd['kass_2'], nxt=a2_ev, close_last=False, hint='kk2')
        a1_ev, _ = fb.add_talk_pages(actor_name, kd['amali_1'], nxt=k2_ev, close_last=False, hint='ka1')
        k1_ev, _ = fb.add_talk_pages(kass_actor, kd['kass_1'], nxt=a1_ev, close_last=False, hint='kk1')
        confess_ev, _ = fb.add_talk_pages(actor_name, dl['confess'], nxt=k1_ev, close_last=False, hint='conf')
    else:
        confess_ev, _ = fb.add_talk_pages(actor_name, dl['confess'], nxt=fout_ev, close_last=True, hint='conf')

    decline_gem_ev, _ = fb.add_talk_pages(
        actor_name, "Take your time, love—I'll be right here enjoying the view with you!",
        nxt=None, close_last=True, hint='decg'
    )
    need_gem_ev, _ = fb.add_talk_pages(actor_name, dl['need_gem'], nxt=None, close_last=True, hint='ngem')

    take_primary = fb.add_inc_item(p['gem_actor'], -1, nxt=confess_ev, hint='tgem')
    gem_btn = p.get('gift_btn') or f"Gift {p['gem_name']}!"
    offer_primary = fb.add_choice_prompt(
        actor_name, dl['offer_gem'],
        [gem_btn, "Not just yet."],
        {0: take_primary, 1: decline_gem_ev},
        cancel_idx=1, hint='ogem'
    )

    if p.get('gem_alt_actor'):
        take_alt = fb.add_inc_item(p['gem_alt_actor'], -1, nxt=confess_ev, hint='talt')
        offer_alt = fb.add_choice_prompt(
            actor_name, dl['offer_gem'],
            [f"Gift {p['gem_alt_name']}!", "Not just yet."],
            {0: take_alt, 1: decline_gem_ev},
            cancel_idx=1, hint='oalt'
        )
        chk_alt = fb.add_has_item(p['gem_alt_actor'], 1, on_yes=offer_alt, on_no=need_gem_ev, hint='halt')
        chk_gem = fb.add_has_item(p['gem_actor'], 1, on_yes=offer_primary, on_no=chk_alt, hint='hgem')
    else:
        chk_gem = fb.add_has_item(p['gem_actor'], 1, on_yes=offer_primary, on_no=need_gem_ev, hint='hgem')

    # --- DATE MENU MODE (Poly_<Key>_Home == False) ---
    # Interactive A/B/C date hub:
    #   A. "A snack!"       -> checks 3D dish shown -> swoon / hold-it / subtle craving hint
    #   B. "A gift!"        -> requires snack first -> checks gemstone -> confession (+ Kass divorce!) -> move in
    #   C. "Come closer..." -> ONLY when Linkle is stripped to base outfit (CheckPlayerState 0 == 1)!
    #                          Blushes -> FadeOut -> real character voice clips in the dark -> FadeIn -> blush aftermath!
    #   D. "Enjoy the view."
    v_gasp, v_giggle, v_after = SPECIES_VOICE_TAGS.get(p['species'], ('0414', '0700', '0700'))

    # Branch A: "A snack!"
    #   - Already shared (DishShared == True) -> warm post-meal glow (never eats a 2nd dish!)
    #   - Dish held out in front of her (DishShown == True, DishShared == False) ->
    #       Swoon -> CloseMsg -> FadeOut -> delete cooked dish from pouch (Demo_GiveCookResultForNpc)
    #       -> set DishShared -> cozy shared-meal voice line in the dark -> FadeIn -> post-meal glow!
    #   - Not shown yet -> if dish in pouch -> ask Linkle to hold it out; else -> subtle craving hint
    snack_after_ev, _ = fb.add_talk_pages(
        actor_name,
        dl.get('snack_after') or f"Thank you for sharing that {p['dish_name']} with me, Linkle! My heart is so full!",
        nxt=None, close_last=True, hint='shaf', sound2_hex=v_after
    )
    sh_fin = fb.add_fade_in(nxt=snack_after_ev, hint='shfin', frame=2)
    sh_w2 = fb.add_wait(25, nxt=sh_fin, hint='shw2')
    sh_fade_talk, _ = fb.add_talk_pages(
        actor_name,
        dl.get('snack_fade') or "...Mmm!! That was delicious, Linkle... ♥",
        nxt=sh_w2, close_last=True, hint='shfd', sound2_hex=v_giggle
    )
    sh_flag = fb.add_flag_on(flag_shared, nxt=sh_fade_talk, hint='shfl')
    sh_del = fb.add_give_cook_item(p['dish_actor'], count=1, nxt=sh_flag, hint='shdel')
    sh_chk_pouch = fb.add_has_item(p['dish_actor'], 1, on_yes=sh_del, on_no=sh_flag, hint='shhp')
    sh_w1 = fb.add_wait(20, nxt=sh_chk_pouch, hint='shw1')
    sh_fout = fb.add_fade_out(nxt=sh_w1, hint='shfout', frame=2)
    sh_cls = fb.add_close_msg(nxt=sh_fout, hint='shcls')
    swoon_ev, _ = fb.add_talk_pages(actor_name, dl['swoon'], nxt=sh_cls, close_last=True, hint='swn', sound2_hex=v_giggle)

    hold_it_ev, _ = fb.add_talk_pages(actor_name, dl['hold_it'], nxt=None, close_last=True, hint='hld', sound2_hex=v_gasp)
    greet_ev, _ = fb.add_talk_pages(actor_name, dl['greet'], nxt=None, close_last=True, hint='grt')
    chk_pouch_dish = fb.add_has_item(p['dish_actor'], 1, on_yes=hold_it_ev, on_no=greet_ev, hint='hdsh')
    chk_dish_shown = fb.add_check_flag(flag_dish, on_true=swoon_ev, on_false=chk_pouch_dish, hint='cdsh')
    snack_branch = fb.add_check_flag(flag_shared, on_true=snack_after_ev, on_false=chk_dish_shown, hint='cshr')

    # Branch B: "A gift!" (requires sharing the snack first -> then gemstone check -> confession & move-in!)
    snack_first_ev, _ = fb.add_talk_pages(
        actor_name,
        dl.get('snack_need_first') or "Ooh, a gift? Let's share a warm snack first—I'd love to taste what you cooked!",
        nxt=None, close_last=True, hint='snkf'
    )
    gift_branch = fb.add_check_flag(flag_shared, on_true=chk_gem, on_false=snack_first_ev, hint='cgft')

    # Branch View: "Enjoy the view."
    view_ev, _ = fb.add_talk_pages(
        actor_name,
        dl.get('view_line') or f"Just taking in the view at {p['spot_name']} with you feels wonderful, Linkle!",
        nxt=None, close_last=True, hint='view'
    )

    # Branch C (Stripped outfit!): Fade to black -> character voice clips -> Fade back in -> blush aftermath!
    nk_after_ev, _ = fb.add_talk_pages(
        actor_name,
        dl.get('naked_after') or "*blushes furiously* ...M-my heart is still racing, Linkle!!",
        nxt=None, close_last=True, hint='nkaft', sound2_hex=v_after
    )
    nk_fin_ev = fb.add_fade_in(nxt=nk_after_ev, hint='nkfin')
    nk_w3 = fb.add_wait(30, nxt=nk_fin_ev, hint='nkw3')
    nk_f2_ev, _ = fb.add_talk_pages(
        actor_name,
        dl.get('naked_fade_2') or "...♥ ...Linkle...",
        nxt=nk_w3, close_last=True, hint='nkf2', sound2_hex=v_giggle
    )
    nk_w2 = fb.add_wait(25, nxt=nk_f2_ev, hint='nkw2')
    nk_f1_ev, _ = fb.add_talk_pages(
        actor_name,
        dl.get('naked_fade_1') or "...Oh!! Linkle...!!",
        nxt=nk_w2, close_last=True, hint='nkf1', sound2_hex=v_gasp
    )
    nk_w1 = fb.add_wait(25, nxt=nk_f1_ev, hint='nkw1')
    nk_fout = fb.add_fade_out(nxt=nk_w1, hint='nkfout', frame=2)
    naked_scene_ev = fb.add_close_msg(nxt=nk_fout, hint='nkcls')

    # Clothed Date Menu (3 options)
    menu_clothed = fb.add_choice_prompt(
        actor_name,
        dl.get('menu_greet') or "Oh, Linkle! I'm so glad you came! Finally we're alone... What should we do?!",
        ["A snack!", "A gift!", "Enjoy the view."],
        {0: snack_branch, 1: gift_branch, 2: view_ev},
        cancel_idx=2, hint='dmenu'
    )

    # Stripped Date Menu (4 options — reacts with blush + voice clip, unlocks "Come closer..."!)
    menu_naked = fb.add_choice_prompt(
        actor_name,
        dl.get('naked_react') or "...L-Linkle... y-you're...!! *blushes bright red*",
        ["A snack!", "A gift!", "Come closer...", "Enjoy the view."],
        {0: snack_branch, 1: gift_branch, 2: naked_scene_ev, 3: view_ev},
        cancel_idx=3, hint='nmenu', sound2_hex=v_gasp
    )

    chk_naked = fb.add_switch(
        'EventSystemActor', 'CheckPlayerState',
        {1: menu_naked, 0: menu_clothed},
        {'PlayerState': 0},
        hint='chknk'
    )
    chk_home = fb.add_check_flag(flag_home, on_true=home_entry, on_false=chk_naked, hint='chom')

    init_ev = fb.add_subflow(
        'InitTalk', 'InitTalk',
        {'Arg_Turn': 0, 'Arg_Greeting': 'FollowAISchedule'},
        nxt=chk_home, hint='init'
    )
    ep = EntryPoint('Talk')
    ep.main_event = make_index(init_ev)
    flow.flowchart.entry_points.append(ep)

    template_ev = os.path.join(VAN_ROMFS, 'Event', 'Npc_OasisMilk_D.sbeventpack')
    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{actor_name}.sbeventpack')
    create_clean_sbeventpack(template_ev, actor_name, flow, dst_ev)
    msg_files[f'EventFlowMsg/{actor_name}.msbt'] = build_msbt(msbt_hdr, msbt_nb, msbt_extras, list(msbt_add.items()))


def build_kass_eventflow(msbt_hdr, msbt_nb, msbt_extras, msg_files: dict):
    actor_name = 'Npc_Poly_Kass'
    flow = EventFlow()
    flow.name = actor_name
    flow.flowchart = Flowchart()
    flow.flowchart.name = actor_name
    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{actor_name}', msbt_add, prefix='PKass')
    fb.ensure_actor(actor_name)
    fb.ensure_actor('EventSystemActor')

    say_ev, _ = fb.add_talk_pages(
        actor_name,
        "Ah, Linkle! Shhh—I just flew back to grab my spare sheet music... Wait a moment. Is that my wife Amali standing over there with a picnic?!",
        nxt=None, close_last=True, hint='peek'
    )
    init_ev = fb.add_subflow('InitTalk', 'InitTalk', {'Arg_Turn': 0, 'Arg_Greeting': 'FollowAISchedule'}, nxt=say_ev, hint='init')
    ep = EntryPoint('Talk')
    ep.main_event = make_index(init_ev)
    flow.flowchart.entry_points.append(ep)

    template_ev = os.path.join(VAN_ROMFS, 'Event', 'Npc_OasisMilk_D.sbeventpack')
    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{actor_name}.sbeventpack')
    create_clean_sbeventpack(template_ev, actor_name, flow, dst_ev)
    msg_files[f'EventFlowMsg/{actor_name}.msbt'] = build_msbt(msbt_hdr, msbt_nb, msbt_extras, list(msbt_add.items()))


# ==============================================================================
# 5. Real BotW Side Quests (TitleBG.pack//Quest/QuestProduct.sbquestpack + QuestMsg/QL_*.msbt)
# ==============================================================================
def build_side_quests(msg_files: dict, ql_hdr, ql_nb, ql_extras):
    van_tb_path = os.path.join(VAN_ROMFS, 'Pack', 'TitleBG.pack')
    tb_sarc = oead.Sarc(open(van_tb_path, 'rb').read())
    qp = oead.byml.from_binary(oead.yaz0.decompress(tb_sarc.get_file('Quest/QuestProduct.sbquestpack').data))
    existing_q = {str(q['Name']) for q in qp}

    for p in PARTNERS:
        key = p['key']
        qname = f'Poly_{key}'
        flag_act = f'Poly_{key}_Activated'
        flag_dish = f'Poly_{key}_DishShown'
        flag_fin = f'Poly_{key}_Finish'
        dx, _, dz = p['date_pos']
        loc = VALID_QUEST_LOC.get(p['quest_loc'], 'Hateno')

        if qname not in existing_q:
            ind = oead.byml.Array([
                oead.byml.Hash({
                    'HasFar': False,
                    'InstanceName': '',
                    'Location': oead.byml.Hash({
                        'X': oead.F32(dx), 'Y': oead.F32(0.0), 'Z': oead.F32(dz),
                    }),
                    'Name': f'Npc_Poly_{key}',
                    'OffFlag': '',
                })
            ])
            q_entry = oead.byml.Hash({
                'Location': loc,
                'Name': qname,
                'NotPostNote': False,
                'Orderer': p['orig_npc'],
                'StepDependencyFlags': oead.byml.Array([]),
                'Steps': oead.byml.Array([
                    oead.byml.Hash({
                        'AttentionOff': False,
                        'MessageName': 'Desc',
                        'Name': 'Ready',
                        'NextFlag': flag_act,
                        'UpdateStep': True,
                    }),
                    oead.byml.Hash({
                        'AttentionOff': False,
                        'IndicatorActors': ind,
                        'MessageName': 'Step1',
                        'Name': 'Step1',
                        'NextFlag': flag_dish,
                        'UpdateStep': True,
                    }),
                    oead.byml.Hash({
                        'AttentionOff': False,
                        'IndicatorActors': ind,
                        'MessageName': 'Finish',
                        'Name': 'Finish',
                        'NextFlag': flag_fin,
                        'UpdateStep': True,
                    }),
                ]),
                'Type': 'Mini',
            })
            qp.append(q_entry)

        # Build QuestMsg/QL_Poly_<Key>.msbt (reads custom text from partners_data.json if edited!)
        gem_note = f"{p['gem_name']} (or {p['gem_alt_name']})" if p.get('gem_alt_name') else p['gem_name']
        desc_raw = p.get('quest_desc') or (
            f"{p['name']} agreed to meet you at {p['spot_name']}!\n\n"
            f"Cook her favorite dish, hold it out to share with her, "
            f"and bring a fitting gemstone to invite her home to Hateno Village."
        )
        step1_raw = p.get('quest_step1') or (
            f"{p['name']} loved the dish you showed her at {p['spot_name']}!\n\n"
            f"Talk to her and gift her a {gem_note} to invite her to live at your house in Hateno Village."
        )
        fin_raw = p.get('quest_finish') or (
            f"{p['name']} accepted your {p['gem_name']} and moved into your Polycule House in Hateno Village!"
        )
        desc_txt = wrap_botw_text(desc_raw, width=46)
        step1_txt = wrap_botw_text(step1_raw, width=46)
        fin_txt = wrap_botw_text(fin_raw, width=46)

        ql_entries = [
            (f'QL_{qname}_Name', encode_msbt_plain(p['quest_title'])),
            (f'QL_{qname}_Desc', encode_msbt_plain(desc_txt)),
            (f'QL_{qname}_Step1', encode_msbt_plain(step1_txt)),
            (f'QL_{qname}_Finish', encode_msbt_plain(fin_txt)),
        ]
        msg_files[f'QuestMsg/QL_{qname}.msbt'] = build_msbt(ql_hdr, ql_nb, ql_extras, ql_entries)

    tb_w = oead.SarcWriter.from_sarc(tb_sarc)
    tb_w.files['Quest/QuestProduct.sbquestpack'] = oead.yaz0.compress(
        oead.byml.to_binary(qp, big_endian=False, version=2)
    )
    os.makedirs(os.path.join(BASE_STAGE, 'Pack'), exist_ok=True)
    _, tb_bytes = tb_w.write()
    open(os.path.join(BASE_STAGE, 'Pack', 'TitleBG.pack'), 'wb').write(tb_bytes)
    print(f'  Registered 15 Side Quests in TitleBG.pack ({len(tb_bytes):,} B) + 15 QuestMsg/QL_Poly_*.msbt')


# ==============================================================================
# 6. Map Placement Helpers (aoc/0010/Map/MainField/<Unit>/<Unit>_Static.smubin)
# ==============================================================================
def make_npc_map_objects(npc_name: str, unique_seed: str, pos, rot: float,
                         create_flag: str, delete_flag: str = None):
    x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
    npc_id = u32_hash(f'{unique_seed}_npc')
    anc_id = u32_hash(f'{unique_seed}_anc')
    cre_id = u32_hash(f'{unique_seed}_cre')

    anchor = oead.byml.Hash({
        '!Parameters': oead.byml.Hash({'GetUpDirection': 'None'}),
        'HashId': anc_id, 'Rotate': oead.F32(rot), 'SRTHash': oead.S32(0),
        'Translate': oead.byml.Array([oead.F32(x), oead.F32(y), oead.F32(z)]),
        'UnitConfigName': 'AnchorAction1',
    })
    npc_obj = oead.byml.Hash({
        '!Parameters': oead.byml.Hash({
            'TerritoryArea': oead.F32(0.0),
            'TraversePos': oead.byml.Hash({'X': oead.F32(x), 'Y': oead.F32(y), 'Z': oead.F32(z)}),
            'TraverseRadiusXZ': oead.F32(0.0),
        }),
        'HashId': npc_id,
        'LinksToObj': oead.byml.Array([oead.byml.Hash({'DefinitionName': 'Reference', 'DestUnitHashId': anc_id})]),
        'Rotate': oead.F32(rot), 'SRTHash': oead.S32(0),
        'Translate': oead.byml.Array([oead.F32(x), oead.F32(y), oead.F32(z)]),
        'UnitConfigName': npc_name,
    })
    cre_tag = oead.byml.Hash({
        '!Parameters': oead.byml.Hash({
            'IncrementSave': False, 'MakeSaveFlag': oead.S32(0),
            'NoChangeSignal': False, 'SaveFlag': create_flag, 'SaveFlagOnOffType': oead.S32(0),
        }),
        'HashId': cre_id,
        'LinksToObj': oead.byml.Array([
            oead.byml.Hash({
                '!Parameters': oead.byml.Hash({'AppearFade': False}),
                'DefinitionName': 'Create', 'DestUnitHashId': npc_id,
            })
        ]),
        'SRTHash': oead.S32(0),
        'Translate': oead.byml.Array([oead.F32(x), oead.F32(y + 3.0), oead.F32(z)]),
        'UnitConfigName': 'LinkTagAnd',
    })
    objs = [anchor, npc_obj, cre_tag]
    if delete_flag:
        del_id = u32_hash(f'{unique_seed}_del')
        del_tag = oead.byml.Hash({
            '!Parameters': oead.byml.Hash({
                'IncrementSave': False, 'MakeSaveFlag': oead.S32(0),
                'NoChangeSignal': False, 'SaveFlag': delete_flag, 'SaveFlagOnOffType': oead.S32(0),
            }),
            'HashId': del_id,
            'LinksToObj': oead.byml.Array([oead.byml.Hash({'DefinitionName': 'Delete', 'DestUnitHashId': npc_id})]),
            'SRTHash': oead.S32(0),
            'Translate': oead.byml.Array([oead.F32(x), oead.F32(y + 5.0), oead.F32(z)]),
            'UnitConfigName': 'LinkTagAnd',
        })
        objs.append(del_tag)
    return objs


def main():
    print('=== Building Polycule_House_Switch Mod v2 (Natural Choices + <=22ch Pills + Side Quest Banners!) ===')
    for d in (BASE_STAGE, DLC_STAGE):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # STEP 1: GameData flags (ALL 7 per partner: _Ready, _Activated, _Finish, _Date, _DishShown, _DishShared, _Home with IsOneTrigger=True!)
    print('\n[1/7] Adding 105 persistent GameData quest & romance bool flags to Pack/Bootup.pack...')
    all_flags = []
    for p in PARTNERS:
        k = p['key']
        all_flags.extend([
            f'Poly_{k}_Ready', f'Poly_{k}_Activated', f'Poly_{k}_Finish',
            f'Poly_{k}_Date', f'Poly_{k}_DishShown', f'Poly_{k}_DishShared', f'Poly_{k}_Home',
        ])

    boot_sarc = oead.Sarc(open(os.path.join(VAN_ROMFS, 'Pack', 'Bootup.pack'), 'rb').read())
    boot_w = oead.SarcWriter.from_sarc(boot_sarc)

    gd_sarc = oead.Sarc(oead.yaz0.decompress(boot_sarc.get_file('GameData/gamedata.ssarc').data))
    gd_w = oead.SarcWriter.from_sarc(gd_sarc)
    bd2 = oead.byml.from_binary(bytes(gd_sarc.get_file('/bool_data_2.bgdata').data))
    existing_bd = {str(e['DataName']) for e in bd2['bool_data']}
    for fn in all_flags:
        if fn not in existing_bd:
            init_v = 1 if fn.endswith('_Ready') else 0
            bd2['bool_data'].append(oead.byml.Hash({
                'DataName': fn, 'DeleteRev': oead.S32(-1), 'HashValue': s32_crc32(fn),
                'InitValue': oead.S32(init_v), 'IsEventAssociated': False, 'IsOneTrigger': True,
                'IsProgramReadable': True, 'IsProgramWritable': True, 'IsSave': True,
                'MaxValue': True, 'MinValue': False, 'ResetType': oead.S32(0),
            }))
    gd_w.files['/bool_data_2.bgdata'] = oead.byml.to_binary(bd2, big_endian=False, version=2)
    _, gd_bytes = gd_w.write()
    boot_w.files['GameData/gamedata.ssarc'] = oead.yaz0.compress(gd_bytes)

    sd_sarc = oead.Sarc(oead.yaz0.decompress(boot_sarc.get_file('GameData/savedataformat.ssarc').data))
    sd_w = oead.SarcWriter.from_sarc(sd_sarc)
    sf3 = oead.byml.from_binary(bytes(sd_sarc.get_file('/saveformat_3.bgsvdata').data))
    existing_sf = {str(e['DataName']) for e in sf3['file_list'][1]}
    for fn in all_flags:
        if fn not in existing_sf:
            sf3['file_list'][1].append(oead.byml.Hash({'DataName': fn, 'HashValue': s32_crc32(fn)}))
    sd_w.files['/saveformat_3.bgsvdata'] = oead.byml.to_binary(sf3, big_endian=False, version=2)
    _, sd_bytes = sd_w.write()
    boot_w.files['GameData/savedataformat.ssarc'] = oead.yaz0.compress(sd_bytes)

    # CRITICAL: Register ALL 16 custom Npc_Poly_*<Talk> entries in Event/EventInfo.product.sbyml
    # so BotW displays the A-button "Talk" prompt on every date spot & Polycule House resident!
    ei_raw = bytes(oead.yaz0.decompress(boot_sarc.get_file('Event/EventInfo.product.sbyml').data))
    ei_doc = oead.byml.from_binary(ei_raw)
    poly_event_names = [f"Npc_Poly_{p['key']}" for p in PARTNERS] + ['Npc_Poly_Kass']
    for ename in poly_event_names:
        ekey = f'{ename}<Talk>'
        ei_doc[ekey] = oead.byml.Hash({
            'exist_enable_camera_input': True,
            'is_timeline': False,
            'mode': 'Seamless',
            'subfile': oead.byml.Array([
                oead.byml.Hash({'file': 'InitTalk.bfevfl'}),
                oead.byml.Hash({'file': 'Common.bfevfl'}),
            ]),
        })
    boot_w.files['Event/EventInfo.product.sbyml'] = oead.yaz0.compress(
        oead.byml.to_binary(ei_doc, big_endian=False, version=2)
    )
    print(f'  Registered {len(poly_event_names)} Npc_Poly_*<Talk> entries in EventInfo.product.sbyml')

    os.makedirs(os.path.join(BASE_STAGE, 'Pack'), exist_ok=True)
    _, boot_bytes = boot_w.write()
    open(os.path.join(BASE_STAGE, 'Pack', 'Bootup.pack'), 'wb').write(boot_bytes)
    del boot_sarc, boot_w, gd_sarc, gd_w, bd2, sd_sarc, sd_w, sf3, ei_doc, boot_bytes, gd_bytes, sd_bytes
    gc.collect()

    # STEP 2: Load vanilla Msg_USen + Linkle_Dialogue_Fix_EN text overrides
    print('\n[2/7] Loading vanilla Msg_USen & Linkle_Dialogue_Fix_EN text...')
    usen_sarc = oead.Sarc(open(os.path.join(VAN_ROMFS, 'Pack', 'Bootup_USen.pack'), 'rb').read())
    msg_sarc = oead.Sarc(oead.yaz0.decompress(usen_sarc.get_file('Message/Msg_USen.product.ssarc').data))
    msg_files = {f.name: bytes(f.data) for f in msg_sarc.get_files()}
    msbt_hdr, msbt_nb, msbt_extras = make_empty_msbt_template(msg_sarc, 'EventFlowMsg/Npc_OasisMilk_D.msbt', atr_esz=4)
    ql_hdr, ql_nb, ql_extras = make_empty_msbt_template(msg_sarc, 'QuestMsg/QL_HatenoMini_ThreeTree.msbt', atr_esz=0)
    linkle_map = load_linkle_msbt_map()
    print(f'  Loaded Linkle overrides for {len(linkle_map)} EventFlowMsg files')

    # STEP 3: Natural choice expansions on Purah & all 15 vanilla NPCs
    print('\n[3/7] Expanding natural choices on Purah & 15 vanilla NPCs...')
    build_purah(msg_files, linkle_map)
    for p in PARTNERS:
        build_vanilla_partner_hook(p, msg_files, linkle_map)

    # STEP 4: Real Side Quests in TitleBG.pack + QuestMsg/QL_*.msbt
    print('\n[4/7] Building 15 native Side Quests + Adventure Log + Map Markers...')
    build_side_quests(msg_files, ql_hdr, ql_nb, ql_extras)

    # STEP 5: Clone 16 actors & Date/House EventFlows
    print('\n[5/7] Cloning 15 Npc_Poly_<Key> + Npc_Poly_Kass actors & EventFlows...')
    ref_ap = oead.Sarc(oead.yaz0.decompress(
        open(os.path.join(VAN_ROMFS, 'Actor', 'Pack', 'Npc_OasisMilk_D.sbactorpack'), 'rb').read()
    ))
    npc_baiprog_bytes = bytes(ref_ap.get_file('Actor/AIProgram/Npc.baiprog').data)

    ai_doc = oead.byml.from_binary(oead.yaz0.decompress(
        open(os.path.join(VAN_ROMFS, 'Actor', 'ActorInfo.product.sbyml'), 'rb').read()
    ))
    ai_by_name = {str(a['name']): a for a in ai_doc['Actors']}
    ai_hashes = list(ai_doc['Hashes'])
    ai_actors = list(ai_doc['Actors'])

    def register_actor_info(orig_name: str, new_name: str):
        base = ai_by_name[orig_name]
        cloned = oead.byml.Hash({k: v for k, v in base.items()})
        cloned['name'] = new_name
        cloned['instSize'] = oead.S32(max(int(cloned.get('instSize', 40000)), 65536))
        u = zlib.crc32(new_name.encode('utf-8')) & 0xFFFFFFFF
        h = oead.S32(u) if u < 0x80000000 else oead.U32(u)
        ai_hashes.append(h)
        ai_actors.append(cloned)

    npc_msbt_add = {}
    for p in PARTNERS:
        new_npc = f"Npc_Poly_{p['key']}"
        clone_actor_pack(p['orig_npc'], new_npc, npc_baiprog_bytes, wait_as='Wait')
        build_poly_partner_eventflow(p, msbt_hdr, msbt_nb, msbt_extras, msg_files)
        register_actor_info(p['orig_npc'], new_npc)
        npc_msbt_add[f'{new_npc}_Name'] = encode_msbt_plain(p['name'])

    clone_actor_pack('Npc_Musician_001', 'Npc_Poly_Kass', npc_baiprog_bytes, wait_as='Act_Accordion')
    build_kass_eventflow(msbt_hdr, msbt_nb, msbt_extras, msg_files)
    register_actor_info('Npc_Musician_001', 'Npc_Poly_Kass')
    npc_msbt_add['Npc_Poly_Kass_Name'] = encode_msbt_plain('Kass')

    paired = sorted(zip(ai_hashes, ai_actors), key=lambda x: int(x[0]) & 0xFFFFFFFF)
    ai_doc['Hashes'] = oead.byml.Array([h for h, _ in paired])
    ai_doc['Actors'] = oead.byml.Array([a for _, a in paired])
    os.makedirs(os.path.join(BASE_STAGE, 'Actor'), exist_ok=True)
    open(os.path.join(BASE_STAGE, 'Actor', 'ActorInfo.product.sbyml'), 'wb').write(
        oead.yaz0.compress(oead.byml.to_binary(ai_doc, big_endian=False, version=2))
    )

    msg_files['ActorType/NPC.msbt'] = msbt_add_entries(msg_files['ActorType/NPC.msbt'], npc_msbt_add)
    msg_w = oead.SarcWriter(endian=oead.Endianness.Little)
    for k, v in msg_files.items():
        msg_w.files[k] = v
    _, msg_bytes = msg_w.write()
    usen_w = oead.SarcWriter.from_sarc(usen_sarc)
    usen_w.files['Message/Msg_USen.product.ssarc'] = oead.yaz0.compress(msg_bytes)
    _, usen_bytes = usen_w.write()
    open(os.path.join(BASE_STAGE, 'Pack', 'Bootup_USen.pack'), 'wb').write(usen_bytes)

    # STEP 6: Map placements (force clean gc first so oead BYML parsing is 100% deterministic!)
    gc.collect()
    print('\n[6/7] Placing 15 date spots (+ Kass!) & 15 Polycule House residents...')
    unit_additions = {}
    for p in PARTNERS:
        key = p['key']
        actor_name = f'Npc_Poly_{key}'
        unit_additions.setdefault(p['date_unit'], []).extend(
            make_npc_map_objects(actor_name, f'poly_date_{key}', p['date_pos'], p['date_rot'],
                                 create_flag=f'Poly_{key}_Date', delete_flag=f'Poly_{key}_Home')
        )
        lx, ly, lz, lrot = p['house_local']
        wx, wy, wz, wrot = house_local_to_world(lx, ly, lz, lrot)
        unit_additions.setdefault('I-7', []).extend(
            make_npc_map_objects(actor_name, f'poly_home_{key}', (wx, wy, wz), wrot,
                                 create_flag=f'Poly_{key}_Home', delete_flag=None)
        )
    unit_additions.setdefault(KASS_WALKIN_SPOT['unit'], []).extend(
        make_npc_map_objects('Npc_Poly_Kass', 'poly_date_kass_walkin',
                             KASS_WALKIN_SPOT['pos'], KASS_WALKIN_SPOT['rot'],
                             create_flag='Poly_Amali_Date', delete_flag='Poly_Amali_Home')
    )
    for unit, new_objs in sorted(unit_additions.items()):
        src_map = os.path.join(VAN_AOC1, 'Map', 'MainField', unit, f'{unit}_Static.smubin')
        raw_smubin = bytes(oead.yaz0.decompress(open(src_map, 'rb').read()))
        # Use pure-oead byml roundtrip; retry once after gc if oead's string table cache glitches
        doc = oead.byml.from_binary(raw_smubin)
        if 'Objs' not in doc:
            gc.collect()
            doc = oead.byml.from_binary(raw_smubin)
        objs_arr = doc['Objs']
        for obj in new_objs:
            objs_arr.append(obj)
        dst_map = os.path.join(DLC_STAGE, 'Map', 'MainField', unit, f'{unit}_Static.smubin')
        os.makedirs(os.path.dirname(dst_map), exist_ok=True)
        open(dst_map, 'wb').write(oead.yaz0.compress(oead.byml.to_binary(doc, big_endian=False, version=2)))
        del doc, raw_smubin

    # STEP 7: Zip
    print('\n[7/7] Packaging Polycule_House_Switch.zip...')
    if os.path.exists(ZIP_OUT):
        os.remove(ZIP_OUT)
    file_count = 0
    with zipfile.ZipFile(ZIP_OUT, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for dp, _, fns in os.walk(STAGE_ROOT):
            for fn in sorted(fns):
                full = os.path.join(dp, fn)
                zf.write(full, os.path.relpath(full, STAGE_ROOT).replace('\\', '/'))
                file_count += 1
    print(f'  DONE! Wrote {ZIP_OUT} ({file_count} files, {os.path.getsize(ZIP_OUT):,} bytes)')


if __name__ == '__main__':
    main()
