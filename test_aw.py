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
