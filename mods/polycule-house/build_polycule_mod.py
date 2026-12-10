# -*- coding: utf-8 -*-
"""
Polycule House Romance Expansion Mod Builder (Switch Atmosphere / SWMM+)
Builds Polycule_House_Switch.zip containing:
  1. 45 persistent GameData bool flags (Poly_<Key>_Date / DishShown / Home) in Bootup.pack
  2. Purah (Npc_AncientDoctor) 124-year-old species dating advisor in Event + Msg_USen
  3. 15 vanilla NPC charismatic 3-step dating dialogue trees (non-invasive splice on Talk)
  4. 15 cloned partner actors (Npc_Poly_<Key>) + Npc_Poly_Kass (for Amali's Kass walk-in & divorce!)
  5. 15 dedicated Date + Polycule House EventFlows + Kass walk-in EventFlow
  6. Romantic date-spot placements across Hyrule + 15 Polycule House resident placements in I-7_Static.smubin
All base/DLC diffs are built cleanly from VANILLA RomFS + DLC1 so SWMM+ merges cleanly with
Second Wind, Linkle Dialogue Fix EN, Dish3D, and Link House Tables.
"""
import io
import os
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

# Paths
BASE_DIR = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind'
VAN_ROMFS = os.path.join(BASE_DIR, 'extracted', 'romfs')
VAN_AOC1 = os.path.join(BASE_DIR, 'extracted', 'aoc1')
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE_ROOT = os.path.join(OUT_DIR, 'Polycule_House_Switch')
BASE_STAGE = os.path.join(STAGE_ROOT, '01007EF00011E000', 'romfs')
DLC_STAGE = os.path.join(STAGE_ROOT, '01007EF00011F001', 'romfs')
ZIP_OUT = os.path.join(OUT_DIR, 'Polycule_House_Switch.zip')


def s32_crc32(name: str) -> oead.S32:
    u = zlib.crc32(name.encode('utf-8')) & 0xFFFFFFFF
    if u >= 0x80000000:
        u -= 0x100000000
    return oead.S32(u)


def u32_hash(seed: str) -> oead.U32:
    # Deterministic high-range HashId (0xF8xxxxxx) to never collide with vanilla or Second Wind (0xFFxxxxxx)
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
    """Parse MSBT into (header_32, extra_sections, [(label, raw_utf16_bytes), ...])."""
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
    """Serialize MSBT with LBL1 + extra_sections (ATR1/ATO1/etc.) + TXT2, padded to 16 bytes."""
    # Build LBL1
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

    # Build TXT2
    n = len(entries)
    off_table_size = 4 + n * 4
    txt_blob = bytearray()
    offs = []
    for _, raw_txt in entries:
        offs.append(off_table_size + len(txt_blob))
        txt_blob += raw_txt
    txt2_body = struct.pack('<I', n) + struct.pack(f'<{n}I', *offs) + bytes(txt_blob)

    # Rebuild sections: LBL1, extra (e.g. ATR1 with full string pool preserved!), TXT2
    sections = [(b'LBL1', lbl1_body)]
    for magic, body in extra_sections:
        if magic == b'ATR1':
            old_n, esz = struct.unpack_from('<II', body, 0)
            if esz == 0:
                body = struct.pack('<II', n, 0)
            elif esz == 4 and len(body) > 8 + old_n * 4:
                # BotW EventFlowMsg ATR1: u32 offsets into UTF-16LE null-terminated string pool!
                old_offs = struct.unpack_from(f'<{old_n}I', body, 8)
                atr_raws = []
                for o in old_offs:
                    # Read UTF-16LE null-terminated string from offset o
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
    # Update section count at +0x0E
    struct.pack_into('<H', out, 0x0E, len(sections))
    for magic, body in sections:
        out += magic + struct.pack('<I', len(body)) + bytes(8) + body
        pad = (-len(body)) % 16
        if pad:
            out += bytes([0xAB] * pad)
    # Update total file size at +0x12
    struct.pack_into('<I', out, 0x12, len(out))
    return bytes(out)


def make_empty_msbt_template(van_msg_sarc: oead.Sarc):
    """Grab clean BotW EventFlowMsg MSBT header/ATR1 template from vanilla."""
    raw = bytes(van_msg_sarc.get_file('EventFlowMsg/Npc_OasisMilk_D.msbt').data)
    hdr, nb, extras, _ = parse_msbt(raw)
    # Use clean 0-entry ATR1 with esz=4 so build_msbt populates fresh per-entry UTF-16LE strings cleanly
    clean_extras = []
    for m, b in extras:
        if m == b'ATR1':
            clean_extras.append((b'ATR1', struct.pack('<II', 0, 4) + b'\x00\x00'))
        else:
            clean_extras.append((m, b))
    return hdr, nb, clean_extras


def wrap_botw_text(text: str, width: int = 44) -> str:
    """Word-wrap prose cleanly for BotW's 3-line dialogue box."""
    lines = []
    for para in text.split('\n'):
        lines.extend(textwrap.wrap(para, width=width, break_long_words=False) or [''])
    return '\n'.join(lines)


def paginate_botw_text(text: str, max_lines: int = 3, width: int = 44):
    """Split longer dialogue into 2-3 line pages so text NEVER clips off-screen."""
    wrapped = wrap_botw_text(text, width=width).split('\n')
    pages = []
    for i in range(0, len(wrapped), max_lines):
        pages.append('\n'.join(wrapped[i:i + max_lines]))
    return pages


def encode_msbt_plain(text: str) -> bytes:
    return text.encode('utf-16-le') + b'\x00\x00'


def encode_msbt_with_choice(text: str, choice_ids, cancel_idx=None) -> bytes:
    """Encode dialogue text followed by exact BotW Choice2/3/4 binary control tag."""
    n = len(choice_ids)
    assert n in (2, 3, 4)
    tag_type = {2: 4, 3: 5, 4: 6}[n]
    if cancel_idx is None:
        cancel_idx = n - 1
    payload = struct.pack(f'<{n}HBB', *choice_ids, 0, cancel_idx)
    tag = struct.pack('<HHHH', 0x000E, 1, tag_type, len(payload)) + payload
    return text.encode('utf-16-le') + tag + b'\x00\x00'


def msbt_add_entries(raw_msbt: bytes, additions: dict) -> bytes:
    """Append/update {label: raw_utf16_bytes} entries in an existing MSBT."""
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
    """Clean helper to add actors, actions, switches, and multi-page talks to an evfl Flowchart."""
    def __init__(self, flow: EventFlow, msg_file_name: str, msbt_additions: dict, prefix: str = 'PolyEv'):
        self.flow = flow
        self.fc = flow.flowchart
        self.msg_file_name = msg_file_name  # e.g. 'EventFlowMsg/Npc_AncientDoctor'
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

    def alloc_choice_labels(self, texts):
        ids = []
        for t in texts:
            cid = self.choice_id_counter
            self.choice_id_counter += 1
            self.msbt[f'{cid:04d}'] = encode_msbt_plain(t)
            ids.append(cid)
        return ids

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
                       choice_texts=None, choice_cancel_idx=None, hint: str = 'say'):
        """
        Paginates text into clean 3-line BotW boxes. If choice_texts is provided, attaches the
        Choice2/3/4 control tag to the LAST page and sets IsCloseMessageDialog=False on it!
        Returns (first_event, last_event).
        """
        pages = paginate_botw_text(text, max_lines=3, width=44)
        choice_ids = self.alloc_choice_labels(choice_texts) if choice_texts else None

        ev_list = []
        for idx, page in enumerate(pages):
            is_last = (idx == len(pages) - 1)
            lbl = self._new_msg_lbl(hint)
            if is_last and choice_ids is not None:
                self.msbt[lbl] = encode_msbt_with_choice(page, choice_ids, cancel_idx=choice_cancel_idx)
                close_flag = False
            else:
                self.msbt[lbl] = encode_msbt_plain(page)
                close_flag = close_last if is_last else False
            ev = self.add_action(
                speaker,
                'Demo_Talk',
                {
                    'IsWaitFinish': True,
                    'ASName': '',
                    'IsCloseMessageDialog': close_flag,
                    'IsBecomingSpeaker': True,
                    'IsOverWriteLabelActorName': False,
                    'MessageId': f'{self.msg_file_name}:{lbl}',
                },
                nxt=None,
                hint=hint,
            )
            ev_list.append(ev)

        for i in range(len(ev_list) - 1):
            ev_list[i].data.nxt = make_index(ev_list[i + 1])
        ev_list[-1].data.nxt = make_index(nxt)
        return ev_list[0], ev_list[-1]

    def add_choice_prompt(self, speaker: str, prompt_text: str, choice_texts, case_events: dict,
                          cancel_idx=None, hint: str = 'ch') -> Event:
        n = len(choice_texts)
        qry = {2: 'GeneralChoice2', 3: 'GeneralChoice3', 4: 'GeneralChoice4'}[n]
        sw = self.add_switch('EventSystemActor', qry, case_events, params_dict=None, hint=hint + '_sw')
        first, _ = self.add_talk_pages(
            speaker, prompt_text, nxt=sw, close_last=False,
            choice_texts=choice_texts, choice_cancel_idx=cancel_idx, hint=hint
        )
        return first

    def add_check_flag(self, flag_name: str, on_true: Event, on_false: Event, hint: str = 'chk') -> Event:
        return self.add_switch(
            'EventSystemActor', 'CheckFlag',
            {1: on_true, 0: on_false},
            {'FlagName': flag_name},
            hint=hint
        )

    def add_flag_on(self, flag_name: str, nxt: Event = None, hint: str = 'flon') -> Event:
        return self.add_action(
            'EventSystemActor', 'Demo_FlagON',
            {'FlagName': flag_name, 'IsWaitFinish': True},
            nxt=nxt, hint=hint
        )

    def add_has_item(self, item_name: str, count: int, on_yes: Event, on_no: Event, hint: str = 'has') -> Event:
        return self.add_switch(
            'EventSystemActor', 'HasPorchItem',
            {1: on_yes, 0: on_no},
            {'PorchItemName': item_name, 'Count': count},
            hint=hint
        )

    def add_inc_item(self, item_name: str, delta: int, nxt: Event = None, hint: str = 'inc') -> Event:
        return self.add_action(
            'EventSystemActor', 'Demo_IncreasePorchItem',
            {'PorchItemName': item_name, 'Value': delta, 'IsWaitFinish': True},
            nxt=nxt, hint=hint
        )

    def add_fade_out(self, nxt: Event = None, hint: str = 'fout') -> Event:
        return self.add_action(
            'Fader', 'Demo_FadeOut',
            {'IsWaitFinish': True, 'Frame': 0, 'Color': 1, 'DispMode': 'Auto'},
            nxt=nxt, hint=hint
        )

    def add_fade_in(self, nxt: Event = None, hint: str = 'fin') -> Event:
        return self.add_action(
            'Fader', 'Demo_FadeIn',
            {'IsWaitFinish': True, 'Frame': 0, 'Color': 1, 'DispMode': 'Auto'},
            nxt=nxt, hint=hint
        )

    def add_wait(self, frames: int, nxt: Event = None, hint: str = 'wait') -> Event:
        return self.add_action(
            'EventSystemActor', 'Demo_WaitFrame',
            {'Frame': frames, 'IsWaitFinish': True},
            nxt=nxt, hint=hint
        )


def splice_talk_entry(flow: EventFlow, fb: FlowBuilder, build_hook_fn):
    """
    Safely splices our romance/advice choice into an existing vanilla NPC's Talk entry point.
    - If Talk already starts with SubFlowEvent(InitTalk), splices right AFTER InitTalk so vanilla Talk
      never double-runs InitTalk and normal dialogue/shops/quests remain 100% untouched.
    - Otherwise runs our InitTalk subflow first and chains the 'normal chat' branch to the original Talk event.
    """
    talk_ep = None
    for ep in flow.flowchart.entry_points:
        if ep.name == 'Talk':
            talk_ep = ep
            break
    assert talk_ep is not None, f'No Talk entry point in {flow.flowchart.name}'
    orig_first = talk_ep.main_event.v

    is_init_talk = (
        isinstance(orig_first.data, SubFlowEvent)
        and orig_first.data.res_flowchart_name == 'InitTalk'
        and orig_first.data.entry_point_name == 'InitTalk'
    )
    if is_init_talk:
        orig_after = orig_first.data.nxt.v if orig_first.data.nxt else None
        hook_start = build_hook_fn(orig_after)
        orig_first.data.nxt = make_index(hook_start)
    else:
        hook_start = build_hook_fn(orig_first)
        init_ev = fb.add_subflow(
            'InitTalk', 'InitTalk',
            {'Arg_Turn': 0, 'Arg_Greeting': 'FollowAISchedule'},
            nxt=hook_start, hint='init'
        )
        talk_ep.main_event = make_index(init_ev)


def rewrite_sbeventpack(src_path: str, flow_filename: str, flow: EventFlow, dst_path: str):
    """Replace EventFlow/<flow_filename>.bfevfl inside a vanilla .sbeventpack and write Yaz0 SARC."""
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
    """Build a brand new Event/<new_flow_name>.sbeventpack keeping InitTalk/Common subflows from template."""
    raw = oead.yaz0.decompress(open(template_path, 'rb').read())
    sarc = oead.Sarc(raw)
    w = oead.SarcWriter(endian=oead.Endianness.Little)
    for f in sarc.get_files():
        # Keep helper EventFlows (InitTalk, Common, etc.), drop template's main NPC flow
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
# 1. Build Purah (Npc_AncientDoctor) Species Dating Coach EventFlow + MSBT
# ==============================================================================
def build_purah(msg_files: dict):
    npc = 'Npc_AncientDoctor'
    src_ev = os.path.join(VAN_ROMFS, 'Event', f'{npc}.sbeventpack')
    sarc = oead.Sarc(oead.yaz0.decompress(open(src_ev, 'rb').read()))
    flow = EventFlow()
    flow.read(bytes(sarc.get_file(f'EventFlow/{npc}.bfevfl').data))

    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{npc}', msbt_add, prefix='PolyPurah')

    def build_hook(orig_after):
        outro_ev, _ = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Outro'], nxt=None, close_last=True, hint='outro')

        # Build Menu 1 & Menu 2 placeholders so tips loop cleanly back to the species menu!
        # First create tip talks whose nxt will be patched back to menu1_ev.
        tip_gerudo, tip_g_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Gerudo'], nxt=None, close_last=False, hint='tger')
        tip_sheikah, tip_s_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Sheikah'], nxt=None, close_last=False, hint='tshe')
        tip_hylian, tip_h_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Hylian'], nxt=None, close_last=False, hint='thyl')
        tip_zora, tip_z_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Zora'], nxt=None, close_last=False, hint='tzor')
        tip_rito, tip_r_end = fb.add_talk_pages(npc, PURAH_DIALOGUE['Poly_Purah_Tip_Rito'], nxt=None, close_last=False, hint='trit')

        # Menu 2 (Zora, Rito, Back, Done) — Back patched to menu1_ev below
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

        # Menu 1 (Gerudo, Sheikah, Hylian, More -> Menu 2)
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

        # Wire loop-backs cleanly
        menu2_sw.data.cases[2] = make_index(menu1_ev)
        tip_g_end.data.nxt = make_index(menu1_ev)
        tip_s_end.data.nxt = make_index(menu1_ev)
        tip_h_end.data.nxt = make_index(menu1_ev)
        tip_z_end.data.nxt = make_index(menu2_ev)
        tip_r_end.data.nxt = make_index(menu2_ev)

        # Top-level choice on Purah
        intro_ev = fb.add_choice_prompt(
            npc, PURAH_DIALOGUE['Poly_Purah_Intro'],
            [
                PURAH_DIALOGUE['Poly_Purah_Choice_Advice'],
                PURAH_DIALOGUE['Poly_Purah_Choice_Normal'],
            ],
            {0: menu1_ev, 1: orig_after},
            cancel_idx=1, hint='intro'
        )
        return intro_ev

    splice_talk_entry(flow, fb, build_hook)
    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{npc}.sbeventpack')
    rewrite_sbeventpack(src_ev, npc, flow, dst_ev)

    msbt_key = f'EventFlowMsg/{npc}.msbt'
    msg_files[msbt_key] = msbt_add_entries(msg_files[msbt_key], msbt_add)
    print(f'  [Purah] Patched {npc}.sbeventpack (+{len(msbt_add)} MSBT entries)')


# ==============================================================================
# 2. Patch Each of the 15 Vanilla NPCs with Non-Invasive Charismatic Dating Tree
# ==============================================================================
def build_vanilla_partner_hook(p: dict, msg_files: dict):
    key = p['key']
    npc = p['orig_npc']
    flag_date = f'Poly_{key}_Date'
    flag_home = f'Poly_{key}_Home'

    src_ev = os.path.join(VAN_ROMFS, 'Event', f'{npc}.sbeventpack')
    sarc = oead.Sarc(oead.yaz0.decompress(open(src_ev, 'rb').read()))
    flow = EventFlow()
    flow.read(bytes(sarc.get_file(f'EventFlow/{npc}.bfevfl').data))

    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{npc}', msbt_add, prefix=f'Poly{key}')
    intro = p['intro']

    def build_hook(orig_after):
        # Step 3 -> Accept -> FlagON(Poly_<Key>_Date)
        fl_date_on = fb.add_flag_on(flag_date, nxt=None, hint='dateon')
        accept_ev, _ = fb.add_talk_pages(npc, intro['accept'], nxt=fl_date_on, close_last=True, hint='acc')
        fail3_ev, _ = fb.add_talk_pages(npc, intro['fail3'], nxt=None, close_last=True, hint='f3')
        q3_ev = fb.add_choice_prompt(
            npc, intro['q3'],
            [intro['c3_good'], intro['c3_bad']],
            {0: accept_ev, 1: fail3_ev},
            cancel_idx=1, hint='q3'
        )

        # Step 2
        fail2_ev, _ = fb.add_talk_pages(npc, intro['fail2'], nxt=None, close_last=True, hint='f2')
        q2_ev = fb.add_choice_prompt(
            npc, intro['q2'],
            [intro['c2_good'], intro['c2_bad']],
            {0: q3_ev, 1: fail2_ev},
            cancel_idx=1, hint='q2'
        )

        # Step 1
        fail1_ev, _ = fb.add_talk_pages(npc, intro['fail1'], nxt=None, close_last=True, hint='f1')
        q1_ev = fb.add_choice_prompt(
            npc, intro['hook'],
            [intro['c1_good'], intro['c1_bad']],
            {0: q2_ev, 1: fail1_ev},
            cancel_idx=1, hint='q1'
        )

        # Top choice when NOT yet dating: "Flirt with <Name>" vs "Just chatting"
        top_new = fb.add_choice_prompt(
            npc, f"({p['name']} smiles as you walk up.)",
            [f"Flirt with {p['name']}!", "Just chatting"],
            {0: q1_ev, 1: orig_after},
            cancel_idx=1, hint='top'
        )

        # Top choice when ALREADY dating (not yet moved in): "Remind me about our date" vs "Just chatting"
        remind_ev, _ = fb.add_talk_pages(npc, intro['remind'], nxt=None, close_last=True, hint='rem')
        top_dating = fb.add_choice_prompt(
            npc, f"Linkle! Are you heading to {p['spot_name']} soon?",
            ["Remind me about our date!", "Normal chat"],
            {0: remind_ev, 1: orig_after},
            cancel_idx=1, hint='topd'
        )

        # If already moved in -> pass straight through to normal chat (or sweet quick option)
        chk_date = fb.add_check_flag(flag_date, on_true=top_dating, on_false=top_new, hint='chkdate')
        chk_home = fb.add_check_flag(flag_home, on_true=orig_after, on_false=chk_date, hint='chkhome')
        return chk_home

    splice_talk_entry(flow, fb, build_hook)
    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{npc}.sbeventpack')
    rewrite_sbeventpack(src_ev, npc, flow, dst_ev)

    msbt_key = f'EventFlowMsg/{npc}.msbt'
    msg_files[msbt_key] = msbt_add_entries(msg_files[msbt_key], msbt_add)


# ==============================================================================
# 3. Build Cloned ActorPacks (Npc_Poly_<Key> & Npc_Poly_Kass) + Stationary AISchedule
# ==============================================================================
def make_stationary_baischedule(wait_as: str = 'Wait') -> bytes:
    """Create a super clean stationary 24-hour BotW AISchedule BYML anchored at AnchorAction1."""
    node = oead.byml.Hash({
        'AIName': 'Action1',
        'CanBeAwaken': True,
        'Emotion': 'Normal',
        'EndTime': oead.S32(24),
        'IsAlignmentWaitPosition': False,
        'IsEnableMoveNext': True,
        'IsInheritWaitASToTalk': False,
        'IsRainAlignmentWaitPosition': False,
        'IsRainInheritWaitASToTalk': False,
        'MeetingASName': 'Meeting',
        'MeetingReactionType': oead.S32(1),
        'MoveEquipment': 'Invisible',
        'MoveGreetingType': 'NotAndNot',
        'MovePosture': oead.S32(0),
        'MoveReactionType': oead.S32(0),
        'MoveTalkTurn': oead.S32(2),
        'MoveToAnchorASName': 'Walk',
        'MoveToAnchorRainASName': 'Run_Rain',
        'RainEmotion': 'Normal',
        'ReactionToApproach': 'None',
        'ReactionToApproachDist': oead.S32(5),
        'ReactionToApproachRain': 'None',
        'ReactionToApproachTurnASName': 'Turn',
        'ReactionToApproachWaitASName': 'Wait',
        'ReturnActionRainTimeAfterTalk': oead.S32(-1),
        'ReturnActionTimeAfterTalk': oead.S32(-1),
        'ReturnMoveTimeAfterTalk': oead.S32(60),
        'SleepOnBed': False,
        'StartTime': oead.S32(0),
        'WaitAnchorASName': wait_as,
        'WaitAnchorRainASName': wait_as,
        'WaitEquipment': 'Invisible',
        'WaitGreetingType': 'NotAndNot',
        'WaitPosture': oead.S32(0),
        'WaitReactionType': oead.S32(0),
        'WaitTalkTurn': oead.S32(2),
    })
    doc = oead.byml.Hash({
        'DefaultTimeline': oead.byml.Hash({
            'Nodes': oead.byml.Array([node]),
        })
    })
    return oead.byml.to_binary(doc, big_endian=False, version=2)


def clone_actor_pack(orig_npc: str, new_npc: str, npc_baiprog_bytes: bytes, wait_as: str = 'Wait'):
    """Clone vanilla NPC .sbactorpack into Actor/Pack/<new_npc>.sbactorpack with stationary AISchedule."""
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
            # Keep EventUser pointing to Dummy/default so engine loads Event/<new_npc>.sbeventpack!
            if 'EventUser' in lt.params:
                lt.params['EventUser'] = oead.aamp.Parameter('Dummy')
            w.files[f'Actor/ActorLink/{new_npc}.bxml'] = pio.to_binary()
        elif f.name.startswith('Actor/AISchedule/'):
            # Replaced with our clean stationary AISchedule
            continue
        elif f.name == 'Actor/AIProgram/Npc.baiprog':
            has_npc_baiprog = True
            w.files[f.name] = bytes(f.data)
        elif f.name.startswith('Actor/AIProgram/'):
            # Drop NpcTraveler/NpcWarrior baiprogs in favor of standard Npc.baiprog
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
# 4. Build Dedicated Date + Polycule House EventFlow for Npc_Poly_<Key> (& Kass!)
# ==============================================================================
def build_poly_partner_eventflow(p: dict, msbt_hdr, msbt_nb, msbt_extras, msg_files: dict):
    key = p['key']
    actor_name = f'Npc_Poly_{key}'
    flag_dish = f'Poly_{key}_DishShown'
    flag_home = f'Poly_{key}_Home'

    flow = EventFlow()
    flow.name = actor_name
    flow.flowchart = Flowchart()
    flow.flowchart.name = actor_name

    msbt_add = {}
    fb = FlowBuilder(flow, f'EventFlowMsg/{actor_name}', msbt_add, prefix=f'P{key}')

    # Ensure core actors
    fb.ensure_actor(actor_name)
    fb.ensure_actor('EventSystemActor')
    fb.ensure_actor('Fader')

    # --- POLYCULE HOUSE MODE (Poly_<Key>_Home == True) ---
    m_txt, a_txt, e_txt = p['home_lines']
    m_ev, _ = fb.add_talk_pages(actor_name, m_txt, nxt=None, close_last=True, hint='hm')
    a_ev, _ = fb.add_talk_pages(actor_name, a_txt, nxt=None, close_last=True, hint='ha')
    e_ev, _ = fb.add_talk_pages(actor_name, e_txt, nxt=None, close_last=True, hint='he')
    home_time_sw = fb.add_switch(
        'EventSystemActor', 'CheckTimeType',
        {0: m_ev, 1: m_ev, 2: a_ev, 3: a_ev, 4: a_ev, 5: e_ev, 6: e_ev, 7: e_ev},
        hint='htime'
    )

    # --- DATE MODE (Poly_<Key>_Home == False) ---
    dl = p['date_lines']

    # Move-in finale (FadeOut -> FlagON(Poly_<Key>_Home) -> Wait 30 -> FadeIn)
    fin_ev = fb.add_fade_in(nxt=None, hint='fin')
    wait_ev = fb.add_wait(30, nxt=fin_ev, hint='wt')
    home_on_ev = fb.add_flag_on(flag_home, nxt=wait_ev, hint='hon')
    fout_ev = fb.add_fade_out(nxt=home_on_ev, hint='fout')

    # Confession chain (NORMAL vs SPECIAL AMALI + KASS WALK-IN & DIVORCE!!)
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

    # Gemstone gifting branch (supports primary gem + optional Opal fallback for Second Wind Emeralds!)
    decline_gem_ev, _ = fb.add_talk_pages(
        actor_name, "Take your time, love—I'll be right here enjoying the view with you!",
        nxt=None, close_last=True, hint='decg'
    )
    need_gem_ev, _ = fb.add_talk_pages(actor_name, dl['need_gem'], nxt=None, close_last=True, hint='ngem')

    take_primary = fb.add_inc_item(p['gem_actor'], -1, nxt=confess_ev, hint='tgem')
    offer_primary = fb.add_choice_prompt(
        actor_name, dl['offer_gem'],
        [f"Gift her the {p['gem_name']}!", "Hold on just a moment"],
        {0: take_primary, 1: decline_gem_ev},
        cancel_idx=1, hint='ogem'
    )

    if p.get('gem_alt_actor'):
        take_alt = fb.add_inc_item(p['gem_alt_actor'], -1, nxt=confess_ev, hint='talt')
        offer_alt = fb.add_choice_prompt(
            actor_name, dl['offer_gem'],
            [f"Gift her the {p['gem_alt_name']}!", "Hold on just a moment"],
            {0: take_alt, 1: decline_gem_ev},
            cancel_idx=1, hint='oalt'
        )
        chk_alt = fb.add_has_item(p['gem_alt_actor'], 1, on_yes=offer_alt, on_no=need_gem_ev, hint='halt')
        chk_gem = fb.add_has_item(p['gem_actor'], 1, on_yes=offer_primary, on_no=chk_alt, hint='hgem')
    else:
        chk_gem = fb.add_has_item(p['gem_actor'], 1, on_yes=offer_primary, on_no=need_gem_ev, hint='hgem')

    # Swoon over 3D dish -> proceed directly into gemstone check!
    swoon_ev, _ = fb.add_talk_pages(actor_name, dl['swoon'], nxt=chk_gem, close_last=False, hint='swn')

    # Dish NOT yet shown in 3D: check if it's in Linkle's pouch so we tell her to hold/place it!
    hold_it_ev, _ = fb.add_talk_pages(actor_name, dl['hold_it'], nxt=None, close_last=True, hint='hld')
    greet_ev, _ = fb.add_talk_pages(actor_name, dl['greet'], nxt=None, close_last=True, hint='grt')
    chk_pouch_dish = fb.add_has_item(p['dish_actor'], 1, on_yes=hold_it_ev, on_no=greet_ev, hint='hdsh')

    chk_dish_shown = fb.add_check_flag(flag_dish, on_true=swoon_ev, on_false=chk_pouch_dish, hint='cdsh')
    chk_home = fb.add_check_flag(flag_home, on_true=home_time_sw, on_false=chk_dish_shown, hint='chom')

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

    # Create brand-new EventFlowMsg/<actor_name>.msbt
    entries = list(msbt_add.items())
    msg_files[f'EventFlowMsg/{actor_name}.msbt'] = build_msbt(msbt_hdr, msbt_nb, msbt_extras, entries)


def build_kass_eventflow(msbt_hdr, msbt_nb, msbt_extras, msg_files: dict):
    """If Linkle talks directly to Kass on the Flight Range before the big reveal!"""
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
    init_ev = fb.add_subflow(
        'InitTalk', 'InitTalk',
        {'Arg_Turn': 0, 'Arg_Greeting': 'FollowAISchedule'},
        nxt=say_ev, hint='init'
    )
    ep = EntryPoint('Talk')
    ep.main_event = make_index(init_ev)
    flow.flowchart.entry_points.append(ep)

    template_ev = os.path.join(VAN_ROMFS, 'Event', 'Npc_OasisMilk_D.sbeventpack')
    dst_ev = os.path.join(BASE_STAGE, 'Event', f'{actor_name}.sbeventpack')
    create_clean_sbeventpack(template_ev, actor_name, flow, dst_ev)
    msg_files[f'EventFlowMsg/{actor_name}.msbt'] = build_msbt(msbt_hdr, msbt_nb, msbt_extras, list(msbt_add.items()))


# ==============================================================================
# 5. Map Placement Helpers (aoc/0010/Map/MainField/<Unit>/<Unit>_Static.smubin)
# ==============================================================================
def make_npc_map_objects(npc_name: str, unique_seed: str, pos, rot: float,
                         create_flag: str, delete_flag: str = None):
    """Build AnchorAction1 + Npc_Poly_* + LinkTagAnd(Create) [+ LinkTagAnd(Delete)]."""
    x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
    npc_id = u32_hash(f'{unique_seed}_npc')
    anc_id = u32_hash(f'{unique_seed}_anc')
    cre_id = u32_hash(f'{unique_seed}_cre')

    anchor = oead.byml.Hash({
        '!Parameters': oead.byml.Hash({'GetUpDirection': 'None'}),
        'HashId': anc_id,
        'Rotate': oead.F32(rot),
        'SRTHash': oead.S32(0),
        'Translate': oead.byml.Array([oead.F32(x), oead.F32(y), oead.F32(z)]),
        'UnitConfigName': 'AnchorAction1',
    })

    npc_obj = oead.byml.Hash({
        '!Parameters': oead.byml.Hash({
            'TerritoryArea': oead.F32(0.0),
            'TraversePos': oead.byml.Hash({
                'X': oead.F32(x), 'Y': oead.F32(y), 'Z': oead.F32(z),
            }),
            'TraverseRadiusXZ': oead.F32(0.0),
        }),
        'HashId': npc_id,
        'LinksToObj': oead.byml.Array([
            oead.byml.Hash({
                'DefinitionName': 'Reference',
                'DestUnitHashId': anc_id,
            })
        ]),
        'Rotate': oead.F32(rot),
        'SRTHash': oead.S32(0),
        'Translate': oead.byml.Array([oead.F32(x), oead.F32(y), oead.F32(z)]),
        'UnitConfigName': npc_name,
    })

    cre_tag = oead.byml.Hash({
        '!Parameters': oead.byml.Hash({
            'IncrementSave': False,
            'MakeSaveFlag': oead.S32(0),
            'NoChangeSignal': False,
            'SaveFlag': create_flag,
            'SaveFlagOnOffType': oead.S32(0),
        }),
        'HashId': cre_id,
        'LinksToObj': oead.byml.Array([
            oead.byml.Hash({
                '!Parameters': oead.byml.Hash({'AppearFade': False}),
                'DefinitionName': 'Create',
                'DestUnitHashId': npc_id,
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
                'IncrementSave': False,
                'MakeSaveFlag': oead.S32(0),
                'NoChangeSignal': False,
                'SaveFlag': delete_flag,
                'SaveFlagOnOffType': oead.S32(0),
            }),
            'HashId': del_id,
            'LinksToObj': oead.byml.Array([
                oead.byml.Hash({
                    'DefinitionName': 'Delete',
                    'DestUnitHashId': npc_id,
                })
            ]),
            'SRTHash': oead.S32(0),
            'Translate': oead.byml.Array([oead.F32(x), oead.F32(y + 5.0), oead.F32(z)]),
            'UnitConfigName': 'LinkTagAnd',
        })
        objs.append(del_tag)
    return objs


def main():
    print('=== Building Polycule_House_Switch Mod (15 Partners + Purah + Kass Divorce!) ===')

    # Clean old staging dirs
    for d in (BASE_STAGE, DLC_STAGE):
        if os.path.exists(d):
            import shutil
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # ------------------------------------------------------------------
    # STEP A: GameData custom bool flags (45 flags) in Pack/Bootup.pack
    # ------------------------------------------------------------------
    print('\n[1/6] Adding 45 persistent GameData bool flags to Pack/Bootup.pack...')
    all_flags = []
    for p in PARTNERS:
        k = p['key']
        all_flags.extend([f'Poly_{k}_Date', f'Poly_{k}_DishShown', f'Poly_{k}_Home'])

    van_bootup_path = os.path.join(VAN_ROMFS, 'Pack', 'Bootup.pack')
    boot_sarc = oead.Sarc(open(van_bootup_path, 'rb').read())
    boot_w = oead.SarcWriter.from_sarc(boot_sarc)

    # Patch GameData/gamedata.ssarc -> /bool_data_2.bgdata
    gd_sarc = oead.Sarc(oead.yaz0.decompress(boot_sarc.get_file('GameData/gamedata.ssarc').data))
    gd_w = oead.SarcWriter.from_sarc(gd_sarc)
    bd2 = oead.byml.from_binary(bytes(gd_sarc.get_file('/bool_data_2.bgdata').data))
    existing_bd = {str(e['DataName']) for e in bd2['bool_data']}
    for fn in all_flags:
        if fn not in existing_bd:
            bd2['bool_data'].append(oead.byml.Hash({
                'DataName': fn,
                'DeleteRev': oead.S32(-1),
                'HashValue': s32_crc32(fn),
                'InitValue': oead.S32(0),
                'IsEventAssociated': False,
                'IsOneTrigger': False,
                'IsProgramReadable': True,
                'IsProgramWritable': True,
                'IsSave': True,
                'MaxValue': True,
                'MinValue': False,
                'ResetType': oead.S32(0),
            }))
    gd_w.files['/bool_data_2.bgdata'] = oead.byml.to_binary(bd2, big_endian=False, version=2)
    _, gd_bytes = gd_w.write()
    boot_w.files['GameData/gamedata.ssarc'] = oead.yaz0.compress(gd_bytes)

    # Patch GameData/savedataformat.ssarc -> /saveformat_3.bgsvdata
    sd_sarc = oead.Sarc(oead.yaz0.decompress(boot_sarc.get_file('GameData/savedataformat.ssarc').data))
    sd_w = oead.SarcWriter.from_sarc(sd_sarc)
    sf3 = oead.byml.from_binary(bytes(sd_sarc.get_file('/saveformat_3.bgsvdata').data))
    existing_sf = {str(e['DataName']) for e in sf3['file_list'][1]}
    for fn in all_flags:
        if fn not in existing_sf:
            sf3['file_list'][1].append(oead.byml.Hash({
                'DataName': fn,
                'HashValue': s32_crc32(fn),
            }))
    sd_w.files['/saveformat_3.bgsvdata'] = oead.byml.to_binary(sf3, big_endian=False, version=2)
    _, sd_bytes = sd_w.write()
    boot_w.files['GameData/savedataformat.ssarc'] = oead.yaz0.compress(sd_bytes)

    os.makedirs(os.path.join(BASE_STAGE, 'Pack'), exist_ok=True)
    _, boot_bytes = boot_w.write()
    open(os.path.join(BASE_STAGE, 'Pack', 'Bootup.pack'), 'wb').write(boot_bytes)
    print(f'  Added {len(all_flags)} flags to Bootup.pack ({len(boot_bytes):,} B)')

    # ------------------------------------------------------------------
    # STEP B: Load vanilla Bootup_USen.pack Msg_USen.product.ssarc
    # ------------------------------------------------------------------
    print('\n[2/6] Loading vanilla Msg_USen.product.ssarc...')
    van_usen_path = os.path.join(VAN_ROMFS, 'Pack', 'Bootup_USen.pack')
    usen_sarc = oead.Sarc(open(van_usen_path, 'rb').read())
    msg_sarc = oead.Sarc(oead.yaz0.decompress(usen_sarc.get_file('Message/Msg_USen.product.ssarc').data))
    msg_files = {f.name: bytes(f.data) for f in msg_sarc.get_files()}
    msbt_hdr, msbt_nb, msbt_extras = make_empty_msbt_template(msg_sarc)

    # ------------------------------------------------------------------
    # STEP C: Purah + 15 Vanilla NPC Intro Hooks
    # ------------------------------------------------------------------
    print('\n[3/6] Patching Purah & 15 vanilla NPC EventFlows...')
    build_purah(msg_files)
    for p in PARTNERS:
        build_vanilla_partner_hook(p, msg_files)
    print(f'  Patched all {len(PARTNERS)} vanilla NPC intro hooks!')

    # ------------------------------------------------------------------
    # STEP D: Clone 15 Npc_Poly_<Key> + Npc_Poly_Kass ActorPacks & EventFlows + ActorInfo + NPC.msbt
    # ------------------------------------------------------------------
    print('\n[4/6] Cloning 15 Npc_Poly_<Key> + Npc_Poly_Kass actors & EventFlows...')
    ref_ap = oead.Sarc(oead.yaz0.decompress(
        open(os.path.join(VAN_ROMFS, 'Actor', 'Pack', 'Npc_OasisMilk_D.sbactorpack'), 'rb').read()
    ))
    npc_baiprog_bytes = bytes(ref_ap.get_file('Actor/AIProgram/Npc.baiprog').data)

    # Load vanilla ActorInfo.product.sbyml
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
        # Ensure generous instSize & clean profile/bfres links
        old_sz = int(cloned.get('instSize', 40000))
        cloned['instSize'] = oead.S32(max(old_sz, 65536))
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

    # Clone Kass (Npc_Musician_001 -> Npc_Poly_Kass) playing accordion on the Flight Range!
    clone_actor_pack('Npc_Musician_001', 'Npc_Poly_Kass', npc_baiprog_bytes, wait_as='Act_Accordion')
    build_kass_eventflow(msbt_hdr, msbt_nb, msbt_extras, msg_files)
    register_actor_info('Npc_Musician_001', 'Npc_Poly_Kass')
    npc_msbt_add['Npc_Poly_Kass_Name'] = encode_msbt_plain('Kass')

    # Sort ActorInfo Hashes & Actors together by signed/unsigned hash order? BotW uses unsigned u32 order!
    paired = sorted(zip(ai_hashes, ai_actors), key=lambda x: int(x[0]) & 0xFFFFFFFF)
    ai_doc['Hashes'] = oead.byml.Array([h for h, _ in paired])
    ai_doc['Actors'] = oead.byml.Array([a for _, a in paired])
    os.makedirs(os.path.join(BASE_STAGE, 'Actor'), exist_ok=True)
    open(os.path.join(BASE_STAGE, 'Actor', 'ActorInfo.product.sbyml'), 'wb').write(
        oead.yaz0.compress(oead.byml.to_binary(ai_doc, big_endian=False, version=2))
    )

    # Update ActorType/NPC.msbt and write Bootup_USen.pack
    msg_files['ActorType/NPC.msbt'] = msbt_add_entries(msg_files['ActorType/NPC.msbt'], npc_msbt_add)
    msg_w = oead.SarcWriter(endian=oead.Endianness.Little)
    for k, v in msg_files.items():
        msg_w.files[k] = v
    _, msg_bytes = msg_w.write()

    usen_w = oead.SarcWriter.from_sarc(usen_sarc)
    usen_w.files['Message/Msg_USen.product.ssarc'] = oead.yaz0.compress(msg_bytes)
    _, usen_bytes = usen_w.write()
    open(os.path.join(BASE_STAGE, 'Pack', 'Bootup_USen.pack'), 'wb').write(usen_bytes)
    print(f'  Registered 16 actors in ActorInfo & wrote Bootup_USen.pack ({len(usen_bytes):,} B)')

    # ------------------------------------------------------------------
    # STEP E: Map Placements in DLC1 (01007EF00011F001/romfs/Map/MainField/<Unit>/<Unit>_Static.smubin)
    # ------------------------------------------------------------------
    print('\n[5/6] Placing 15 date spots (+ Kass on Flight Range!) & 15 Polycule House residents...')
    unit_additions = {}  # unit -> list of BYML Objs

    for p in PARTNERS:
        key = p['key']
        actor_name = f'Npc_Poly_{key}'
        flag_date = f'Poly_{key}_Date'
        flag_home = f'Poly_{key}_Home'

        # 1. Romantic date spot (Create on Date, Delete on Home)
        du = p['date_unit']
        unit_additions.setdefault(du, []).extend(
            make_npc_map_objects(
                actor_name, f'poly_date_{key}',
                p['date_pos'], p['date_rot'],
                create_flag=flag_date, delete_flag=flag_home
            )
        )

        # 2. Linkle's Polycule House resident spot in I-7 (Create on Home)
        lx, ly, lz, lrot = p['house_local']
        wx, wy, wz, wrot = house_local_to_world(lx, ly, lz, lrot)
        unit_additions.setdefault('I-7', []).extend(
            make_npc_map_objects(
                actor_name, f'poly_home_{key}',
                (wx, wy, wz), wrot,
                create_flag=flag_home, delete_flag=None
            )
        )
        print(f"  {p['name']:8s} date={du} {p['date_pos']}  |  home=I-7 ({wx:.2f}, {wy:.2f}, {wz:.2f})")

    # Place Kass at Flight Range (B-2) for Amali's walk-in & divorce scene!
    unit_additions.setdefault(KASS_WALKIN_SPOT['unit'], []).extend(
        make_npc_map_objects(
            'Npc_Poly_Kass', 'poly_date_kass_walkin',
            KASS_WALKIN_SPOT['pos'], KASS_WALKIN_SPOT['rot'],
            create_flag='Poly_Amali_Date', delete_flag='Poly_Amali_Home'
        )
    )
    print(f"  Kass     walk-in={KASS_WALKIN_SPOT['unit']} {KASS_WALKIN_SPOT['pos']} (Amali divorce scene!)")

    for unit, new_objs in sorted(unit_additions.items()):
        src_map = os.path.join(VAN_AOC1, 'Map', 'MainField', unit, f'{unit}_Static.smubin')
        doc = oead.byml.from_binary(oead.yaz0.decompress(open(src_map, 'rb').read()))
        for obj in new_objs:
            doc['Objs'].append(obj)
        dst_map = os.path.join(DLC_STAGE, 'Map', 'MainField', unit, f'{unit}_Static.smubin')
        os.makedirs(os.path.dirname(dst_map), exist_ok=True)
        open(dst_map, 'wb').write(oead.yaz0.compress(oead.byml.to_binary(doc, big_endian=False, version=2)))
    print(f'  Patched {len(unit_additions)} MainField Static.smubin units: {sorted(unit_additions.keys())}')

    # ------------------------------------------------------------------
    # STEP F: Zip into Polycule_House_Switch.zip
    # ------------------------------------------------------------------
    print('\n[6/6] Packaging Polycule_House_Switch.zip...')
    if os.path.exists(ZIP_OUT):
        os.remove(ZIP_OUT)
    file_count = 0
    with zipfile.ZipFile(ZIP_OUT, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for dp, _, fns in os.walk(STAGE_ROOT):
            for fn in sorted(fns):
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, STAGE_ROOT).replace('\\', '/')
                zf.write(full, rel)
                file_count += 1
    print(f'  DONE! Wrote {ZIP_OUT} ({file_count} files, {os.path.getsize(ZIP_OUT):,} bytes)')


if __name__ == '__main__':
    main()
