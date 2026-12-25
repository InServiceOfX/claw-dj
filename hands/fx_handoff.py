"""Explicit combo1 handoff for legacy full plans and their exact-event auditions.

Experimental: native deadlines can still abort on GUI/control stalls. No fallback,
recording, source substitutes or inference of human backbeat/listening approval.
"""
from contextlib import contextmanager, nullcontext
import json
import math
import select
import time
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from hands import pitch_play as pp
from hands.fx_combos import preflight_effects

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/'core-rust/target/release/clawdj'
# One reserved Echo serves every combo1 exit of a run. The bound keeps the start-up source checks short.
MAX_COMBO_EVENTS=12
DEFAULTS=dict(entry_after_fade=False,incoming_lead_beats=0.,incoming_fade_beats=None,crossfade_start_beats=0.,crossfade_beats=None,outgoing_hold_beats=0.,phase_lock=False,tempo_lock=False,wet=.5,feedback=.35,echo_beats=.75,filter_peak=.65,effect_start_beat=16.,filter_rise_beats=8.,tail_beats=2.,max_late_seconds=.05,unit=2,slot=3,band_out_start_beat=None,band_out_beats=None)
# The two fields of a voice carry-over. They go to the native player only when set, so a player built before them still
# runs every other handoff.
VOICE_FIELDS=('band_out_start_beat','band_out_beats')


def config(event):
    raw=event.get('fx_combo')
    if not isinstance(raw,dict) or raw.get('name')!='echo_high_pass':
        raise ValueError('Unknown/missing transition FX combo; only echo_high_pass is implemented')
    if set(raw)-set(DEFAULTS)-{'name','effects_xml'}:
        raise ValueError('Unknown combo1 config fields')
    c={**DEFAULTS,**raw}
    if not isinstance(c.get('effects_xml'),str) or not c['effects_xml']:
        raise ValueError('Explicit current effect manifest path required')
    if type(c['entry_after_fade']) is not bool:raise ValueError('entry_after_fade must be boolean')
    if type(c['phase_lock']) is not bool:raise ValueError('phase_lock must be boolean')
    if type(c['tempo_lock']) is not bool:raise ValueError('tempo_lock must be boolean')
    if c['tempo_lock'] and not c['phase_lock']:raise ValueError('Tempo lock comes with the beat lock')
    moves=set(event.get('moves') or [])
    if c['entry_after_fade']:
        if event.get('technique')!='echo_filter_exit' or moves-{'eq_restore'}:
            raise ValueError('Separated exit forbids sync/key/crossfade overlap moves')
    elif event.get('technique')!='smooth_blend' or moves-{'sync','crossfade','eq_restore'} or 'sync' not in moves:
        raise ValueError('Combo1 needs a plain gentle sync/crossfade; conflicting moves refused')
    for key in ('incoming_bpm_target','incoming_pitch_semitones','pitch_adjust_semitones','incoming_nudge_ms','backbeat_start','keep_outgoing_live','keep_blend_tempo','landing_seconds','outgoing_level','bed_loop_beats','outgoing_loop_beats'):
        if event.get(key):raise ValueError(f'Combo1 cannot silently ignore {key}')
    for key in ('from_deck','to_deck'):
        if type(event.get(key)) is not int or event[key] not in (1,2):raise ValueError('Combo1 needs legacy decks1/2')
    if event['from_deck']==event['to_deck']:raise ValueError('Combo1 needs TWO decks')
    for key in ('from_track_id','to_track_id'):
        if not isinstance(event.get(key),str) or not event[key]:raise ValueError(f'Missing original {key}')
    for key,lo,hi in [('wet',0,.75),('feedback',0,.65),('filter_peak',.5,.85),('effect_start_beat',-32,64),('filter_rise_beats',1,64),('tail_beats',1,4),('max_late_seconds',.005,.05)]:
        pp.number(c[key],key,lo,hi)
    pp.number(c['incoming_lead_beats'],'incoming lead',0,48)
    pp.number(c['outgoing_hold_beats'],'outgoing hold',0,32)
    # The Echo may come on while the outgoing is still held at full, so it is fed a full-level deck; never before the handoff itself.
    if c['effect_start_beat']<-c['outgoing_hold_beats']:raise ValueError('FX starts before the handoff anchor; hold the outgoing that long or start the effect later')
    if c['incoming_fade_beats'] is not None:pp.number(c['incoming_fade_beats'],'incoming fade',16,64)
    pp.number(c['crossfade_start_beats'],'crossfade start',0,64)
    if c['crossfade_beats'] is not None:
        pp.number(c['crossfade_beats'],'crossfade duration',16,64)
        if c['crossfade_start_beats']>event['transition_beats']:raise ValueError('Crossfade starts after outgoing fade')
    elif c['crossfade_start_beats']:
        raise ValueError('Crossfade start requires crossfade duration')
    if not c['entry_after_fade'] and (c['incoming_lead_beats'] or c['incoming_fade_beats'] is not None or c['crossfade_beats'] is not None or c['outgoing_hold_beats'] or c['phase_lock'] or c['tempo_lock']):
        raise ValueError('Entry controls require channel-fader exit mode')
    for key,hi in [('unit',4),('slot',3)]:
        if type(c[key]) is not int or not 1<=c[key]<=hi:raise ValueError(f'Invalid {key}')
    pp.number(c['echo_beats'],'echo beats',.25,1)
    if c['echo_beats'] not in (.25,.5,.75,1):raise ValueError('Invalid echo beats')
    beats=pp.number(event.get('transition_beats'),'blend beats',16,64)
    # The incoming never starts before the anchor: a lead longer than the exit needs the outgoing held at full first.
    if c['incoming_lead_beats']>beats+c['outgoing_hold_beats']:raise ValueError('Incoming lead starts before the handoff anchor; hold the outgoing or shorten the lead')
    # The lock follows the outgoing deck, so it needs both decks playing: an overlapped entry.
    if c['phase_lock'] and c['incoming_lead_beats']<1:raise ValueError('Beat lock needs an overlapped entry (incoming lead of at least one beat)')
    if c['effect_start_beat']+c['filter_rise_beats']>beats:raise ValueError('FX rise exceeds handoff')
    # Voice carry-over: the outgoing plays its separated copy, and its drums, bass and music leave before its voice does.
    start,length=(c[k] for k in VOICE_FIELDS)
    if (start is None)!=(length is None):raise ValueError('A voice carry-over needs both band_out_start_beat and band_out_beats')
    if length is not None:
        pp.number(start,'band exit start',-32,64);pp.number(length,'band exit length',4,32)
        if not c['entry_after_fade']:raise ValueError('A voice carry-over requires channel-fader exit mode')
        if start<-c['outgoing_hold_beats'] or start+length>beats:raise ValueError('The band exit lies outside the handoff')
        if start<beats-c['incoming_lead_beats']:raise ValueError('The drums and bass would leave before the next song starts')
        if not isinstance(event.get('from_stem_file'),str) or not event['from_stem_file']:raise ValueError('A voice carry-over needs from_stem_file, the separated copy of the outgoing song')
    elif event.get('from_stem_file'):raise ValueError('from_stem_file is only used by a voice carry-over')
    pp.number(event.get('incoming_cue_seconds'),'incoming cue',0,86400)
    target=pp.number(event.get('outgoing_anchor_seconds'),'outgoing anchor',0,86400)
    grid=event.get('outgoing_phase_anchor') or {}
    bpm=pp.number(grid.get('grid_bpm'),'grid bpm',40,200)
    first=pp.number(grid.get('first_beat_seconds'),'first tick',0,60)
    beat=pp.number(grid.get('planned_anchor_beat_index'),'anchor beat',0,100000)
    if abs(first+beat*60/bpm-target)>.001:raise ValueError('Outgoing FX source anchor/grid disagree')
    return c


def played_file(event,key):
    """The file a side really plays: the original, or for a voice carry-over the current separated copy of it."""
    original=Path(event[key]).expanduser().resolve()
    if key!='from_track_id' or not event.get('from_stem_file'):return original
    from brain import stem_separation
    record=stem_separation.load_record(str(event[key])) or {}
    if record.get('stem_file')!=event['from_stem_file']:
        raise ValueError(f"No current separated copy of {original.stem}; make it with: python -m brain.stem_separation make '{event[key]}'")
    return Path(record['stem_file'])


def sources(event):
    result=[]
    for key in ('from_track_id','to_track_id'):
        path=Path(event[key]).expanduser().resolve();played=played_file(event,key)
        duration,sr=pp.probe_source(played)
        pp.validate_region(0,duration,pp.source_notes(path))
        result.append((path,duration,sr,pp.digest(played)))
    return result


def validate_events(events):
    selected=[e for e in events if 'fx_combo' in e]
    if len(selected)>MAX_COMBO_EVENTS:raise ValueError(f'At most {MAX_COMBO_EVENTS} combo1 exits per session')
    if selected:
        configs=[config(e) for e in selected]
        for key in ('unit','slot','effects_xml','feedback','echo_beats'):
            if any(c[key]!=configs[0][key] for c in configs):raise ValueError('Sequential exits must share the verified reserved Echo recipe')
    for event in events:
        if 'fx_combo' not in event:continue
        if event.get('op')!='transition':raise ValueError('fx_combo is only valid on a transition')
        c=config(event)
        if c['unit']==2 and any(e is not event and ('echo_out_exit' in (e.get('moves') or []) or e.get('style')=='echo_tease_drop') for e in events):
            raise ValueError('Another event uses the reserved Echo unit; refuse to change its behavior')
        if not Path(c['effects_xml']).expanduser().is_file():raise ValueError('Current effect manifest missing')
        a,b=sources(event)
        bpm=pp.number(event.get('outgoing_bpm'),'outgoing bpm',40,200)
        horizon=(timeline_beats(event,c)+2)*60/bpm+c['max_late_seconds']
        if event['outgoing_anchor_seconds']+horizon>=a[1] or event['incoming_cue_seconds']+horizon>=b[1]:
            raise ValueError('Combo1 source/anchor lacks blend, tail and safety margin')
        for note,original in zip((event.get('outgoing_dj_notes',''),event.get('incoming_dj_notes','')),(a,b)):
            pp.validate_region(0,original[1],note)


def timeline_beats(event,c):
    beats=event['transition_beats']
    return c['outgoing_hold_beats']+max(beats+c['tail_beats'],beats-c['incoming_lead_beats']+(c['incoming_fade_beats'] or beats),c['crossfade_start_beats']+(c['crossfade_beats'] or 0)) if c['entry_after_fade'] else beats+c['tail_beats']


def fader_gains(event,c,t):
    """The two channel-fader gains (outgoing, incoming) t beats after the handoff starts; channel-fader exit mode."""
    beats=float(event['transition_beats']);hold=float(c.get('outgoing_hold_beats') or 0)
    start=hold+beats-float(c.get('incoming_lead_beats') or 0);fade=float(c.get('incoming_fade_beats') or beats)
    return (1. if t<=hold else max(0.,1-(t-hold)/beats)),min(1.,max(0.,(t-start)/fade))


def effect_description(event,c):
    """Where the Echo and the high-pass switch on, and where the two faders stand at that moment.

    Mixxx feeds a deck's Echo from behind its channel fader, so how loud the Echo can be follows the outgoing
    fader at switch-on, and how exposed it is follows the incoming fader.
    """
    start=float(c['effect_start_beat']);hold=float(c.get('outgoing_hold_beats') or 0)
    count=lambda n:f"{n:g} beat{'' if n==1 else 's'}"
    where=f"{count(-start)} before the outgoing fade starts" if start<0 else 'as the outgoing fade starts' if start==0 else f"{count(start)} into the outgoing fade"
    text=f"Echo and high-pass switch on {where}"
    if c.get('entry_after_fade'):
        a,b=fader_gains(event,c,hold+start)
        text+=f", with the outgoing fader at {a*100:.0f}% and the incoming at {b*100:.0f}%"
    return text+f"; wet {c['wet']:g}, feedback {c['feedback']:g}, repeats {c['echo_beats']:g} beat apart, high-pass up over {count(c['filter_rise_beats'])}, {count(c['tail_beats'])} of tail"


def outgoing_gain(event,c,t):
    """How much of the outgoing song still sounds t beats after the handoff starts, as a gain on the whole song.

    The channel fader, and in a voice carry-over the drums, bass and music leaving before it. `from_voice_level_db` is
    the voice's measured loudness against the whole song; the parts are added as unrelated material.
    """
    fader=fader_gains(event,c,t)[0]
    if c.get('band_out_beats') is None:return fader
    left=1-min(1.,max(0.,(t-float(c.get('outgoing_hold_beats') or 0)-c['band_out_start_beat'])/c['band_out_beats']))
    voice=min(1.,10**(float(event.get('from_voice_level_db') or -6.)/10))
    return fader*math.sqrt(voice+(1-voice)*left*left)


def voice_description(event,c):
    """When the outgoing's drums, bass and music leave and how long its voice stays; '' without a voice carry-over."""
    if c.get('band_out_beats') is None:return ''
    gone=float(event['transition_beats'])-c['band_out_start_beat']
    alone=gone-c['band_out_beats'];b=fader_gains(event,c,float(c.get('outgoing_hold_beats') or 0)+c['band_out_start_beat']+c['band_out_beats'])[1]
    return (f"The outgoing's drums, bass and music leave over {c['band_out_beats']:g} beats, starting {gone:g} beats before it is gone; "
            f"its voice is alone over the new song for the last {alone:g} beats (the incoming's fader is then at {b*100:.0f}%)")


def level_range(event,c):
    """Estimated combined level of the two channel faders while the outgoing leaves.

    Returns (lowest dB, beat of the lowest, highest dB) against one deck at full,
    or None for the legacy crossfader mode. It adds the two fader gains as
    unrelated material (power sum) and leaves out the Echo, the filter and the
    songs' own loudness, so it compares recipes; it is not a loudness measurement.
    A lowest of -60 means a silent gap between the two songs.
    """
    if not c.get('entry_after_fade'):return None
    beats=float(event['transition_beats']);hold=float(c.get('outgoing_hold_beats') or 0)
    lowest=(math.inf,0.);highest=-math.inf
    for i in range(int(round((hold+beats)*4))+1):
        t=i/4
        a,b=outgoing_gain(event,c,t),fader_gains(event,c,t)[1]
        db=max(-60.,10*math.log10(a*a+b*b)) if a*a+b*b>0 else -60.
        if db<lowest[0]-1e-9:lowest=(db,t)
        highest=max(highest,db)
    return round(lowest[0],1),lowest[1],round(highest,1)


def entry_description(event,c):
    fade=c.get('incoming_fade_beats') or event['transition_beats']
    lead=c.get('incoming_lead_beats',0);hold=c.get('outgoing_hold_beats',0)
    leaving=f"{event['transition_beats']}beat EXIT"+(f" after {hold:g}beat{'' if hold==1 else 's'} held at full" if hold else '')
    lock=('; one-time tempo and beat lock to the outgoing grid' if c.get('tempo_lock') else '; one-time beat lock to the outgoing grid') if c.get('phase_lock') else ''
    base=(f"{leaving}; incoming lead{lead:g}beats (INTENTIONAL foreground overlap), {fade:g}beat rise{lock}" if lead else f"{leaving} then {fade:g}beat clean fade-in, NO foreground overlap") if c.get('entry_after_fade') else f"{event['transition_beats']}beat overlap (legacy)"
    return base + (f"; automatic crossfader start {c['crossfade_start_beats']:g} beats, duration {c['crossfade_beats']:g} beats; channel gains also apply" if c.get('crossfade_beats') is not None else '')


def cleanup_control(api):
    # Never consume a pending pre-interrupt reply as a cleanup acknowledgement.
    fresh=getattr(api,'fresh',None)
    return fresh(timeout_s=3) if callable(fresh) else nullcontext(api)


def manifest_signature(path):
    # Compare identity-bearing state, not saved rack settings: Mixxx may persist
    # our temporary unit during a long ride without changing the selector list.
    path=Path(path).expanduser();root=ET.parse(path).getroot()
    visible=tuple((e.findtext('Id'),e.findtext('BackendType')) for e in root.findall('./VisibleEffects/Effect'))
    quick=tuple(root.findtext(f"./QuickEffectChains/ChainPresetName[@group='[Channel{d}]']") for d in (1,2))
    return visible,quick,pp.digest(path.parent/'effects/chains/Filter.xml')


def ui_labels():
    # While a deck plays, and for about 2 s after it stops, Mixxx titles its window "<song> | Mixxx". A run started
    # right after another one found no window called just "Mixxx" and lost its combos (2026-12-24).
    window='(first window whose name is "Mixxx" or name ends with "| Mixxx")'
    return subprocess.check_output(['osascript','-e',f'tell application "System Events" to tell process "Mixxx" to get name of menu buttons of splitter group 1 of group 1 of {window}'],text=True,timeout=5).strip().split(', ')


def child_execute(score,port,gate):
    # Stage ALL native readbacks before the beat, then calibrate clocks over an
    # otherwise idle local pipe. GUI/network stalls never reset the source epoch.
    child=subprocess.Popen([str(BINARY),'fx-handoff','--live','--arm','--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def send(value):
        child.stdin.write(json.dumps(value,allow_nan=False)+'\n');child.stdin.flush()
    def receive():
        if not select.select([child.stdout],[],[],10)[0]:raise RuntimeError('Native arming response timed out')
        line=child.stdout.readline()
        if not line:raise RuntimeError('Native handoff refused preparation; see its error above')
        return json.loads(line)
    try:
        send(score)
        if receive()!={'ready':True}:raise RuntimeError('Unexpected native READY response')
        before=time.monotonic();send({'op':'clock'})
        reply=receive();after=time.monotonic()
        if after-before>.01:raise RuntimeError('Clock calibration RTT >10ms; refusing uncertain source epoch')
        native_clock=reply.get('clock_seconds')
        if type(native_clock) not in (float,int) or not math.isfinite(native_clock):raise RuntimeError('Invalid native clock reply')
        offset=(before+after)/2-native_clock
        print('  COMBO1 ARMED before source gate (not FX-active yet)',flush=True)
        epoch=gate()-offset
        send({'epoch':epoch});child.stdin.close()
        child.wait(timeout=240)
        if child.returncode:raise RuntimeError(f'Combo1 source-anchored scheduler exited {child.returncode}; no legacy fallback')
    finally:
        if child.poll() is None:
            child.terminate()
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        for stream in (child.stdin,child.stdout):
            if stream and not stream.closed:stream.close()


class Session:
    def __init__(self,api,event,port):
        self.api,self.event,self.port=api,event,port
        self.c=config(event);self.originals=sources(event)
        self.u=f"[EffectRack1_EffectUnit{self.c['unit']}]"
        self.e=f"[EffectRack1_EffectUnit{self.c['unit']}_Effect{self.c['slot']}]"
        self.events=[event];self.prepared_sources=[self.originals]
        self.saved=[];self.owned=False
    def enter(self):
        api,c=self.api,self.c
        if api.capabilities().get('timing_thread')!='dedicated':
            raise ValueError('Combo1 requires the rebuilt Mixxx dedicated control worker; the old GUI-thread API cannot meet these deadlines. Stop/reopen the patched build, not another audition retry.')
        if api.get('[AutoDJ]','enabled')!=0 or any(api.get(f'[Channel{d}]','play')!=0 for d in range(1,5)):
            raise ValueError('Stop all decks and AutoDJ before experimental full plan/preview; no takeover')
        for s in range(1,4):
            g=f"[EffectRack1_EffectUnit{c['unit']}_Effect{s}]"
            if api.get(g,'loaded')!=0 or api.get(g,'enabled')!=0:raise ValueError('Combo1 reserved unit must start EMPTY; no effect replacement')
        path=Path(c['effects_xml']).expanduser();root=ET.parse(path).getroot()
        visible=[(e.findtext('Id'),e.findtext('BackendType')) for e in root.findall('./VisibleEffects/Effect')]
        echo=visible.index(('org.mixxx.effects.echo','Built-In'))+1
        filt=visible.index(('org.mixxx.effects.filter','Built-In'))+1
        chain=ET.parse(path.parent/'effects/chains/Filter.xml').getroot()
        if [e.findtext('Id') for e in chain.findall('./Effects/Effect')]!=['org.mixxx.effects.filter'] or chain.findtext('SuperParameterValue')!='0.5' or not any(p.findtext('Id')=='hpf' and p.findtext('LinkType')=='LINKED_RIGHT' for p in chain.findall('./Effects/Effect/Parameters/Parameter')):
            raise ValueError('Native neutral/right-HPF Filter preset unverified')
        for d in (self.event['from_deck'],self.event['to_deck']):
            mapping=root.find(f"./QuickEffectChains/ChainPresetName[@group='[Channel{d}]']")
            if mapping is None or mapping.text!='Filter' or api.get(f'[QuickEffectRack1_[Channel{d}]_Effect1]','loaded_effect')!=filt:
                raise ValueError('Current QuickFilter identity/list order unverified')
        for d in (self.event['from_deck'],self.event['to_deck']):
            for unit in range(1,5):
                if unit==c['unit']:continue
                group=f'[EffectRack1_EffectUnit{unit}]'
                if api.get(group,'enabled')==1 and api.get(group,f'group_[Channel{d}]_enable')==1:
                    if any(api.get(f'{group[:-1]}_Effect{sl}]','loaded')==1 and api.get(f'{group[:-1]}_Effect{sl}]','enabled')==1 for sl in range(1,4)):
                        raise ValueError('Competing routed FX would violate the A-only/clean-B handoff')
        routes=[]
        for count_key,prefix in [('num_decks','Channel'),('num_samplers','Sampler'),('num_microphones','Microphone'),('num_auxiliaries','Auxiliary')]:
            count=api.get('[Master]',count_key)
            if not math.isfinite(count) or int(count)!=count or not 0<=count<=64:raise ValueError('Invalid channel inventory')
            routes += ['[Microphone]' if prefix=='Microphone' and n==1 else f'[{prefix}{n}]' for n in range(1,int(count)+1)]
        routes+=['[Master]','[Headphone]']
        keys=[(self.u,k) for k in ['mix','mix_mode','enabled']]+[(self.u,f'group_{r}_enable') for r in routes]
        keys += [(self.e,'loaded_effect')]+[(f"[EffectRack1_EffectUnit{c['unit']}_Effect{s}]",'enabled') for s in range(1,4)]
        self.saved=[(g,k,api.get(g,k)) for g,k in keys]
        if any(not math.isfinite(v) for _,_,v in self.saved):raise ValueError('Invalid FX snapshot')
        self.echo_index,self.filter_index=echo,filt
        self.manifest_hash=manifest_signature(path)
        self.owned=True
        api.set(self.u,'mix',0)
        for r in routes:api.set(self.u,f'group_{r}_enable',0)
        api.set(self.e,'loaded_effect',echo)
        if api.get(self.e,'loaded')!=1 or api.get(self.e,'loaded_effect')!=echo or ui_labels().count('Echo')!=1:
            raise ValueError('Runtime UI Echo identity not verified')
        api.set(self.e,'enabled',1);api.set(self.u,'enabled',1);api.set(self.u,'mix_mode',0)
        for k,v in [('parameter1',c['echo_beats']),('parameter2',c['feedback']),('parameter3',0),('parameter4',1),('button_parameter1',1),('button_parameter2',0)]:api.set(self.e,k,v)
        preflight_effects(api,dict(combo='echo_high_pass',deck=self.event['from_deck'],unit=c['unit'],slot=c['slot']),['echo','filter','post_fader'])
        print('  COMBO1 session prepared: verified Echo/Filter, reserved unit dry/unrouted until target; source originals checked',flush=True)
    def close(self):
        if not self.owned:return
        with cleanup_control(self.api) as api:
            self._close(api)
    def _close(self,api):
        errors=[]
        values=[(self.u,'mix',0),(self.e,'clear',1),(self.e,'clear',0)]
        values += [(g,k,v) for g,k,v in self.saved if k not in ('mix','loaded_effect')]
        values += [(g,k,v) for g,k,v in self.saved if k in ('loaded_effect','mix')]
        for g,k,v in values:
            try:api.set(g,k,v)
            except Exception as e:errors.append(f'{g},{k}: {e}')
        for g,k,v in self.saved:
            try:
                actual=api.get(g,k)
                if not math.isfinite(actual) or abs(actual-v)>1e-6:errors.append(f'Unrestored {g},{k}')
            except Exception as e:errors.append(str(e))
        if errors:raise RuntimeError('Combo1 FX cleanup errors: '+'; '.join(errors))
        print('  COMBO1 FX session restored (native clear); full-plan other FX routing unchanged',flush=True)


@contextmanager
def session_for_events(api,events,port):
    selected=[e for e in events if 'fx_combo' in e]
    if not selected:yield;return
    validate_events(events)
    session=Session(api,selected[0],port)
    session.events=selected
    session.prepared_sources=[session.originals]+[sources(e) for e in selected[1:]]
    try:
        session.enter();api._combo1_handoff=session
        yield
    finally:
        api._combo1_handoff=None
        session.close()


def perform(api,event,port,keep_outgoing_on_refusal=False):
    # keep_outgoing_on_refusal: asked for only by a long set that carries on. A handoff refused BEFORE its
    # native timeline got an epoch has changed nothing audible, so the outgoing may keep playing for a plain blend.
    from hands import run_mix_plan as runner
    session=getattr(api,'_combo1_handoff',None)
    if session is None or event not in session.events:raise ValueError('Combo1 handoff requires its prepared full-plan session')
    originals=session.prepared_sources[session.events.index(event)]
    c=config(event);out=f"[Channel{event['from_deck']}]";inc=f"[Channel{event['to_deck']}]"
    f=f'[QuickEffectRack1_{out}]'
    if (api.get(session.e,'loaded_effect')!=session.echo_index
            or api.get(f'[QuickEffectRack1_{out}_Effect1]','loaded_effect')!=session.filter_index
            or manifest_signature(c['effects_xml'])!=session.manifest_hash):
        raise ValueError('Prepared Echo/Filter identity or visible manifest changed')
    for key,(path,duration,sr,sha) in zip(('from_track_id','to_track_id'),originals):
        pp.validate_region(0,duration,pp.source_notes(path))
        if pp.digest(played_file(event,key))!=sha:raise ValueError('Original changed since combo1 preflight')
    if api.get(out,'play')!=1 or api.get(inc,'play')!=0:raise ValueError('Expected outgoing playing/incoming paused for combo1')
    if any(api.get(g,'loop_enabled')!=0 for g in (out,inc)):raise ValueError('Do not combine combo1 handoff with existing loops')
    if any(api.get(g,'volume')!=1 or api.get(g,'mute')!=0 for g in (out,inc)):
        raise ValueError('Combo1 expects the runner\'s neutral loaded channel gains/mutes')
    parts=[f"[Channel{event['from_deck']}_Stem{n}]" for n in range(1,5)] if c['band_out_beats'] is not None else []
    if parts and api.get(out,'stem_count')!=4:raise ValueError('The outgoing deck does not hold a separated song, so its drums and bass cannot leave before its voice')
    if any(api.get(g,'volume')!=1 or api.get(g,'mute')!=0 for g in parts):raise ValueError('A voice carry-over expects all four parts of the outgoing song at full')
    saved=[(g,k,api.get(g,k)) for g in parts for k in ('volume','mute')]
    for g in (out,inc):
        saved += [(g,k,api.get(g,k)) for k in ['volume','mute','quantize','loop_enabled','loop_start_position','loop_end_position']+(['orientation'] if c['incoming_lead_beats'] or c['crossfade_beats'] is not None else [])]
    saved += [(f,k,api.get(f,k)) for k in ['enabled','super1']]
    if any(not math.isfinite(v) for _,_,v in saved):raise ValueError('Invalid deck snapshot')
    if c['incoming_lead_beats'] or c['crossfade_beats'] is not None:
        for g,k,v in saved:
            if k=='orientation' and v not in (1,0 if g=='[Channel1]' else 2):
                raise ValueError('Early entry requires normal left/right or center deck orientation; no custom routing takeover')
    if c['crossfade_beats'] is not None and api.get('[Master]','crossfader')!=(-1 if event['from_deck']==1 else 1):
        raise ValueError('Automatic crossfade requires crossfader on outgoing side before routing changes')
    if c['phase_lock']:
        # The lock is one 0 -> 1 press of the deck's phase-sync button; a held button would not fire.
        held=api.get(inc,'beatsync_phase')
        if held!=0:raise ValueError('Beat lock button is already held on the incoming deck; release it first')
        saved.append((inc,'beatsync_phase',held))
    if c['tempo_lock']:
        # One tempo match for the overlap. The incoming keeps that tempo when the handoff ends; the runner glides it
        # back to its own, as it does after any synced blend (settle_rate).
        held=api.get(inc,'beatsync_tempo')
        if held!=0:raise ValueError('Tempo lock button is already held on the incoming deck; release it first')
        saved.append((inc,'beatsync_tempo',held))
    score={k:c[k] for k in DEFAULTS if k not in VOICE_FIELDS or c[k] is not None}
    score.update(from_deck=event['from_deck'],to_deck=event['to_deck'],beats=event['transition_beats'],bpm=api.get(out,'bpm'))
    # Metadata probes ran before the long ride; decoder values are authoritative now.
    for prefix,g,original in [('out',out,originals[0]),('in',inc,originals[1])]:
        d=api.get(g,'duration');sr=api.get(g,'track_samplerate')
        if not math.isfinite(d) or not math.isfinite(sr) or abs(d-original[1])>.1 or abs(sr-original[2])>.1:raise ValueError('Loaded decoder differs from original preflight')
        score[prefix+'_duration']=d;score[prefix+'_sr']=sr
        score[prefix+'_loop_end']=(math.floor(d*sr)-2)*2
    score['in_cue']=event['incoming_cue_seconds']
    if abs(api.get(inc,'playposition')*score['in_duration']-score['in_cue'])>.03:raise ValueError('Incoming cue changed; no guessed repair')
    horizon=(timeline_beats(event,c)+2)*60/score['bpm']+c['max_late_seconds']
    if api.get(out,'playposition')*score['out_duration']+horizon>=score['out_duration']:raise ValueError('Outgoing source lacks handoff/tail margin')
    subprocess.run([str(BINARY),'fx-handoff'],input=json.dumps(score,allow_nan=False),text=True,capture_output=True,check=True,timeout=10)
    owned=False;success=False;passed=[]
    try:
        owned=True
        for prefix,g in [('out',out),('in',inc)]:
            for k,v in [('quantize',0),('loop_start_position',0),('loop_end_position',score[prefix+'_loop_end']),('loop_enabled',1)]:api.set(g,k,v)
        # Mixxx follows a PAUSED deck parked on its own beat-snapped cue or intro marker to the marker's raw place when
        # quantize goes off (CueControl::quantizeChanged). Park the incoming on the authored cue again: it is paused and
        # about to be at gain 0, quantize is now off so it stays, and the native prepare still verifies it within 30 ms.
        api.set(inc,'playposition',score['in_cue']/score['in_duration'])
        if c['entry_after_fade']:api.set(inc,'volume',0)
        if c['crossfade_beats'] is not None:
            for g in (out,inc):api.set(g,'orientation',0 if g=='[Channel1]' else 2)
        elif c['incoming_lead_beats']:
            for g in (out,inc):api.set(g,'orientation',1)
        api.set(f,'enabled',1);api.set(f,'super1',.5)
        api.set(session.u,f'group_{out}_enable',1)
        preflight_effects(api,dict(combo='echo_high_pass',deck=event['from_deck'],unit=c['unit'],slot=c['slot']),['echo','filter','post_fader'])
        mode=entry_description(event,c)
        print(f"  COMBO1 {mode}: {out}->{inc}, wet{c['wet']}; A-only Echo/HPF, {c['tail_beats']}beat tail. Not FX-active until native marker; no fallback.",flush=True)
        def gate():
            runner.wait_for_source_anchor(api,dict(op='play_body',deck=event['from_deck'],source_clock_anchor=True,phase_anchor=event['outgoing_phase_anchor']))
            now,_=runner.read_source_clock(api,out,score['out_duration'],event['outgoing_phase_anchor'])
            if now>=event['outgoing_anchor_seconds']-.015:
                raise RuntimeError('Missed prepared combo1 source anchor; refusing a later beat/bar')
            runner.wait_for_next_beat(port,out,timeout_s=3)
            now,_=runner.read_source_clock(api,out,score['out_duration'],event['outgoing_phase_anchor'])
            observed=time.monotonic()
            if not -.015<=now-event['outgoing_anchor_seconds']<=c['max_late_seconds']:
                raise RuntimeError('Combo1 source beat anchor late/mismatched; no guessed continuation')
            # Compensate observed post-edge age, not an invented half-beat nudge.
            passed.append(True)
            return observed-(now-event['outgoing_anchor_seconds'])
        child_execute(score,port,gate)
        if api.get(out,'play')!=0 or api.get(inc,'play')!=1:raise RuntimeError('Handoff transport completion unverified')
        if (c['incoming_lead_beats'] or c['crossfade_beats'] is not None) and api.get('[Master]','crossfader')!=(-1 if event['to_deck']==1 else 1):
            raise RuntimeError('Incoming crossfader side unverified; refusing live orientation restoration')
        success=True
    finally:
        if owned:
            with cleanup_control(api) as fresh:
                restore_decks(fresh,out,inc,saved,session,success,untouched=keep_outgoing_on_refusal and not passed)
    print('  COMBO1 handoff complete: incoming remains live; outgoing stopped/reset after tail',flush=True)


def restore_decks(api,out,inc,saved,session,success,untouched=False):
    errors=[]
    if untouched and not success:
        # Only believed when the transport really is as it was: outgoing playing, incoming still parked.
        try:untouched=api.get(out,'play')==1 and api.get(inc,'play')==0
        except Exception:untouched=False
    else:untouched=False
    if not success and not untouched:
        for g in (out,inc):
            for k,v in [('mute',1),('play',0)]:
                try:api.set(g,k,v)
                except Exception as e:errors.append(f'{g},{k}: {e}')
    try:safe=untouched or (api.get(out,'play')==0 and (success or api.get(inc,'play')==0))
    except Exception:safe=False
    if safe:
        # On success B remains full gain; crossfader is on its side before its
        # original orientation is restored. On failure both must first stop.
        for g in (out,inc):
            try:api.set(g,'loop_enabled',0)
            except Exception as e:errors.append(f'{g},loop_enabled: {e}')
        for g,k,v in [*[(g,k,v) for g,k,v in saved if k!='loop_enabled'],*[(g,k,v) for g,k,v in saved if k=='loop_enabled']]:
            try:api.set(g,k,v)
            except Exception as e:errors.append(f'{g},{k}: {e}')
        for g,k,v in [(session.u,'mix',0),(session.u,f'group_{out}_enable',0)]:
            try:api.set(g,k,v)
            except Exception as e:errors.append(f'{g},{k}: {e}')
    else:errors.append('Transport stop unverified; retain mute/guards, stop manually')
    if errors:raise RuntimeError('Combo1 deck cleanup failed: '+'; '.join(errors))
