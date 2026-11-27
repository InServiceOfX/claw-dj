"""Explicit human-declared short call-outs, played once over a continuous bed.

Not a filename classifier, replacement song, crossfade or FX experiment. This
keeps source0:00 and natural EOF; caller owns full-plan stop on failure.
"""
from __future__ import annotations
import math
import time
from pathlib import Path
from hands import pitch_play as source


def finite(value, label, low, high):
    return source.number(value, label, low, high)


def validate_event(event):
    if event.get('op') != 'callout_overlay' or event.get('role') != 'callout' or event.get('role_source') != 'human':
        raise ValueError('Overlay requires explicit human-declared callout role')
    for key in ('deck', 'bed_deck'):
        if type(event.get(key)) is not int or not 1 <= event[key] <= 2:
            raise ValueError(f'{key} must be legacy plan deck1 or deck2')
    if event['deck'] == event['bed_deck']:
        raise ValueError('Callout and bed need different decks')
    for key in ('track_id', 'bed_track_id'):
        if not isinstance(event.get(key), str) or not event[key]:
            raise ValueError(f'Missing {key}')
    finite(event.get('duration_seconds'), 'callout duration', .1, 30)
    if event.get('cue_seconds') != 0 or isinstance(event.get('cue_seconds'), bool):
        raise ValueError('Callout must preserve the full original from source0:00')
    finite(event.get('bed_at_seconds'), 'bed anchor', .01, 86400)
    finite(event.get('gain'), 'callout gain', .05, .6)
    finite(event.get('launch_nudge_ms', 0), 'launch nudge', -100, 100)
    finite(event.get('max_late_seconds', .05), 'lateness', .005, .1)
    finite(event.get('bed_tail_reserve_seconds'), 'bed reserve', 20, 120)
    grid = event.get('bed_grid') or {}
    finite(grid.get('grid_bpm'), 'bed grid bpm', 40, 200)
    finite(grid.get('first_beat_seconds'), 'bed first tick', -10, 60)


def validate_plan(plan):
    """Reject the exact standalone-callout regression before any connection."""
    events = plan.get('events', [])
    overlays = [e for e in events if e.get('op') == 'callout_overlay']
    declared = {t['track_id'] for t in plan.get('tracks', []) if t.get('performance_role') == 'callout_overlay'}
    declared |= {e.get('track_id') for e in overlays}
    if not declared:
        return
    if declared != {e.get('track_id') for e in overlays}:
        raise ValueError('A declared callout has no overlay event; do not rebuild it as a song')
    labels = {f"{t.get('artist')} — {t.get('title')}" for t in plan.get('tracks', []) if t.get('track_id') in declared}
    labels |= {e["track_label"] for e in overlays if e.get("track_label")}
    loaded, pending = {}, None
    for event in events:
        op = event.get('op')
        if op == 'load':
            loaded[event['deck']] = event['track_id']
        elif op == 'preload_after_transition':
            pending = event
        elif op == 'transition':
            if loaded.get(event.get('from_deck')) in declared or loaded.get(event.get('to_deck')) in declared:
                raise ValueError('A loaded callout cannot take part in a foreground handoff')
            freed = event.get('to_deck') if (event.get('keep_outgoing_live') or event.get('technique') == 'vocal_over_bed') else event.get('from_deck')
            if pending and pending['deck'] == freed:
                loaded[freed] = pending['track_id']
                pending = None
        elif op == 'start' and loaded.get(event.get('deck')) in declared:
            raise ValueError('A callout cannot be started as the foreground')
        if op == 'callout_overlay':
            validate_event(event)
            if loaded.get(event['deck']) != event['track_id'] or loaded.get(event['bed_deck']) != event['bed_track_id']:
                raise ValueError('Overlay and bed must have matching completed source loads')
        if op in ('play_body', 'finale') and (loaded.get(event.get('deck')) in declared or event.get('track_id') in declared or event.get('track') in labels):
            raise ValueError('A callout cannot have a standalone body/finale')
        if op == 'transition' and (event.get('from_track') in labels or event.get('to_track') in labels
                or event.get('from_track_id') in declared or event.get('to_track_id') in declared):
            raise ValueError('A callout is not a foreground transition endpoint')
    for segment in plan.get('segments', []):
        if segment.get('from_track_id') in declared or segment.get('to_track_id') in declared:
            raise ValueError('A callout cannot be a foreground segment endpoint')


def perform(api, event):
    validate_event(event)
    path = Path(event['track_id']).resolve()
    duration, sr = source.probe_source(path)
    source.validate_region(0, duration, source.source_notes(path))
    if abs(duration-event['duration_seconds']) > .1:
        raise ValueError('Original callout duration changed')
    g, bed = f"[Channel{event['deck']}]", f"[Channel{event['bed_deck']}]"
    for group, key, expected in [(g,'track_loaded',1), (g,'play',0), (g,'loop_enabled',0),
                                  (bed,'track_loaded',1), (bed,'play',1), (bed,'rate_ratio',1),
                                  (bed,'pitch_adjust',0)]:
        actual = api.get(group,key)
        if not math.isfinite(actual) or abs(actual-expected) > 1e-6:
            raise ValueError(f'Unprepared overlay/bed: {group},{key}')
    for group in (g,bed):
        for key in ('loop_enabled','reverse','reverseroll','slip_enabled','scratch2_enable','vinylcontrol_enabled'):
            if api.get(group,key) != 0:
                raise ValueError(f'{group} has active {key}')
    loaded_duration = api.get(g,'duration')
    loaded_sr, loaded_position = api.get(g,'track_samplerate'), api.get(g,'playposition')
    if (not all(math.isfinite(v) for v in (loaded_duration,loaded_sr,loaded_position)) or abs(loaded_duration-duration) > .1
            or abs(loaded_sr-sr) > .1
            or abs(loaded_position*loaded_duration) > .03):
        raise ValueError('Callout loaded source/zero cue does not match')
    bed_duration = api.get(bed,'duration')
    target = event['bed_at_seconds'] + event.get('launch_nudge_ms',0)/1000
    file_bpm = api.get(bed,'file_bpm')
    if (not all(math.isfinite(v) for v in (bed_duration,file_bpm)) or target+duration+event['bed_tail_reserve_seconds'] >= bed_duration
            or abs(file_bpm-event['bed_grid']['grid_bpm']) > .01):
        raise ValueError('Bed source/grid/reserve does not fit overlay')
    values = [(group,key,event['gain'] if group==g and key=='volume' else value)
              for group,key,value in source.settings(event['deck'])]
    saved = [(group,key,api.get(group,key)) for group,key,_ in values]
    if any(not math.isfinite(v) for _,_,v in saved):
        raise ValueError('Nonfinite overlay snapshot')
    current = api.get(bed,'playposition')*bed_duration
    if not math.isfinite(current) or not 0 <= current < target:
        raise ValueError('Overlay anchor already missed; no audible rewind')
    deadline = time.monotonic()+target-current+3
    owned = False
    try:
        owned = True
        api.set(g,'mute',1)
        for group,key,value in values:
            api.set(group,key,value)
        # Wait by source time. No fragile beat_active subscription counter.
        last, advanced = current, time.monotonic()
        while current < target-.25:
            if api.get(bed,'play') != 1:
                raise RuntimeError('Instrumental stopped before callout')
            current = api.get(bed,'playposition')*bed_duration
            if not math.isfinite(current) or current < last-.05:
                raise RuntimeError('Instrumental source clock jumped backwards')
            if current > last+.001:
                advanced = time.monotonic()
            if time.monotonic() > deadline or time.monotonic()-advanced > 2:
                raise RuntimeError('Instrumental source clock stalled')
            last = current
            time.sleep(.02)
        from hands.run_mix_plan import read_source_clock
        current, sampled = read_source_clock(api,bed,bed_duration,event['bed_grid'])
        launch = sampled+target-current
        if launch < time.monotonic():
            raise RuntimeError('Callout launch anchor missed; no catch-up')
        api.set(g,'mute',0)  # silent stopped deck; quantize is disabled
        remaining = launch-time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        late = event.get('max_late_seconds',.05)
        if time.monotonic()-launch > late:
            raise RuntimeError('Late callout launch')
        api.set(g,'play',1)
        if time.monotonic()-launch > late:
            raise RuntimeError('Late callout Play acknowledgement')
        print(f"  callout once over {bed}, source0:00 to natural EOF; gain {event['gain']}; bed anchor {target:.6f}s",flush=True)
        end = time.monotonic()+duration+2
        last, advanced = 0., time.monotonic()
        while True:
            if api.get(bed,'play') != 1:
                raise RuntimeError('Instrumental stopped during callout; will not leave callout solo')
            position = api.get(g,'playposition')*loaded_duration
            playing = api.get(g,'play')
            if not math.isfinite(position):
                raise RuntimeError('Invalid callout source position')
            if playing == 0:
                if position < loaded_duration-.15:
                    raise RuntimeError('Callout stopped before EOF; will not resume it')
                break
            if position > last+.001:
                advanced = time.monotonic()
            if time.monotonic() > end or time.monotonic()-advanced > 2:
                raise RuntimeError('Callout source clock stalled')
            last = position
            time.sleep(.05)
    finally:
        if owned:
            errors = []
            for key,value in [('mute',1),('play',0)]:
                try:
                    api.set(g,key,value)
                except Exception as exc:
                    errors.append(f'{key}: {exc}')
            try:
                stopped = api.get(g,'play') == 0
            except Exception:
                stopped = False
            if stopped:
                for group,key,value in reversed(saved):
                    try:
                        api.set(group,key,value)
                    except Exception as exc:
                        errors.append(f'{group},{key}: {exc}')
            else:
                errors.append('Callout stop unverified: keep voice muted, stop manually')
            if errors:
                raise RuntimeError('Callout cleanup failed: '+'; '.join(errors))
    print('  callout finished naturally; instrumental continues')
