"""Synthetic sources and fake controls only; no personal DB, UI or playback."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock,patch
from hands import fx_handoff as handoff
from hands import run_mix_plan as runner


class Fake:
    def __init__(self):
        self.values={('[AutoDJ]','enabled'):0,('[Master]','num_decks'):4}
        self.writes=[]
        for d,duration,cue in [(2,213.44,190.2),(1,211.36,19.5884)]:
            g=f'[Channel{d}]'
            for k,v in [('play',0),('duration',duration),('track_samplerate',44100),('playposition',cue/duration),('loop_enabled',0),('loop_start_position',-1),('loop_end_position',-1),('volume',1),('mute',0),('quantize',1),('bpm',100)]:self.values[g,k]=v
            self.values[f'[QuickEffectRack1_[Channel{d}]_Effect1]','loaded_effect']=1
            self.values[f'[QuickEffectRack1_[Channel{d}]]','super1']=.5
        self.values['[EffectRack1_EffectUnit2]','mix']=1
        self.values['[EffectRack1_EffectUnit2]','enabled']=1
        self.values['[EffectRack1_EffectUnit2]','group_[Channel2]_enable']=1
    def capabilities(self):return dict(ok=True,pong=True,timing_thread='dedicated')
    def get(self,g,k):return self.values.get((g,k),0)
    def set(self,g,k,v):
        self.writes.append((g,k,v))
        if k=='loaded_effect':
            if v==0:return # real Mixxx: zero selector is NOT unload
            self.values[g,'loaded']=1
            for p in ['parameter1','parameter2','parameter3','parameter4','button_parameter1','button_parameter2']:self.values[g,p+'_loaded']=1
        if k=='clear' and v==1:
            self.values[g,'loaded']=0;self.values[g,'loaded_effect']=0;self.values[g,'enabled']=0
        self.values[g,k]=v


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name);chain=root/'effects/chains/Filter.xml';chain.parent.mkdir(parents=True)
        chain.write_text('<EffectChain><SuperParameterValue>0.5</SuperParameterValue><Effects><Effect><Id>org.mixxx.effects.filter</Id><Parameters><Parameter><Id>hpf</Id><LinkType>LINKED_RIGHT</LinkType></Parameter></Parameters></Effect></Effects></EffectChain>')
        manifest=root/'effects.xml'
        manifest.write_text('<MixxxEffects><VisibleEffects><Effect><Id>org.mixxx.effects.filter</Id><BackendType>Built-In</BackendType></Effect><Effect><Id>org.mixxx.effects.echo</Id><BackendType>Built-In</BackendType></Effect></VisibleEffects><QuickEffectChains><ChainPresetName group="[Channel1]">Filter</ChainPresetName><ChainPresetName group="[Channel2]">Filter</ChainPresetName></QuickEffectChains></MixxxEffects>')
        self.event=dict(op='transition',technique='smooth_blend',from_deck=2,to_deck=1,transition_beats=32,
            moves=['sync','crossfade','eq_restore'],from_track_id='/synthetic/A.wav',to_track_id='/synthetic/B.wav',
            incoming_cue_seconds=19.5884,outgoing_anchor_seconds=190.445578,outgoing_bpm=100,
            outgoing_phase_anchor=dict(grid_bpm=100,first_beat_seconds=.245578,planned_anchor_beat_index=317),
            fx_combo=dict(name='echo_high_pass',effects_xml=str(manifest),wet=.5))
        self.real_child_execute=handoff.child_execute
        self.real_sources=handoff.sources
        self.real_ui_labels=handoff.ui_labels
        self.originals=[(Path('/synthetic/A.wav'),213.44,44100,'hash'),(Path('/synthetic/B.wav'),211.36,44100,'hash')]
        self.api=Fake()
        for p in [patch.object(handoff,'sources',return_value=self.originals),patch.object(handoff,'ui_labels',return_value=['Echo']),patch.object(handoff.pp,'source_notes',return_value=''),patch.object(handoff.pp,'digest',return_value='hash'),patch.object(runner,'wait_for_source_anchor'),patch.object(runner,'wait_for_next_beat'),patch.object(runner,'read_source_clock',side_effect=[(190.3,.6),(190.45,.6)]),patch.object(handoff.subprocess,'run',return_value=Mock(returncode=0)),patch.object(handoff,'child_execute',side_effect=self.native_success)]:
            p.start();self.addCleanup(p.stop)
    def native_success(self,score,port,gate=None):
        if gate:gate()
        self.api.set('[Channel2]','play',0);self.api.set('[Channel1]','play',1)
        self.api.set('[Channel2]','volume',0);self.api.set('[EffectRack1_EffectUnit2]','mix',0)
        self.api.set('[Master]','crossfader',-1 if score['to_deck']==1 else 1)
    def test_real_dispatch_and_session_success_leaves_incoming_live(self):
        before={k:v for k,v in self.api.values.items() if k[0].startswith('[EffectRack')}
        with redirect_stdout(io.StringIO()),patch.object(handoff,'child_execute',side_effect=self.native_success) as native:
            with handoff.session_for_events(self.api,[self.event],9995):
                self.api.values['[Channel2]','play']=1
                runner.perform_transition(self.api,self.event,port=9995)
                self.assertEqual(self.api.get('[Channel1]','play'),1)
                self.assertEqual(self.api.get('[Channel2]','play'),0)
                self.assertEqual(self.api.get('[Channel1]','loop_enabled'),0)
                self.assertEqual(native.call_args.args[0]['wet'],.5)
                self.assertEqual(native.call_args.args[0]['in_cue'],19.5884)
        self.assertIn(('[EffectRack1_EffectUnit2_Effect3]','clear',1),self.api.writes)
        self.assertEqual(self.api.get('[EffectRack1_EffectUnit2_Effect3]','loaded'),0)
        for key,v in before.items():self.assertEqual(self.api.get(*key),v)
    def test_child_error_stops_both_no_legacy_fallback_and_restores_unit(self):
        with redirect_stdout(io.StringIO()),patch.object(handoff,'child_execute',side_effect=RuntimeError('late ACK')):
            with self.assertRaisesRegex(RuntimeError,'late ACK'):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    runner.perform_transition(self.api,self.event,port=9995)
        for d in (1,2):self.assertEqual(self.api.get(f'[Channel{d}]','play'),0)
        self.assertEqual(self.api.get('[EffectRack1_EffectUnit2_Effect3]','loaded'),0)
    def test_keyboard_interrupt_cleanup(self):
        with redirect_stdout(io.StringIO()),patch.object(handoff,'child_execute',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    handoff.perform(self.api,self.event,9995)
        self.assertEqual(self.api.get('[Channel2]','play'),0)
        self.assertEqual(self.api.get('[Channel1]','play'),0)
    def test_explicit_early_entry_centers_and_restores_both_orientations(self):
        e=copy.deepcopy(self.event)
        e.update(technique='echo_filter_exit',transition_beats=16,moves=['eq_restore'])
        e['fx_combo'].update(entry_after_fade=True,effect_start_beat=8,filter_rise_beats=4,
                             incoming_lead_beats=4,incoming_fade_beats=24,wet=.55)
        self.api.values['[Channel1]','orientation']=0
        self.api.values['[Channel2]','orientation']=2
        def native(score,port,gate):
            self.assertEqual(self.api.get('[Channel1]','orientation'),1)
            self.assertEqual(self.api.get('[Channel2]','orientation'),1)
            self.assertEqual(score['incoming_lead_beats'],4)
            self.assertEqual(score['incoming_fade_beats'],24)
            self.native_success(score,port,gate)
        with patch.object(handoff,'child_execute',side_effect=native),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,e,9995)
        self.assertEqual(self.api.get('[Channel1]','orientation'),0)
        self.assertEqual(self.api.get('[Channel2]','orientation'),2)

    def test_automatic_crossfade_routes_left_right_and_restores_center(self):
        e=copy.deepcopy(self.event)
        e.update(technique='echo_filter_exit',transition_beats=16,moves=['eq_restore'])
        e['fx_combo'].update(entry_after_fade=True,effect_start_beat=8,filter_rise_beats=4,
                             incoming_lead_beats=4,crossfade_start_beats=4,crossfade_beats=24)
        self.api.values['[Channel1]','orientation']=1
        self.api.values['[Channel2]','orientation']=1
        self.api.values['[Master]','crossfader']=1
        def native(score,port,gate):
            self.assertEqual(self.api.get('[Channel1]','orientation'),0)
            self.assertEqual(self.api.get('[Channel2]','orientation'),2)
            self.assertEqual(score['crossfade_start_beats'],4)
            self.assertEqual(score['crossfade_beats'],24)
            self.native_success(score,port,gate)
        with patch.object(handoff,'child_execute',side_effect=native),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,e,9995)
        self.assertEqual(self.api.get('[Channel1]','orientation'),1)
        self.assertEqual(self.api.get('[Channel2]','orientation'),1)

    def test_early_entry_refuses_custom_crossfader_assignment_before_deck_writes(self):
        e=copy.deepcopy(self.event)
        e.update(technique='echo_filter_exit',transition_beats=16,moves=['eq_restore'])
        e['fx_combo'].update(entry_after_fade=True,effect_start_beat=8,filter_rise_beats=4,incoming_lead_beats=4)
        self.api.values['[Channel1]','orientation']=2
        with redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                n=len(self.api.writes)
                with self.assertRaisesRegex(ValueError,'orientation'):
                    handoff.perform(self.api,e,9995)
                self.assertEqual(len(self.api.writes),n)

    def test_interrupted_stream_uses_fresh_deck_and_fx_cleanup_connections(self):
        from contextlib import contextmanager
        fresh=Fake()
        fresh.values=self.api.values
        fresh.writes=self.api.writes
        connections=[]
        @contextmanager
        def connection(**kw):
            connections.append(kw)
            yield fresh
        self.api.fresh=connection
        def interrupted(*args):
            self.api.get=Mock(side_effect=RuntimeError('poisoned original'))
            self.api.set=Mock(side_effect=RuntimeError('poisoned original'))
            raise KeyboardInterrupt()
        with redirect_stdout(io.StringIO()),patch.object(handoff,'child_execute',side_effect=interrupted):
            with self.assertRaises(KeyboardInterrupt):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    handoff.perform(self.api,self.event,9995)
        self.assertEqual(len(connections),2)
        self.assertEqual(fresh.get('[Channel1]','play'),0)
        self.assertEqual(fresh.get('[Channel2]','play'),0)
        self.assertEqual(fresh.get('[EffectRack1_EffectUnit2]','mix'),1)
        self.assertEqual(fresh.get('[EffectRack1_EffectUnit2]','group_[Channel2]_enable'),1)
        self.api.get.assert_not_called()
        self.api.set.assert_not_called()

    def test_full_runner_ctrl_c_cleanup_uses_fresh_connection(self):
        from contextlib import nullcontext
        fresh=Fake()
        fresh.values['[Channel1]','play']=1
        fresh.values['[Channel2]','play']=1
        self.api.fresh=lambda **kw:nullcontext(fresh)
        with redirect_stdout(io.StringIO()),patch('hands.source_cutoffs.prepare_plan',side_effect=lambda p,**kw:p),patch.object(runner,'MixxxControl',return_value=nullcontext(self.api)),patch.object(runner,'_run_events',side_effect=KeyboardInterrupt):
            runner.run_plan(dict(events=[],tracks=[]),port=9995,dry_run=False,max_events=None)
        self.assertEqual(fresh.get('[Channel1]','play'),0)
        self.assertEqual(fresh.get('[Channel2]','play'),0)
        self.assertFalse(self.api.writes)

    def test_old_gui_thread_api_is_refused_before_any_writes(self):
        self.api.capabilities=lambda:dict(ok=True,pong=True)
        with self.assertRaisesRegex(ValueError,'dedicated control worker'),handoff.session_for_events(self.api,[self.event],9995):pass
        self.assertEqual(self.api.writes,[])

    def test_busy_or_occupied_preflight_has_no_writes(self):
        for group,key in [('[Channel1]','play'),('[EffectRack1_EffectUnit2_Effect1]','loaded')]:
            self.api=Fake();self.api.values[group,key]=1
            with self.assertRaises(ValueError),handoff.session_for_events(self.api,[self.event],9995):pass
            self.assertEqual(self.api.writes,[])
    def test_ui_identity_failure_restores_after_setup(self):
        with patch.object(handoff,'ui_labels',return_value=['Not Echo']),redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError),handoff.session_for_events(self.api,[self.event],9995):pass
        self.assertEqual(self.api.get('[EffectRack1_EffectUnit2_Effect3]','loaded'),0)
    def test_ui_labels_finds_the_window_while_a_song_is_in_its_title(self):
        # Mixxx titles its window "<song> | Mixxx" while a deck plays and for about 2 s after it stops.
        with patch.object(handoff.subprocess,'check_output',return_value='Filter, Echo, ---\n') as run:
            self.assertEqual(self.real_ui_labels(),['Filter','Echo','---'])
        script=run.call_args.args[0][2]
        self.assertIn('first window whose name is "Mixxx" or name ends with "| Mixxx"',script)
        self.assertNotIn('of window "Mixxx"',script)
    def test_native_clear_failure_is_reported_and_other_restorations_attempted(self):
        with redirect_stdout(io.StringIO()):
            session=handoff.Session(self.api,self.event,9995);session.enter()
            original=self.api.set
            def failed(g,k,v):
                if k=='clear':raise RuntimeError('clear failed')
                return original(g,k,v)
            self.api.set=failed
            with self.assertRaisesRegex(RuntimeError,'cleanup'):session.close()
        self.assertEqual(self.api.get('[EffectRack1_EffectUnit2]','group_[Channel2]_enable'),1)
    def test_config_and_source_failures_precede_mutation(self):
        for change in [dict(from_deck=1),dict(moves=['sync','filter_sweep_out']),dict(incoming_nudge_ms=30),dict(outgoing_anchor_seconds=210),dict(incoming_cue_seconds=205)]:
            e={**self.event,**change}
            with self.assertRaises(ValueError):handoff.validate_events([e])
        for key,value in [('wet',.750001),('wet',.8),('wet',float('nan')),('echo_beats',True),('max_late_seconds',.1),('slot',True),('unknown',1)]:
            e=copy.deepcopy(self.event);e['fx_combo'][key]=value
            with self.assertRaises(ValueError):handoff.validate_events([e])
        with self.assertRaises(ValueError):handoff.validate_events([self.event,dict(op='transition',moves=['echo_out_exit'])])
        with patch.object(handoff.pp,'probe_source',return_value=(213.44,44100)),patch.object(handoff.pp,'source_notes',return_value='mandatory_end_seconds=200'):
            # Exercise the actual source validator, not the session's source stub.
            with self.assertRaises(ValueError):self.real_sources(self.event)
        self.assertEqual(self.api.writes,[])
    def test_missed_anchor_stops_both_instead_of_using_next_bar(self):
        with patch.object(runner,'read_source_clock',return_value=(190.6,.6)),redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError,'Missed prepared'):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    handoff.perform(self.api,self.event,9995)
        self.assertEqual(self.api.get('[Channel1]','play'),0)
        self.assertEqual(self.api.get('[Channel2]','play'),0)
    def test_manifest_signature_ignores_runtime_rack_save_not_identity(self):
        path=Path(self.event['fx_combo']['effects_xml'])
        signature=handoff.manifest_signature(path)
        path.write_text(path.read_text().replace('</MixxxEffects>','<EffectRacks><Temporary>Echo</Temporary></EffectRacks></MixxxEffects>'))
        self.assertEqual(handoff.manifest_signature(path),signature)
        path.write_text(path.read_text().replace('org.mixxx.effects.echo','org.mixxx.effects.reverb'))
        self.assertNotEqual(handoff.manifest_signature(path),signature)
    def test_armed_child_calibrates_source_epoch_and_joins(self):
        class Pipe:
            def __init__(self,lines=()):self.lines=iter(lines);self.written=[];self.closed=False
            def write(self,s):self.written.append(s)
            def flush(self):pass
            def readline(self):return next(self.lines,'')
            def close(self):self.closed=True
        child=Mock(stdin=Pipe(),stdout=Pipe(['{"ready":true}\n','{"clock_seconds":1.0}\n']),returncode=0)
        child.poll.return_value=0
        with patch.object(handoff.subprocess,'Popen',return_value=child),patch.object(handoff.select,'select',return_value=([1],[],[])),patch.object(handoff.time,'monotonic',side_effect=[10.,10.004]),redirect_stdout(io.StringIO()):
            self.real_child_execute({},9995,lambda:12.)
        command=json.loads(child.stdin.written[-1])
        self.assertAlmostEqual(command['epoch'],2.998)
        child.wait.assert_called_once();child.terminate.assert_not_called()
        self.assertTrue(child.stdin.closed and child.stdout.closed)
    def test_slow_clock_calibration_cancels_before_source_gate(self):
        child=Mock(returncode=None)
        child.stdout.readline.side_effect=['{"ready":true}\n','{"clock_seconds":1.0}\n']
        child.poll.return_value=None;child.stdin.closed=False;child.stdout.closed=False
        gate=Mock()
        with patch.object(handoff.subprocess,'Popen',return_value=child),patch.object(handoff.select,'select',return_value=([1],[],[])),patch.object(handoff.time,'monotonic',side_effect=[10.,10.02]):
            with self.assertRaisesRegex(RuntimeError,'calibration RTT'):
                self.real_child_execute({},9995,gate)
        gate.assert_not_called();child.terminate.assert_called_once();child.wait.assert_called_once()
    def test_separated_recipe_rejects_sync_and_allows_two_shared_exits(self):
        e=copy.deepcopy(self.event);e['technique']='echo_filter_exit';e['moves']=['eq_restore']
        e['fx_combo'].update(entry_after_fade=True,effect_start_beat=8,filter_rise_beats=4)
        e['transition_beats']=16
        handoff.validate_events([e,copy.deepcopy(e)])
        e['moves']=['sync']
        with self.assertRaises(ValueError):handoff.validate_events([e])
    def test_two_sequential_exits_cache_their_own_original_pairs(self):
        second=copy.deepcopy(self.event)
        second.update(from_deck=1,to_deck=2,from_track_id=self.event['to_track_id'],to_track_id=self.event['from_track_id'],outgoing_anchor_seconds=180.245578)
        second['outgoing_phase_anchor']['planned_anchor_beat_index']=300
        def originals(event):
            return self.originals if event['from_deck']==2 else list(reversed(self.originals))
        with patch.object(handoff,'sources',side_effect=originals),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[self.event,second],9995):
                session=self.api._combo1_handoff
                self.assertEqual(session.prepared_sources[0][0][0],Path('/synthetic/A.wav'))
                self.assertEqual(session.prepared_sources[1][0][0],Path('/synthetic/B.wav'))
    def test_full_plan_dry_run_has_no_control_connection(self):
        plan=dict(events=[self.event],tracks=[])
        with patch('hands.source_cutoffs.prepare_plan',side_effect=lambda p,**kw:p),patch.object(runner,'MixxxControl') as control,redirect_stdout(io.StringIO()):
            runner.run_plan(plan,port=1,dry_run=True,max_events=None)
        control.assert_not_called()
    def test_no_fx_events_have_zero_new_requirements(self):
        api=Mock()
        with handoff.session_for_events(api,[dict(op='start',deck=1)],9995):pass
        api.get.assert_not_called();api.set.assert_not_called()
    def test_unknown_combo_does_not_fall_through_to_old_transition(self):
        e=copy.deepcopy(self.event);e['fx_combo']['name']='unsupported'
        with self.assertRaises(ValueError),handoff.session_for_events(self.api,[e],9995):pass
        self.assertEqual(self.api.writes,[])

    def overlap_event(self,**fx):
        e=copy.deepcopy(self.event)
        e.update(technique='echo_filter_exit',transition_beats=16,moves=['eq_restore'])
        e['fx_combo'].update({**dict(entry_after_fade=True,effect_start_beat=8,filter_rise_beats=4),**fx})
        return e
    def test_held_outgoing_and_beat_lock_reach_the_native_score_and_the_button_is_released(self):
        # Incoming enters two bars before the outgoing starts to fade; one beat lock.
        e=self.overlap_event(incoming_lead_beats=24,outgoing_hold_beats=8,phase_lock=True)
        c=handoff.config(e)
        self.assertEqual(handoff.timeline_beats(e,c),26)
        text=handoff.entry_description(e,c)
        self.assertIn('16beat EXIT after 8beats held at full',text)
        self.assertIn('one-time beat lock',text)
        self.api.values['[Channel1]','orientation']=0
        self.api.values['[Channel2]','orientation']=2
        seen={}
        def native(score,port,gate):
            seen.update(score)
            self.assertEqual(self.api.get('[Channel1]','orientation'),1)
            self.api.set('[Channel1]','beatsync_phase',1) # an interrupted pulse would leave it held
            self.native_success(score,port,gate)
        with patch.object(handoff,'child_execute',side_effect=native),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,e,9995)
        self.assertEqual((seen['outgoing_hold_beats'],seen['incoming_lead_beats'],seen['phase_lock']),(8,24,True))
        self.assertEqual(self.api.get('[Channel1]','beatsync_phase'),0)
        self.assertEqual(self.api.get('[Channel1]','orientation'),0)
        # The lock never becomes a tempo sync, a sync mode, a jump or a nudge; the one position write is the
        # park of the paused incoming on its authored cue, made before the native timeline.
        self.assertFalse([w for w in self.api.writes if w[1] in ('beatsync','beatsync_tempo','sync_enabled','rate','rate_ratio') or 'beatjump' in w[1]])
        seeks=[w for w in self.api.writes if w[1]=='playposition']
        self.assertEqual([w[0] for w in seeks],['[Channel1]'])
        self.assertAlmostEqual(seeks[0][2]*211.36,19.5884,places=6)
    def test_default_separated_recipe_sends_no_hold_and_no_lock(self):
        e=self.overlap_event()
        c=handoff.config(e)
        self.assertEqual((c['outgoing_hold_beats'],c['phase_lock'],c['incoming_lead_beats']),(0,False,0))
        self.assertEqual(handoff.timeline_beats(e,c),32)
        self.assertEqual(handoff.entry_description(e,c),'16beat EXIT then 16beat clean fade-in, NO foreground overlap')
    def test_hold_and_lock_are_refused_where_they_cannot_work(self):
        for fx in [dict(incoming_lead_beats=20),                       # starts before the anchor, nothing holds the outgoing
                   dict(incoming_lead_beats=20.5,outgoing_hold_beats=4),
                   dict(incoming_lead_beats=49,outgoing_hold_beats=32),
                   dict(outgoing_hold_beats=33),dict(outgoing_hold_beats=-1),dict(outgoing_hold_beats=float('nan')),dict(outgoing_hold_beats=True),
                   dict(phase_lock=True),                              # nothing to lock to without an overlap
                   dict(phase_lock=True,incoming_lead_beats=.5),
                   dict(phase_lock=1,incoming_lead_beats=16),dict(phase_lock='yes',incoming_lead_beats=16)]:
            with self.assertRaises(ValueError,msg=str(fx)):handoff.config(self.overlap_event(**fx))
        for fx in [dict(outgoing_hold_beats=4),dict(phase_lock=True)]:  # the old synced crossfader mode has neither
            e=copy.deepcopy(self.event);e['fx_combo'].update(fx)
            with self.assertRaises(ValueError,msg=str(fx)):handoff.config(e)
        handoff.config(self.overlap_event(incoming_lead_beats=20,outgoing_hold_beats=4,phase_lock=True))
        handoff.config(self.overlap_event(incoming_lead_beats=48,outgoing_hold_beats=32))
    def test_the_echo_may_switch_on_while_the_outgoing_is_still_held_at_full(self):
        # Incoming and Echo start together four bars before the outgoing fades, so the Echo is fed a full-level deck.
        e=self.overlap_event(incoming_lead_beats=32,outgoing_hold_beats=16,effect_start_beat=-16,phase_lock=True)
        c=handoff.config(e)
        self.assertEqual(handoff.timeline_beats(e,c),34)                # the exit and its tail do not move
        self.assertEqual(handoff.fader_gains(e,c,0),(1.,0.))
        self.assertEqual(handoff.fader_gains(e,c,16),(1.,1.))
        self.assertEqual(handoff.fader_gains(e,c,24),(.5,1.))
        self.assertEqual(handoff.fader_gains(e,c,40),(0.,1.))
        text=handoff.effect_description(e,c)
        self.assertIn('switch on 16 beats before the outgoing fade starts, with the outgoing fader at 100% and the incoming at 0%',text)
        self.assertIn('wet 0.5, feedback 0.35, repeats 0.75 beat apart, high-pass up over 4 beats, 2 beats of tail',text)
        self.api.values['[Channel1]','orientation']=0
        self.api.values['[Channel2]','orientation']=2
        seen={}
        def native(score,port,gate):
            seen.update(score);self.native_success(score,port,gate)
        with patch.object(handoff,'child_execute',side_effect=native),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,e,9995)
        self.assertEqual((seen['effect_start_beat'],seen['outgoing_hold_beats'],seen['incoming_lead_beats']),(-16,16,32))
        # The saved recipe says where its own Echo sits: half-way down the fade, with nothing under it.
        plain=self.overlap_event()
        self.assertIn('switch on 8 beats into the outgoing fade, with the outgoing fader at 50% and the incoming at 0%',handoff.effect_description(plain,handoff.config(plain)))
        at_fade=self.overlap_event(incoming_lead_beats=24,outgoing_hold_beats=8,effect_start_beat=0)
        self.assertIn('switch on as the outgoing fade starts, with the outgoing fader at 100% and the incoming at 50%',handoff.effect_description(at_fade,handoff.config(at_fade)))
        one=self.overlap_event(incoming_lead_beats=20,outgoing_hold_beats=4,effect_start_beat=-1)
        self.assertIn('switch on 1 beat before the outgoing fade starts',handoff.effect_description(one,handoff.config(one)))
        # The old crossfader mode has no channel faders to report.
        legacy=handoff.effect_description(self.event,handoff.config(self.event))
        self.assertIn('switch on 16 beats into the outgoing fade; wet 0.5',legacy)
    def test_an_echo_before_the_handoff_itself_is_refused(self):
        for fx in [dict(effect_start_beat=-1),                             # nothing holds the outgoing
                   dict(effect_start_beat=-8.5,outgoing_hold_beats=8,incoming_lead_beats=24),
                   dict(effect_start_beat=-33,outgoing_hold_beats=32,incoming_lead_beats=48),
                   dict(effect_start_beat=float('nan')),dict(effect_start_beat=float('-inf')),dict(effect_start_beat=True),
                   dict(effect_start_beat=13)]:                             # the filter rise must still fit inside the fade
            with self.assertRaises(ValueError,msg=str(fx)):handoff.config(self.overlap_event(**fx))
        e=copy.deepcopy(self.event);e['fx_combo'].update(effect_start_beat=-1)  # the old synced crossfader mode has no hold
        with self.assertRaises(ValueError):handoff.config(e)
        handoff.config(self.overlap_event(effect_start_beat=-32,outgoing_hold_beats=32,incoming_lead_beats=48))
        handoff.config(self.overlap_event(effect_start_beat=-8,outgoing_hold_beats=8))  # Echo first, the incoming after the fade
    def test_a_held_beat_lock_button_is_refused_before_deck_writes(self):
        e=self.overlap_event(incoming_lead_beats=16,phase_lock=True)
        self.api.values['[Channel1]','orientation']=0
        self.api.values['[Channel2]','orientation']=2
        self.api.values['[Channel1]','beatsync_phase']=1
        with redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                n=len(self.api.writes)
                with self.assertRaisesRegex(ValueError,'already held'):
                    handoff.perform(self.api,e,9995)
                self.assertEqual(len(self.api.writes),n)
    def test_level_estimate_tells_a_gap_from_a_dip_from_a_full_blend(self):
        level=lambda **fx:handoff.level_range(dict(transition_beats=16),{**handoff.DEFAULTS,'entry_after_fade':True,**fx})
        self.assertEqual(level(),(-60.0,16.0,0.0))                        # the saved recipe: silence between the songs
        self.assertEqual(level(incoming_lead_beats=16),(-3.0,8.0,0.0))    # both faders cross: a dip halfway
        low,_,high=level(incoming_lead_beats=24,outgoing_hold_beats=8)    # incoming up first: never below one deck
        self.assertEqual((low,high),(0.0,1.0))
        low,_,high=level(incoming_lead_beats=32,outgoing_hold_beats=16,incoming_fade_beats=32)
        self.assertTrue(-1.1<=low<=0 and 0<=high<=1.1)
        self.assertIsNone(handoff.level_range(dict(transition_beats=32),dict(handoff.DEFAULTS)))

    def test_a_run_may_hold_more_than_two_exits_up_to_the_bound(self):
        e=self.overlap_event()
        handoff.validate_events([copy.deepcopy(e) for _ in range(5)])          # five in one anthology
        handoff.validate_events([copy.deepcopy(e) for _ in range(handoff.MAX_COMBO_EVENTS)])
        with self.assertRaisesRegex(ValueError,'At most'):
            handoff.validate_events([copy.deepcopy(e) for _ in range(handoff.MAX_COMBO_EVENTS+1)])
    def test_a_refusal_before_the_epoch_can_leave_the_outgoing_playing_for_a_long_set(self):
        # The gate misses its beat: the native timeline never started, nothing audible changed.
        with patch.object(runner,'read_source_clock',return_value=(190.6,.6)),redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError,'Missed prepared'):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    handoff.perform(self.api,self.event,9995,keep_outgoing_on_refusal=True)
                    self.fail('perform must raise')
        self.assertEqual(self.api.get('[Channel2]','play'),1)      # outgoing still playing
        self.assertEqual(self.api.get('[Channel1]','play'),0)      # incoming still parked
        self.assertNotIn(('[Channel2]','mute',1),self.api.writes)
        self.assertNotIn(('[Channel2]','play',0),self.api.writes)
        for d in (1,2):                                            # every deck control put back
            self.assertEqual(self.api.get(f'[Channel{d}]','loop_enabled'),0)
            self.assertEqual(self.api.get(f'[Channel{d}]','quantize'),1)
            self.assertEqual(self.api.get(f'[Channel{d}]','volume'),1)
            self.assertEqual(self.api.get(f'[Channel{d}]','mute'),0)
        self.assertEqual(self.api.get('[EffectRack1_EffectUnit2_Effect3]','loaded'),0)   # session closed and unit restored
    def test_a_failure_after_the_epoch_still_stops_both_even_for_a_long_set(self):
        def native(score,port,gate):
            gate()                                   # the beat was caught, the timeline started
            raise RuntimeError('late handoff acknowledgement')
        with redirect_stdout(io.StringIO()),patch.object(handoff,'child_execute',side_effect=native):
            with self.assertRaisesRegex(RuntimeError,'late handoff'):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    handoff.perform(self.api,self.event,9995,keep_outgoing_on_refusal=True)
        for d in (1,2):self.assertEqual(self.api.get(f'[Channel{d}]','play'),0)
    def test_an_unexpected_transport_is_never_left_playing(self):
        # Asked to keep the outgoing, but the incoming is somehow playing: fall back to stopping both.
        def native(score,port,gate):
            self.api.values['[Channel1]','play']=1
            raise RuntimeError('Native handoff refused preparation; see its error above')
        with redirect_stdout(io.StringIO()),patch.object(handoff,'child_execute',side_effect=native):
            with self.assertRaises(RuntimeError):
                with handoff.session_for_events(self.api,[self.event],9995):
                    self.api.values['[Channel2]','play']=1
                    handoff.perform(self.api,self.event,9995,keep_outgoing_on_refusal=True)
        for d in (1,2):self.assertEqual(self.api.get(f'[Channel{d}]','play'),0)

    def test_incoming_parked_on_mixxx_own_cue_marker_is_put_back_when_quantize_goes_off(self):
        # Found 2026-12-24 on Lil' Kim "Crush On You (feat. Lil Doug & Afroman)": cue 0.2381 s is also Mixxx's
        # beat-snapped intro marker; with quantize off Mixxx moved the paused deck to the raw marker at 0.0131 s.
        api=self.api
        plain_set=api.set
        def mixxx_set(g,k,v):
            plain_set(g,k,v)
            if (g,k,v)==('[Channel1]','quantize',0) and api.get(g,'play')==0:
                api.values[g,'playposition']=.0131/211.36          # Mixxx follows the marker
        api.set=mixxx_set
        seen={}
        def native(score,port,gate):
            seen['position']=api.get('[Channel1]','playposition')*score['in_duration']
            self.native_success(score,port,gate)
        with patch.object(handoff,'child_execute',side_effect=native),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(api,[self.event],9995):
                api.values['[Channel2]','play']=1
                handoff.perform(api,self.event,9995)
        self.assertAlmostEqual(seen['position'],19.5884,places=6)     # back on the authored cue before the native prepare
        quantize_off=api.writes.index(('[Channel1]','quantize',0))
        park=[i for i,w in enumerate(api.writes) if w[:2]==('[Channel1]','playposition')]
        self.assertEqual(len(park),1)                                # one park, to the authored cue, after quantize is off
        self.assertGreater(park[0],quantize_off)
        self.assertAlmostEqual(api.writes[park[0]][2]*211.36,19.5884,places=6)
        self.assertFalse([w for w in api.writes if w[:2]==('[Channel2]','playposition')])   # the playing deck is never sought

    def test_tempo_lock_comes_with_the_beat_lock_and_reaches_the_native_score(self):
        e=self.overlap_event(incoming_lead_beats=20,outgoing_hold_beats=4,phase_lock=True,tempo_lock=True)
        self.assertIn('one-time tempo and beat lock',handoff.entry_description(e,handoff.config(e)))
        for fx in [dict(tempo_lock=True),dict(tempo_lock=True,incoming_lead_beats=16),      # never without the beat lock
                   dict(tempo_lock=1,phase_lock=True,incoming_lead_beats=16)]:
            with self.assertRaises(ValueError,msg=str(fx)):handoff.config(self.overlap_event(**fx))
        legacy=copy.deepcopy(self.event);legacy['fx_combo'].update(tempo_lock=True)
        with self.assertRaises(ValueError):handoff.config(legacy)
        self.api.values['[Channel1]','orientation']=0
        self.api.values['[Channel2]','orientation']=2
        seen={}
        def native(score,port,gate):
            seen.update(score)
            self.api.set('[Channel1]','beatsync_tempo',1)   # an interrupted pulse would leave it held
            self.native_success(score,port,gate)
        with patch.object(handoff,'child_execute',side_effect=native),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,e,9995)
        self.assertEqual((seen['tempo_lock'],seen['phase_lock']),(True,True))
        self.assertEqual(self.api.get('[Channel1]','beatsync_tempo'),0)
        # The handoff itself never writes a rate: settling the tempo afterwards is the runner's glide.
        self.assertFalse([w for w in self.api.writes if w[1] in ('rate','rate_ratio','sync_enabled','beatsync')])
        held=self.overlap_event(incoming_lead_beats=16,phase_lock=True,tempo_lock=True)
        for d in (1,2):self.api.values[f'[Channel{d}]','play']=0        # a fresh run: both decks stopped again
        self.api.values['[Master]','crossfader']=0
        self.api.values['[Channel1]','playposition']=19.5884/211.36
        self.api.values['[Channel1]','beatsync_tempo']=1
        with redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[held],9995):
                self.api.values['[Channel2]','play']=1
                n=len(self.api.writes)
                with self.assertRaisesRegex(ValueError,'already held'):handoff.perform(self.api,held,9995)
                self.assertEqual(len(self.api.writes),n)

    def voice_event(self,**fx):
        """The new song 48 beats early and up after 16; the old band gone 32 beats before the old voice."""
        e=self.overlap_event(outgoing_hold_beats=32,incoming_lead_beats=48,incoming_fade_beats=16,effect_start_beat=-8,
                             filter_rise_beats=4,band_out_start_beat=-24,band_out_beats=8)
        e['fx_combo'].update(fx);e['from_stem_file']='/synthetic/A.stem.mp4'
        e['outgoing_phase_anchor']['planned_anchor_beat_index']=167;e['outgoing_anchor_seconds']=.245578+167*.6
        return e
    def parts(self,count=4):
        self.api.values.update({('[Channel2]','playposition'):100/213.44,('[Channel1]','orientation'):0,('[Channel2]','orientation'):2})
        self.api.values['[Channel2]','stem_count']=count
        for n in range(1,5):self.api.values[f'[Channel2_Stem{n}]','volume']=1;self.api.values[f'[Channel2_Stem{n}]','mute']=0
    def test_voice_carry_over_reaches_the_native_score_and_puts_the_parts_back(self):
        e=self.voice_event();self.parts()
        def native(score,port,gate):
            self.assertEqual((score['band_out_start_beat'],score['band_out_beats']),(-24,8))
            for n in (1,2,3):self.api.set(f'[Channel2_Stem{n}]','volume',0)
            self.native_success(score,port)
        with patch.object(handoff,'child_execute',side_effect=native),patch.object(handoff,'played_file',side_effect=lambda event,key:Path(event[key])),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[e],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,e,9995)
        for n in range(1,5):self.assertEqual(self.api.get(f'[Channel2_Stem{n}]','volume'),1)
    def test_a_plain_exit_sends_nothing_new_to_a_player_built_before(self):
        seen=[]
        with patch.object(handoff,'child_execute',side_effect=lambda score,port,gate:(seen.append(score),self.native_success(score,port))),redirect_stdout(io.StringIO()):
            with handoff.session_for_events(self.api,[self.event],9995):
                self.api.values['[Channel2]','play']=1
                handoff.perform(self.api,self.event,9995)
        self.assertFalse(set(handoff.VOICE_FIELDS)&set(seen[0]))
    def test_voice_carry_over_refuses_holes_and_a_missing_copy(self):
        for change,why in [(dict(band_out_beats=None),'needs both'),(dict(band_out_beats=2),'length'),(dict(band_out_start_beat=-33),'exit start|outside'),
                           (dict(band_out_start_beat=12),'outside'),(dict(incoming_lead_beats=32),'before the next song starts')]:
            with self.subTest(change),self.assertRaisesRegex(ValueError,why):handoff.config(self.voice_event(**change))
        e=self.voice_event();e.pop('from_stem_file')
        with self.assertRaisesRegex(ValueError,'separated copy'):handoff.config(e)
        plain=self.overlap_event();plain['from_stem_file']='/synthetic/A.stem.mp4'
        with self.assertRaisesRegex(ValueError,'only used by a voice carry-over'):handoff.config(plain)
        self.assertEqual(handoff.config(self.voice_event())['band_out_beats'],8)
    def test_the_copy_must_be_the_current_one_of_this_song(self):
        e=self.voice_event()
        with patch('brain.stem_separation.load_record',return_value=dict(stem_file='/synthetic/A.stem.mp4')):
            self.assertEqual(handoff.played_file(e,'from_track_id'),Path('/synthetic/A.stem.mp4'))
            self.assertEqual(handoff.played_file(e,'to_track_id'),Path('/synthetic/B.wav').resolve())
        for record in (None,dict(stem_file='/synthetic/older.stem.mp4')):
            with patch('brain.stem_separation.load_record',return_value=record),self.assertRaisesRegex(ValueError,'brain.stem_separation make'):
                handoff.played_file(e,'from_track_id')
    def test_a_deck_without_parts_or_with_a_moved_part_is_refused_before_deck_writes(self):
        for change,why in [(lambda:self.parts(0),'does not hold a separated song'),(lambda:(self.parts(),self.api.values.update({('[Channel2_Stem1]','volume'):.4})),'all four parts')]:
            with self.subTest(why):
                self.api=Fake();change();e=self.voice_event()
                with patch.object(handoff,'child_execute') as native,patch.object(handoff,'played_file',side_effect=lambda event,key:Path(event[key])),redirect_stdout(io.StringIO()),self.assertRaisesRegex(ValueError,why):
                    with handoff.session_for_events(self.api,[e],9995):
                        self.api.values['[Channel2]','play']=1;before=len(self.api.writes)
                        try:handoff.perform(self.api,e,9995)
                        finally:self.assertFalse([w for w in self.api.writes[before:] if w[0].startswith('[Channel')])
                native.assert_not_called()
    def test_the_level_estimate_counts_the_band_leaving(self):
        e=self.voice_event();c=handoff.config(e);e['from_voice_level_db']=-6.
        self.assertEqual(handoff.outgoing_gain(e,c,8),1.)
        self.assertAlmostEqual(handoff.outgoing_gain(e,c,16),10**(-6/20),places=6)
        self.assertAlmostEqual(handoff.outgoing_gain(e,c,40),.5*10**(-6/20),places=6)
        low,at,high=handoff.level_range(e,c)
        self.assertGreater(low,-1.);self.assertLess(high,3.1)
        text=handoff.voice_description(e,c)
        self.assertIn('leave over 8 beats, starting 40 beats before it is gone',text);self.assertIn('alone over the new song for the last 32 beats',text);self.assertIn('100%',text)
        self.assertEqual(handoff.voice_description(self.event,handoff.config(self.event)),'')

if __name__=='__main__':unittest.main()
