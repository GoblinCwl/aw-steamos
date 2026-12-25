import unittest
from unittest.mock import patch
import pwd
try:
    pwd.getpwnam('deck')
except KeyError:
    with patch.object(pwd, 'getpwnam', return_value=pwd.getpwuid(__import__('os').getuid())):
        import main
else:
    import main
import watcher


class ActivityTests(unittest.TestCase):
    def test_overlay(self):
        props = "GAMESCOPE_FOCUSED_APP(CARDINAL) = 769\nGAMESCOPE_FOCUSED_APP_GFX(CARDINAL) = 42"
        with patch.object(watcher, "command", return_value=props):
            event = watcher.foreground("gamescope", {42: ("Example", "示例")})
        self.assertEqual(event["title"], "示例")
        self.assertEqual(event["appid"], "42")

    def test_shortcut(self):
        result = watcher.shortcut({"AppName": "示例", "LaunchOptions": "game.nds"})
        self.assertEqual(result, ("melonDS", "示例"))

    def test_ranking(self):
        events = [dict(data=dict(app=a, title=t), duration=d)
                  for a, t, d in [("A", "first", 2), ("B", "second", 3), ("A", "third", 4)]]
        result = main.summarize(events, "A", 1)
        self.assertEqual(result["total"], 9)
        self.assertEqual(result["top"], [dict(name="A", seconds=6)])

    def test_preferences(self):
        self.assertTrue(main.valid("idle", 3))
        self.assertFalse(main.valid("idle", True))
        self.assertFalse(main.valid("refresh", 0))

    def test_media_roles(self):
        for state,role,expected in [('running','Music',True),('idle','Movie',False),
                                    ('running','Game',False),('running',None,False)]:
            props={'media.class':'Stream/Output/Audio','media.role':role,'application.process.id':123}
            self.assertEqual(watcher.media_stream([{'info':dict(state=state,props=props)}],123),expected)

    def test_decoder_pause(self):
        media=watcher.MediaActivity()
        samples=[{('123',):10},{('123',):20},{('123',):20},{}]
        with (patch.object(watcher,'decoding',side_effect=samples),
              patch.object(watcher,'command',return_value='[]')):
            self.assertEqual([media.sample(t,123) for t in (0,16,32,48)],[False,True,False,False])

    def test_transport(self):
        for state in ('Playing','Paused','Stopped'):
            with patch.object(watcher,'command',side_effect=['org.mpris.MediaPlayer2.test 123',f's "{state}"']):
                self.assertEqual(watcher.playing(123),state=='Playing')

    def test_default_rank_count(self):
        with patch.object(main, "prefs") as prefs:
            prefs.read_text.side_effect = FileNotFoundError
            self.assertEqual(main.settings()["limit"], 5)
            prefs.read_text.side_effect = None
            prefs.read_text.return_value = '{"limit":3}'
            self.assertEqual(main.settings()["limit"], 3)
        events = [dict(data=dict(app=str(i)), duration=i) for i in range(1, 8)]
        self.assertEqual([x["name"] for x in main.summarize(events, "")["top"]],
                         ["7", "6", "5", "4", "3"])

    def test_kde_session(self):
        for desktop,locked,expected in [('KDE','no','kde-wayland'),('KDE','yes','waiting'),
                                        ('gamescope','no','gamescope'),('GNOME','no','waiting')]:
            info=f'User={watcher.os.getuid()}\nType=wayland\nDesktop={desktop}\nLockedHint={locked}'
            with patch.object(watcher,'command',side_effect=['1',info]):
                self.assertEqual(watcher.session(),expected)

    def test_kde_activity(self):
        monitor=watcher.DesktopMonitor()
        with patch.object(monitor,'client') as client:
            client.pid=123
            client.poll.return_value=('steam',42)
            self.assertEqual(monitor.poll(50),({'app':'steam','title':'steam','mode':'desktop','_owner':123},42))
            monitor.close()
            client.close.assert_called_once()

    def test_transient_timeout(self):
        with patch.object(watcher,'api',side_effect=[TimeoutError(),b'']), patch('builtins.print'):
            self.assertFalse(watcher.heartbeat('window','t',{}))
            self.assertTrue(watcher.heartbeat('window','t',{}))

    def test_gamescope_query(self):
        import json
        with patch('urllib.request.build_opener') as opener:
            client=opener.return_value
            client.open.return_value.__enter__.return_value.read.return_value=b'[[]]'
            main.today(None)
            query=json.loads(client.open.call_args.args[0].data)['query']
            self.assertIn('aw-watcher-window_',query[0])
            self.assertIn('"mode", ["gamescope"]',query[0])
            self.assertIn('aw-watcher-steamos-afk_',query[1])

    def test_pad_queue(self):
        def event(kind,value):
            return watcher.struct.pack('<IhBB',0,value,kind,0)
        initial=event(130,0)
        state=watcher.PadState()
        self.assertFalse(state.update(initial+event(2,300)))
        self.assertTrue(state.update(event(2,24000)))
        pad=watcher.PadMonitor()
        pad.pads['test']=5
        pad.states['test']=watcher.PadState()
        with patch.object(watcher.os,'read',side_effect=[initial,event(1,1),BlockingIOError()]):
            pad.drain()
        self.assertGreater(pad.last,0)
        last=pad.last
        with patch.object(watcher.os,'read',side_effect=[initial,BlockingIOError()]):
            pad.drain()
        self.assertEqual(pad.last,last)

    def test_steam_navigation(self):
        with patch.object(watcher.Path,'stat') as stat, patch.object(watcher.time,'time',return_value=100):
            stat.return_value.st_mtime=98
            self.assertEqual(watcher.navigation_time(50,'gamescope'),48)
            self.assertEqual(watcher.navigation_time(50,'desktop'),0)
            stat.return_value.st_mtime=60
            self.assertEqual(watcher.navigation_time(50,'gamescope'),0)

    def test_held_and_release(self):
        state=watcher.PadState(bytes([0,2]))
        for k,a,v,rest in [(1,0,1,0),(2,0,-21000,0),(2,1,0,-32767)]:
            state.update(watcher.struct.pack('<IhBB',0,v,k,a))
            state.update(b'')
            self.assertTrue(state.down)
            state.update(watcher.struct.pack('<IhBB',0,rest,k,a))
            self.assertFalse(state.down)

    def test_lost_gamepad(self):
        pad=watcher.PadMonitor()
        pad.pads['test']=9
        pad.states['test']=watcher.PadState()
        pad.states['test'].down.add((1,0))
        with patch.object(watcher.os,'read',side_effect=OSError), patch.object(watcher.os,'close'):
            pad.drain()
        self.assertFalse(pad.held)

    def test_foreground_only(self):
        with patch.object(watcher,'process_parent',side_effect=lambda i:{401:400,400:22,300:22}.get(i,0)):
            self.assertTrue(watcher.owns_media(400,401))
            self.assertFalse(watcher.owns_media(300,401))
            self.assertFalse(watcher.owns_media(0,401))
            with patch.object(watcher,'command',return_value='org.mpris.MediaPlayer2.test 401'):
                self.assertFalse(watcher.playing(300))
            p={'media.role':'Music','media.class':'Stream/Output/Audio','application.process.id':401}
            self.assertFalse(watcher.media_stream([{'info':{'props':p,'state':'running'}}],300))
            with (patch.object(watcher,'decoding',side_effect=[{('401',):1},{('401',):10}]),
                  patch.object(watcher,'command',return_value='[]')):
                m=watcher.MediaActivity()
                self.assertFalse(m.sample(0,300))
                self.assertFalse(m.sample(16,300))

    def test_remote_play_idle(self):
        self.assertIsNone(watcher.device_idle_seconds([195]*8+[196], .196))
        self.assertEqual(watcher.device_idle_seconds([4053,480,481], .481), .48)
        self.assertEqual(watcher.device_idle_seconds([], 120),120)

    def test_cloud_stream_owner(self):
        event = {"app": "CloudArc", "_owner": 101}
        self.assertEqual(watcher.media_owner(event), 0)
        self.assertNotIn("_owner", event)
        self.assertEqual(watcher.media_owner({"app":"Kodi","_owner":101}),101)

    def test_display_idle(self):
        for clocks,expected in [([210,3],3),([None,80],80),([None,None],None)]:
            with patch.object(watcher,'display_idle',side_effect=clocks):
                self.assertEqual(watcher.gamescope_idle(),expected)

    def test_interactive_skips_media(self):
        m=watcher.MediaActivity()
        with (patch.object(watcher,'decoding') as gpu,patch.object(watcher,'command') as cmd):
            for timeout in (60,180,1800):
                for t in range(0,timeout-36,4):
                    self.assertFalse(m.check(t,123,0,0,timeout))
                self.assertFalse(m.check(3600,123,3599,3599,timeout))
            gpu.assert_not_called()
            cmd.assert_not_called()

    def test_video_pause_and_resume(self):
        m=watcher.MediaActivity()
        last=0
        with (patch.object(watcher,'decoding',return_value={}) as gpu,
              patch.object(watcher,'playing',return_value=False) as player,
              patch.object(watcher,'command',return_value='[]')):
            for t in range(0,400,4):
                gpu.return_value={('123',):min(t,192)}
                if m.check(t,123,0,last,180):last=t
                self.assertEqual(t-last>=180,t>=372)
            self.assertEqual(last,192)
            count=gpu.call_count
            player.return_value=True
            self.assertFalse(m.check(416,123,0,last,180))
            self.assertEqual(gpu.call_count,count)
            self.assertTrue(m.check(420,123,0,last,180))
            self.assertTrue(m.check(436,123,0,420,180))
            self.assertFalse(m.check(440,123,440,440,180))
            self.assertEqual(m.previous,{})

    def test_idle_boundary_and_wakeup(self):
        m=watcher.MediaActivity()
        with (patch.object(watcher,'decoding',return_value={}) as gpu,
              patch.object(watcher,'command',return_value='[]')):
            calls=[]
            for t in range(0,240,4):
                gpu.reset_mock()
                m.check(t,123,0,0,180)
                if gpu.called:calls.append(t)
            self.assertEqual(calls,[144,160,176,180,228])
            self.assertFalse(m.check(240,123,240,240,180))
            self.assertFalse(m.slow)
