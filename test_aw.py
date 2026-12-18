import unittest
from unittest.mock import patch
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
            props={'media.class':'Stream/Output/Audio','media.role':role}
            self.assertEqual(watcher.media_stream([{'info':dict(state=state,props=props)}]),expected)

    def test_decoder_pause(self):
        media=watcher.MediaActivity()
        samples=[{1:10},{1:20},{1:20},{}]
        with (patch.object(watcher,'decoding',side_effect=samples),
              patch.object(watcher,'command',return_value='[]')):
            self.assertEqual([media.sample(t) for t in (0,16,32,48)],[False,True,False,False])

    def test_transport(self):
        for state in ('Playing','Paused','Stopped'):
            with patch.object(watcher,'command',side_effect=['org.mpris.MediaPlayer2.test 123',f's "{state}"']):
                self.assertEqual(watcher.playing(),state=='Playing')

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
