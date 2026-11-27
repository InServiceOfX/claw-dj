"""Offline source lifecycle tests; no personal library or live Mixxx connection."""
from contextlib import redirect_stdout, closing
import copy
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from hands import fx_combos as fx

FIXTURE = Path(__file__).parent/'fixtures/fx_combo_score.json'
BINARY = fx.ROOT/'core-rust/target/release/clawdj'


class Fake:
    def __init__(self, score):
        self.data, self.writes, self.closed = {}, [], False
        self.score = score
        g,u,e,_=fx.groups(score)
        for group,key,_ in fx.settings(score):
            self.data[group,key]=.1
        for k,v in [('mute',0),('loop_enabled',0),('track_loaded',0),('play',0),('playposition',0),
                    ('loop_start_position',-1),('loop_end_position',-1)]:
            self.data[g,k]=v
        self.data['[AutoDJ]','enabled']=0
        for d in range(1,5):
            self.data[f'[Channel{d}]','play']=0
        for key,value in [('num_decks',4),('num_samplers',0),('num_microphones',0),('num_auxiliaries',0)]:
            self.data['[Master]',key]=value
        self.data[u,'enabled']=1
        self.data[u,'mix_mode']=0
        self.data[e,'loaded']=1
        for key in ('parameter1_loaded','parameter2_loaded','parameter3_loaded','parameter4_loaded',
                    'button_parameter1_loaded','button_parameter2_loaded'):
            self.data[e,key]=1
        for s in (1,2):
            self.data[f'[EffectRack1_EffectUnit2_Effect{s}]','enabled']=0
        for route in ('[Channel1]','[Channel2]','[Channel4]','[Master]','[Headphone]'):
            self.data[u,f'group_{route}_enable']=0
    def get(self,g,k):
        if (g,k) not in self.data:
            raise ValueError(f'Missing control {g},{k}')
        return self.data[g,k]
    def set(self,g,k,v):
        self.writes.append((g,k,v))
        self.data[g,k]=v
        if k=='eject' and v==1:
            self.data[g,'track_loaded']=0
    def load(self,d,path,play=False):
        assert not play
        g=f'[Channel{d}]'
        self.data.update({(g,'track_loaded'):1,(g,'duration'):300,(g,'track_samplerate'):44100,(g,'bpm'):90})
    def close(self):
        self.closed=True


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source=(Path(self.tmp.name)/'original.wav').resolve()
        self.source.write_bytes(b'untouched-original-fixture')
        self.index=Path(self.tmp.name)/'index.sqlite'
        with closing(sqlite3.connect(self.index)) as db, db:
            db.execute('CREATE TABLE tracks(track_id TEXT,available INTEGER,dj_notes TEXT)')
            db.execute('INSERT INTO tracks VALUES (?,1,?)',(str(self.source),''))
        self.score=json.loads(FIXTURE.read_text())
        self.api=Fake(self.score)
        self.factory=Mock(return_value=self.api)
        self.compile=patch.object(fx,'compile_score',return_value=[{'seconds':0}]).start()
        self.addCleanup(patch.stopall)
        patch.object(fx.pp,'active_runners',return_value=[]).start()
    def notes(self,text):
        with closing(sqlite3.connect(self.index)) as db, db:
            db.execute('UPDATE tracks SET dj_notes=?',(text,))
    def run_score(self,**kwargs):
        with redirect_stdout(io.StringIO()):
            return fx.perform(self.source,self.score,index=self.index,api_factory=self.factory,
                              confirmations=['echo','filter','post_fader'],runner=lambda *a:None,**kwargs)
    def test_default_dry_run_does_not_connect_or_modify(self):
        before=self.source.read_bytes()
        self.run_score()
        self.factory.assert_not_called()
        self.assertEqual(self.source.read_bytes(),before)
        self.assertEqual(self.api.writes,[])
    def test_hard_source_end_and_malformed_skip_refuse_without_connection(self):
        for notes in ['mandatory_end_seconds=30','mandatory_skip skip_from_seconds=15 skip_to_seconds=20',
                      'mandatory_end_seconds=oops','mandatory_start_seconds=20']:
            with self.subTest(notes=notes):
                self.notes(notes)
                with self.assertRaises(ValueError):self.run_score(live=True)
                self.factory.assert_not_called()
    def test_missing_index_refuses_without_connection(self):
        self.index.unlink()
        with self.assertRaises(ValueError):self.run_score()
        self.factory.assert_not_called()
    def test_effect_confirmation_needed_before_connection(self):
        with self.assertRaises(ValueError):
            fx.perform(self.source,self.score,live=True,index=self.index,
                       api_factory=self.factory,confirmations=[])
        self.factory.assert_not_called()
    def test_slip_refuses_any_hard_exclusion_even_outside_excerpt(self):
        self.score['combo']='slip_filter'
        self.notes('mandatory_end_seconds=200')
        with self.assertRaises(ValueError):self.run_score(live=True)
        self.factory.assert_not_called()
    def test_busy_deck_and_nonempty_reserved_refuse_zero_writes(self):
        for key in [('[Channel1]','play'),('[Channel3]','track_loaded'),('[Channel3]','loop_enabled')]:
            self.api.data[key]=1
            with self.assertRaises(ValueError):self.run_score(live=True)
            self.assertEqual(self.api.writes,[])
            self.api.data[key]=0
    def test_wrong_effect_and_shared_unit_refuse_zero_writes(self):
        for key in [('[EffectRack1_EffectUnit2_Effect3]','loaded'),
                    ('[EffectRack1_EffectUnit2_Effect3]','parameter1_loaded'),
                    ('[EffectRack1_EffectUnit2]','group_[Channel1]_enable'),
                    ('[EffectRack1_EffectUnit2_Effect1]','enabled')]:
            previous=self.api.data[key]
            self.api.data[key]=1-previous
            with self.assertRaises(ValueError):self.run_score(live=True)
            self.assertEqual(self.api.writes,[])
            self.api.data[key]=previous
    def test_first_microphone_historical_group_is_checked(self):
        self.api.data['[Master]','num_microphones']=2
        self.api.data['[EffectRack1_EffectUnit2]','group_[Microphone]_enable']=0
        self.api.data['[EffectRack1_EffectUnit2]','group_[Microphone2]_enable']=0
        self.run_score(live=True)
        self.assertEqual(self.api.get('[Channel3]','track_loaded'),0)

    def test_new_experiments_are_visible_to_shared_runner_guard(self):
        from hands.audition_transition import running_mix_processes
        for module in ['hands.fx_combos','hands.pitch_play','docs/live_experiments/phil_harris_combos.py']:
            ps=f'999999 1 python -m {module} --source song.mp3 --live\n'
            self.assertTrue(running_mix_processes(ps_output=ps,own_pid=50))

    def test_missing_snapshot_control_refuses_zero_writes(self):
        del self.api.data['[Channel3]','pregain']
        with self.assertRaises(ValueError):self.run_score(live=True)
        self.assertEqual(self.api.writes,[])
    def test_success_restores_every_touched_setting_and_ejects(self):
        before=dict(self.api.data)
        self.run_score(live=True)
        for g,k,_ in fx.settings(self.score):self.assertEqual(self.api.get(g,k),before[g,k],(g,k))
        self.assertEqual(self.api.get('[Channel3]','play'),0)
        self.assertEqual(self.api.get('[Channel3]','track_loaded'),0)
        self.assertEqual(self.api.get('[Channel3]','loop_enabled'),0)
        self.assertTrue(self.api.closed)
        self.assertFalse(any(g.startswith('[Master]') for g,k,v in self.api.writes))
    def test_scheduler_failure_or_keyboardinterrupt_still_ejects_restores(self):
        for exception in [RuntimeError('scheduler fail'),KeyboardInterrupt()]:
            self.api=Fake(self.score);self.factory.return_value=self.api
            before=dict(self.api.data)
            with self.assertRaises(type(exception)),redirect_stdout(io.StringIO()):
                fx.perform(self.source,self.score,live=True,index=self.index,api_factory=self.factory,
                           confirmations=['echo','filter','post_fader'],runner=Mock(side_effect=exception))
            self.assertEqual(self.api.get('[Channel3]','track_loaded'),0)
            for g,k,_ in fx.settings(self.score):self.assertEqual(self.api.get(g,k),before[g,k])
    def test_cleanup_attempts_stop_when_mute_raises(self):
        self.api.set=Mock(side_effect=RuntimeError('disconnected'))
        with self.assertRaises(RuntimeError):fx.cleanup(self.api,self.score,[])
        keys=[c.args[1] for c in self.api.set.call_args_list]
        self.assertIn('play',keys)
        self.assertIn('eject',keys)
    def test_source_notes_changed_during_load_refuses_scheduler_and_ejects(self):
        original_load=self.api.load
        def changed(*args,**kwargs):
            original_load(*args,**kwargs)
            self.notes('mandatory_end_seconds=20')
        self.api.load=changed
        runner=Mock()
        with self.assertRaises(ValueError),redirect_stdout(io.StringIO()):
            fx.perform(self.source,self.score,live=True,index=self.index,api_factory=self.factory,
                       confirmations=['echo','filter','post_fader'],runner=runner)
        runner.assert_not_called()
        self.assertEqual(self.api.get('[Channel3]','track_loaded'),0)

    def test_slip_cleanup_does_not_release_before_mute_and_stop(self):
        self.score['combo']='slip_filter'
        self.api=Fake(self.score);self.factory.return_value=self.api
        self.run_score(live=True)
        writes=self.api.writes
        release=next(i for i,(_,k,v) in enumerate(writes) if k=='beatlooproll_0.5_activate' and v==0)
        self.assertTrue(any(k=='mute' and v==1 for _,k,v in writes[:release]))
        self.assertTrue(any(k=='play' and v==0 for _,k,v in writes[:release]))
        self.assertEqual(self.api.get('[Channel3]','track_loaded'),0)

    def test_reconnect_cleanup_reports_first_failure_and_restores(self):
        original_cleanup=fx.cleanup
        calls=[]
        def flaky(api,score,saved):
            calls.append(1)
            if len(calls)==1:raise RuntimeError('first stream failed')
            return original_cleanup(api,score,saved)
        with patch.object(fx,'cleanup',side_effect=flaky),patch.object(fx.sys,'stderr',new_callable=io.StringIO) as err:
            self.run_score(live=True)
            self.assertIn('recovered',err.getvalue())
        self.assertEqual(self.factory.call_count,2)
        self.assertEqual(self.api.get('[Channel3]','track_loaded'),0)

    def test_child_is_joined_before_parent_cleanup(self):
        child=Mock();child.returncode=0;child.poll.return_value=None
        with patch.object(fx.subprocess,'Popen',return_value=child) as popen:
            fx.child_execute('binary',123,self.score)
        self.assertEqual(popen.call_args.args[0],['binary','fx-combo','--live','--port','123'])
        child.terminate.assert_called_once();child.wait.assert_called_once()


@unittest.skipUnless(BINARY.is_file(),'build clawdj release to test compiler CLI')
class CompilerTests(unittest.TestCase):
    def test_expanded_wet_cli_is_connection_free_and_still_bounded(self):
        base=json.loads(FIXTURE.read_text())
        for wet in [.45,.5,.6,.7]:
            events=fx.compile_score(BINARY,{**base,'wet':wet})
            self.assertTrue(any(e['key']=='mix' and e['value']==wet for e in events))
        for wet in [-.01,.700001,1.0]:
            with self.assertRaises(subprocess.CalledProcessError):
                fx.compile_score(BINARY,{**base,'wet':wet})

    def test_real_compiler_unusable_port_has_no_connection(self):
        score=json.loads(FIXTURE.read_text())
        for combo in fx.COMBOS:
            score.update(combo=combo,deliberate_cuts=True)
            result=subprocess.run([str(BINARY),'fx-combo','--port','1'],input=json.dumps(score),
                                  text=True,capture_output=True,check=True,timeout=10)
            events=json.loads(result.stdout)
            self.assertGreater(len(events),100)
            self.assertEqual(events,sorted(events,key=lambda e:e['seconds']))
    def test_real_compiler_denies_short_fades_cuts_and_unknown_fields(self):
        base=json.loads(FIXTURE.read_text())
        for change in [dict(fade_beats=8),dict(combo='echo_fader'),dict(surprise=True),dict(wet=.9)]:
            score={**base,**change}
            result=subprocess.run([str(BINARY),'fx-combo','--port','1'],input=json.dumps(score),
                                  text=True,capture_output=True,timeout=10)
            self.assertNotEqual(result.returncode,0)
            self.assertNotIn('not reachable',result.stderr)


if __name__=='__main__':unittest.main()
