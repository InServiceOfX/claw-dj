"""No actual source, personal index, playback, or network in these tests."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from hands import callout_overlay as overlay
from hands import run_mix_plan as runner


def event():
    return dict(op='callout_overlay',role='callout',role_source='human',deck=1,bed_deck=2,
                track_id='/synthetic/callout.mp3',track_label='Singer — Call Out',bed_track_id='/synthetic/bed.mp3',
                duration_seconds=11.76,cue_seconds=0,bed_at_seconds=38.262625,
                bed_grid=dict(grid_bpm=100,first_beat_seconds=.245578),gain=.5,
                launch_nudge_ms=0,max_late_seconds=.05,bed_tail_reserve_seconds=32)


class Clock:
    def __init__(self):self.now=0.
    def sleep(self,seconds):self.now+=seconds


class Fake:
    def __init__(self,clock,e):
        self.clock,self.e=clock,e
        self.values={(g,k):v for g,k,v in overlay.source.settings(1)}
        self.values.update({('[Channel1]','mute'):0,('[Channel1]','volume'):1,
            ('[Channel1]','play'):0,('[Channel1]','track_loaded'):1,('[Channel1]','loop_enabled'):0,
            ('[Channel1]','duration'):11.76,('[Channel1]','track_samplerate'):44100,
            ('[Channel2]','play'):1,('[Channel2]','track_loaded'):1,('[Channel2]','rate_ratio'):1,
            ('[Channel2]','pitch_adjust'):0,('[Channel2]','duration'):213.4,('[Channel2]','file_bpm'):100})
        for key in ('loop_enabled','reverse','reverseroll','slip_enabled','scratch2_enable','vinylcontrol_enabled'):
            self.values['[Channel2]',key]=0
        self.writes=[];self.started=None;self.bed_start=35.;self.bed_stall=False;self.early_stop=False
    def get(self,g,k):
        if (g,k)==('[Channel2]','playposition'):
            return (self.bed_start+(0 if self.bed_stall else self.clock.now))/213.4
        if (g,k)==('[Channel1]','playposition'):
            position=0 if self.started is None else min(11.76,self.clock.now-self.started)
            if position>=11.76 or self.early_stop and position>1:self.values[g,'play']=0
            return position/11.76
        if (g,k) not in self.values:raise ValueError(f'Missing {g},{k}')
        return self.values[g,k]
    def set(self,g,k,v):
        self.writes.append((g,k,v));self.values[g,k]=v
        if (g,k,v)==('[Channel1]','play',1):self.started=self.clock.now


class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.e=event();self.clock=Clock();self.api=Fake(self.clock,self.e)
        for patcher in [patch.object(overlay.source,'probe_source',return_value=(11.76,44100)),
                        patch.object(overlay.source,'source_notes',return_value=''),
                        patch.object(overlay.time,'monotonic',side_effect=lambda:self.clock.now),
                        patch.object(overlay.time,'sleep',side_effect=self.clock.sleep),
                        patch.object(runner,'read_source_clock',side_effect=lambda *a:(self.api.bed_start+self.clock.now,self.clock.now))]:
            patcher.start();self.addCleanup(patcher.stop)
    def perform(self):
        with redirect_stdout(io.StringIO()):overlay.perform(self.api,self.e)
    def test_full_clip_once_and_bed_continuous_with_every_setting_restored(self):
        before=dict(self.api.values)
        self.perform()
        self.assertEqual(sum(g=='[Channel1]' and k=='play' and v==1 for g,k,v in self.api.writes),1)
        self.assertGreaterEqual(self.clock.now-self.api.started,11.76)
        self.assertTrue(all(g!='[Master]' and 'Channel2' not in g for g,k,v in self.api.writes))
        self.assertEqual(self.api.get('[Channel2]','play'),1)
        for g,k,_ in overlay.source.settings(1):self.assertEqual(self.api.get(g,k),before[g,k],(g,k))
        self.assertFalse(any(k in ('beatsync','playposition') or 'beatjump' in k for g,k,v in self.api.writes))
    def test_callout_never_resurrected_after_early_stop(self):
        self.api.early_stop=True
        with self.assertRaisesRegex(RuntimeError,'will not resume'):self.perform()
        self.assertEqual(sum(k=='play' and v==1 for g,k,v in self.api.writes),1)
        self.assertEqual(self.api.get('[Channel1]','play'),0)
    def test_stalled_bed_refuses_and_leaves_voice_stopped(self):
        self.api.bed_stall=True
        with self.assertRaisesRegex(RuntimeError,'stalled'):self.perform()
        self.assertFalse(any(k=='play' and v==1 for g,k,v in self.api.writes))
    def test_missed_anchor_has_zero_writes(self):
        self.api.bed_start=40
        with self.assertRaisesRegex(ValueError,'missed'):self.perform()
        self.assertEqual(self.api.writes,[])
    def test_full_source_exclusion_refused_before_writes(self):
        with patch.object(overlay.source,'source_notes',return_value='mandatory_end_seconds=9'):
            with self.assertRaises(ValueError):self.perform()
        self.assertEqual(self.api.writes,[])
    def test_nonfinite_decoder_readback_refuses_before_writes(self):
        for key in ['duration','track_samplerate']:
            self.api.values['[Channel1]',key]=float('nan')
            with self.assertRaises(ValueError):self.perform()
            self.assertEqual(self.api.writes,[])
            self.api=Fake(self.clock,self.e)
    def test_snapshot_failure_has_zero_writes(self):
        del self.api.values['[Channel1]','pregain']
        with self.assertRaises(ValueError):self.perform()
        self.assertEqual(self.api.writes,[])
    def test_keyboard_interrupt_still_stops_and_restores(self):
        before=dict(self.api.values)
        original=self.api.get
        def interrupted(g,k):
            if self.api.started is not None and (g,k)==('[Channel2]','play'):raise KeyboardInterrupt()
            return original(g,k)
        self.api.get=interrupted
        with self.assertRaises(KeyboardInterrupt):self.perform()
        self.assertEqual(original('[Channel1]','play'),0)
        for g,k,_ in overlay.source.settings(1):self.assertEqual(original(g,k),before[g,k])
    def test_cleanup_stop_attempted_even_when_mute_fails(self):
        original=self.api.set
        def fail(g,k,v):
            if k=='mute' and self.api.started is not None:
                self.api.writes.append((g,k,v));raise RuntimeError('mute failed')
            original(g,k,v)
        self.api.set=fail
        with self.assertRaisesRegex(RuntimeError,'cleanup'):self.perform()
        self.assertTrue(any(k=='play' and v==0 for g,k,v in self.api.writes))
    def test_unknown_role_short_source_or_same_deck_is_rejected(self):
        for update in [dict(role_source='agent'),dict(role='song'),dict(duration_seconds=50),
                       dict(cue_seconds=1),dict(deck=2),dict(gain=True)]:
            with self.subTest(update=update),self.assertRaises(ValueError):
                overlay.validate_event({**self.e,**update})


class PlanTests(unittest.TestCase):
    def plan(self):
        e=event()
        return dict(tracks=[dict(track_id=e['track_id'],artist='Singer',title='Call Out',performance_role='callout_overlay')],
            events=[dict(op='load',deck=2,track_id=e['bed_track_id']),dict(op='load',deck=1,track_id=e['track_id']),e],segments=[])
    def test_traced_overlay_accepted(self):overlay.validate_plan(self.plan())
    def test_no_overlay_body_or_transition_endpoint(self):
        for added in [dict(op='play_body',deck=1,track_id='/synthetic/callout.mp3'),
                      dict(op='transition',from_track='Singer — Call Out'),
                      dict(op='transition',to_track_id='/synthetic/callout.mp3')]:
            p=self.plan();p['events'].append(added)
            with self.assertRaises(ValueError):overlay.validate_plan(p)
    def test_uncompleted_deferred_load_cannot_masquerade_as_loaded_callout(self):
        p=self.plan();p['events'][1]['op']='preload_after_transition'
        with self.assertRaises(ValueError):overlay.validate_plan(p)

    def test_callout_cannot_be_started_as_foreground(self):
        p=self.plan();p['events'].insert(2,dict(op='start',deck=1))
        with self.assertRaises(ValueError):overlay.validate_plan(p)

    def test_missing_source_trace_or_missing_overlay_refused(self):
        p=self.plan();p['events'].pop(1)
        with self.assertRaises(ValueError):overlay.validate_plan(p)
        p=self.plan();p['events'].pop()
        with self.assertRaises(ValueError):overlay.validate_plan(p)
    def test_direct_event_runner_dispatch_and_zero_write_invalid_preflight(self):
        p=self.plan()
        with patch.object(runner,'load_deck'),patch.object(overlay,'perform') as perform,redirect_stdout(io.StringIO()):
            runner._run_events(Mock(),p['events'],{},port=1)
            perform.assert_called_once()
        p['events'].append(dict(op='play_body',track_id='/synthetic/callout.mp3'))
        api=Mock()
        with self.assertRaises(ValueError):runner._run_events(api,p['events'],{},port=1)
        api.set.assert_not_called()


if __name__=='__main__':unittest.main()
