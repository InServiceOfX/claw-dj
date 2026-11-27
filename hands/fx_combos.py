"""Three opt-in, original-source Mixxx combo experiments, plus a matched baseline.

Rust compiles/times control events. No musical approval is implied. Live is a
standalone audition on an EMPTY deck with all decks stopped, never a mix patch.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import signal
from pathlib import Path
import subprocess
import sys

from hands.mixxx_control import MixxxControl
from hands import pitch_play as pp

ROOT = Path(__file__).resolve().parents[1]
COMBOS = ('baseline', 'echo_high_pass', 'slip_filter', 'echo_fader')


def compile_score(binary, score):
    """The Rust compiler is the single event/validation authority; no TCP."""
    result = subprocess.run([str(binary), 'fx-combo'], input=json.dumps(score, allow_nan=False),
                            capture_output=True, text=True, check=True, timeout=15)
    return json.loads(result.stdout)


def child_execute(binary, port, score):
    child = subprocess.Popen([str(binary), 'fx-combo', '--live', '--port', str(port)],
                             stdin=subprocess.PIPE, text=True)
    try:
        child.communicate(json.dumps(score, allow_nan=False))
        if child.returncode:
            raise RuntimeError(f'Combo scheduler exited {child.returncode}')
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def groups(score):
    g = f"[Channel{score['deck']}]"
    u = f"[EffectRack1_EffectUnit{score['unit']}]"
    e = f"[EffectRack1_EffectUnit{score['unit']}_Effect{score['slot']}]"
    return g, u, e, f'[QuickEffectRack1_{g}]'


def has_echo(score):
    return score['combo'] in ('echo_high_pass', 'echo_fader')


def has_filter(score):
    return score['combo'] in ('echo_high_pass', 'slip_filter')


def settings(score):
    """Complete touched-control ledger; no master/other deck controls."""
    g, u, e, f = groups(score)
    result = [(group, key, 0.0 if group == g and key == 'volume' else value)
              for group, key, value in pp.settings(score['deck'])]
    if has_filter(score):
        result += [(f, 'enabled', 1), (f, 'super1', .5)]
    if has_echo(score):
        result += [(u, 'mix', 0), (u, f'group_{g}_enable', 1), (e, 'enabled', 1),
                   (e, 'parameter1', score['echo_beats']), (e, 'parameter2', score['feedback']),
                   (e, 'parameter3', 0), (e, 'parameter4', 1),
                   (e, 'button_parameter1', 1), (e, 'button_parameter2', 0)]
    # Deduplicate settings so cleanup has exactly the original value, not an intermediate.
    return [(group, key, value) for (group, key), value in
            {(group, key): value for group, key, value in result}.items()]


def preflight_effects(api, score, confirmations):
    g, u, e, _ = groups(score)
    required = set()
    if has_echo(score):
        required |= {'echo', 'post_fader'}
    if has_filter(score):
        required.add('filter')
    if not required <= set(confirmations):
        raise ValueError(f'Operator must inspect and confirm: {sorted(required)}; loaded != identity')
    if not has_echo(score):
        return
    def expect(group, key, value):
        if api.get(group, key) != value:
            raise ValueError(f'Reserved Echo unit not prepared: {group},{key}')
    # mix_mode is dry/wet vs additive, NOT pre/post-fader. Post-fader requires
    # operator verification; do not invent an insertion control.
    expect(u, 'enabled', 1)
    expect(u, 'mix_mode', 0)
    expect(e, 'loaded', 1)
    for key in ('parameter1_loaded', 'parameter2_loaded', 'parameter3_loaded', 'parameter4_loaded',
                'button_parameter1_loaded', 'button_parameter2_loaded'):
        expect(e, key, 1)
    for slot in range(1, 4):
        if slot != score['slot']:
            expect(f"[EffectRack1_EffectUnit{score['unit']}_Effect{slot}]", 'enabled', 0)
    # Only a truly reserved unit: no other deck, sampler, microphone, master or
    # headphone routes. Enumerate actual Mixxx channels, not just visible decks.
    for key, count_key, prefix in [('deck', 'num_decks', 'Channel'),
                                   ('sampler', 'num_samplers', 'Sampler'),
                                   ('microphone', 'num_microphones', 'Microphone'),
                                   ('auxiliary', 'num_auxiliaries', 'Auxiliary')]:
        count = api.get('[Master]', count_key)
        if not math.isfinite(count) or int(count) != count or not 0 <= count <= 64:
            raise ValueError(f'Invalid {key} inventory')
        for n in range(1, int(count)+1):
            # Mixxx retains the historical first-microphone group without '1'.
            route = '[Microphone]' if prefix == 'Microphone' and n == 1 else f'[{prefix}{n}]'
            if route != g:
                expect(u, f'group_{route}_enable', 0)
    for route in ('[Master]', '[Headphone]'):
        expect(u, f'group_{route}_enable', 0)


def cleanup(api, score, saved):
    """Mute/stop before releasing slip, then use verified eject/full restore."""
    g, _, _, _ = groups(score)
    errors = []
    for key, value in [('mute', 1), ('play', 0)]:
        try:
            api.set(g, key, value)
        except Exception as exc:
            errors.append(f'{key}: {exc}')
    if score['combo'] == 'slip_filter':
        # Never release into an unverified audible/still-running source.
        try:
            safe = api.get(g, 'mute') == 1 and api.get(g, 'play') == 0
        except Exception:
            safe = False
        if safe:
            for key, value in [(f"beatlooproll_{score['roll_size']:g}_activate", 0),
                               ('loop_enabled', 1), ('slip_enabled', 0)]:
                try:
                    api.set(g, key, value)
                except Exception as exc:
                    errors.append(f'{key}: {exc}')
    try:
        pp.cleanup(api, g, saved)
    except Exception as exc:
        errors.append(str(exc))
    if errors:
        raise RuntimeError('Combo cleanup errors: ' + '; '.join(errors))


def perform(source, score, *, live=False, confirmations=(), port=9995, binary=None,
            index=None, api_factory=MixxxControl, runner=child_execute):
    score = copy.deepcopy(score)
    binary = Path(binary) if binary else ROOT / 'core-rust/target/release/clawdj'
    events = compile_score(binary, score)
    source = Path(source).expanduser().resolve()
    if not source.is_file():
        raise ValueError('Original source missing')
    notes = pp.source_notes(source, index)
    pp.validate_region(score['cue_seconds'], score['source_end_seconds'], notes)
    before = pp.digest(source)
    if not live:
        print(json.dumps({'status': 'experimental_unheard', 'mode': 'dry_run',
            'source': str(source), 'sha256': before, 'score': score, 'events': events,
            'warning': 'Slip mode is a loop-roll adaptation; echo/filter identity and post-fader behavior need operator confirmation. No listening approval.'}, indent=2))
        return events
    # Validate whole recording before roll can temporarily replace native guard.
    if score['combo'] == 'slip_filter':
        pp.validate_region(0, score['duration_seconds'], notes)
    required = ({'echo', 'post_fader'} if has_echo(score) else set()) | ({'filter'} if has_filter(score) else set())
    if not required <= set(confirmations):
        raise ValueError(f'Inspect reserved effects first; need --confirm for {sorted(required)}')
    if pp.active_runners():
        raise ValueError('Mix/audition runner active; no takeover')
    api = api_factory(port=port, timeout_s=1)
    g, _, _, _ = groups(score)
    owned, saved = False, []
    try:
        if api.get('[AutoDJ]', 'enabled') != 0:
            raise ValueError('Disable AutoDJ first')
        # Require actual inventory, not an assumption that only four decks exist.
        decks = api.get('[Master]', 'num_decks')
        if not math.isfinite(decks) or int(decks) != decks or not score['deck'] <= decks <= 4:
            raise ValueError('Show reserved deck; this bounded audition supports at most four decks')
        for deck in range(1, int(decks)+1):
            if api.get(f'[Channel{deck}]', 'play') != 0:
                raise ValueError('Stop all decks before standalone audition')
        if api.get(g, 'track_loaded') != 0 or api.get(g, 'loop_enabled') != 0:
            raise ValueError('Reserved deck must be EMPTY and not looping')
        preflight_effects(api, score, confirmations)
        keys = [(group, key) for group, key, _ in settings(score)]
        keys += [(g, key) for key in ('playposition', 'loop_start_position', 'loop_end_position')]
        saved = [(group, key, api.get(group, key)) for group, key in keys]
        if any(not math.isfinite(value) for _, _, value in saved):
            raise ValueError('Nonfinite control snapshot')
        pp.validate_region(score['cue_seconds'], score['source_end_seconds'], pp.source_notes(source, index))
        owned = True
        # First mutable action mutes the owned EMPTY deck.
        api.set(g, 'mute', 1)
        for group, key, value in settings(score):
            api.set(group, key, value)
        api.load(score['deck'], str(source), play=False)
        pp.wait_loaded(api, g, True)
        score['duration_seconds'] = api.get(g, 'duration')
        score['sample_rate'] = api.get(g, 'track_samplerate')
        pp.number(score['sample_rate'], 'sample rate', 8000, 192000)
        score['cue_seconds'] = math.ceil(score['cue_seconds']*score['sample_rate'])/score['sample_rate']
        compile_score(binary, score)
        notes = pp.source_notes(source, index)
        pp.validate_region(score['cue_seconds'], score['source_end_seconds'], notes)
        if score['combo'] == 'slip_filter':
            pp.validate_region(0, score['duration_seconds'], notes)
        if pp.digest(source) != before:
            raise ValueError('Original changed while loading')
        for group, key, value in settings(score):
            api.set(group, key, value)
        a = math.ceil(score['cue_seconds']*score['sample_rate'])*2
        b = math.floor(score['source_end_seconds']*score['sample_rate'])*2
        for key, value in [('loop_enabled', 0), ('loop_start_position', a), ('loop_end_position', b),
                           ('loop_enabled', 1), ('playposition', score['cue_seconds']/score['duration_seconds'])]:
            api.set(g, key, value)
        print(f"EXPERIMENT {score['combo']}: {source.name}, cue {score['cue_seconds']:.6f}s, "
              f"{score['bpm']:g} BPM. Ctrl-C stops and restores. No recording/plan edits.", flush=True)
        runner(binary, port, score)
    finally:
        try:
            if owned:
                try:
                    cleanup(api, score, saved)
                except Exception as first:
                    api.close()
                    api = api_factory(port=port, timeout_s=1)
                    cleanup(api, score, saved)
                    print(f'Cleanup recovered on fresh connection after: {first}', file=sys.stderr)
        finally:
            api.close()
    if pp.digest(source) != before:
        raise RuntimeError('Original hash changed during audition; investigate')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--cue-seconds', type=float, required=True)
    p.add_argument('--source-end-seconds', type=float, required=True)
    p.add_argument('--bpm', type=float, required=True, help='Verified native BPM; no inferred tempo change')
    p.add_argument('--combo', choices=COMBOS, required=True)
    p.add_argument('--deck', type=int, default=3)
    p.add_argument('--unit', type=int, default=2)
    p.add_argument('--slot', type=int, default=3)
    for name, default in [('fade-beats',16),('effect-beats',8),('volume',.3),('wet',.2),
                          ('feedback',.35),('filter-peak',.65),('roll-size',.5),('gate-beats',.5),('phase-offset-seconds',0),
                          ('max-late-seconds',.05)]:
        p.add_argument('--'+name, type=float, default=default)
    p.add_argument('--echo-beats', type=float, help='Native beat fraction, NOT normalized control value')
    p.add_argument('--deliberate-cuts', action='store_true')
    p.add_argument('--confirm', action='append', choices=('echo','filter','post_fader'), default=[])
    p.add_argument('--port', type=int, default=9995)
    p.add_argument('--binary', type=Path)
    p.add_argument('--index', type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--live', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    args = p.parse_args(argv)
    duration, sr = pp.probe_source(args.source)
    score = {key: getattr(args,key) for key in ('combo','deck','bpm','cue_seconds','source_end_seconds',
        'fade_beats','effect_beats','volume','wet','feedback','filter_peak','roll_size','gate_beats',
        'max_late_seconds','unit','slot','deliberate_cuts','phase_offset_seconds')}
    score.update(duration_seconds=duration, sample_rate=sr,
                 echo_beats=args.echo_beats if args.echo_beats is not None else (.25 if args.combo=='echo_fader' else .75))
    previous = signal.getsignal(signal.SIGTERM)
    def stop(_signum, _frame):
        raise KeyboardInterrupt('Combo experiment terminated')
    signal.signal(signal.SIGTERM, stop)
    try:
        perform(args.source, score, live=args.live, confirmations=args.confirm, port=args.port,
                binary=args.binary, index=args.index)
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == '__main__':
    main()
