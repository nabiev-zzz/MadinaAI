import unittest
from unittest.mock import patch

from app.computer.browser import BrowserActionError, BrowserController, browser_action


class BrowserSessionSafetyTests(unittest.TestCase):
    def test_resume_does_not_launch_a_new_chrome_session(self):
        controller = BrowserController()
        with patch.object(controller, "_ensure_driver") as launch:
            with self.assertRaises(BrowserActionError):
                controller.resume_youtube_music()
            launch.assert_not_called()

    def test_stop_does_not_launch_a_new_chrome_session(self):
        controller = BrowserController()
        with patch.object(controller, "_ensure_driver") as launch:
            with self.assertRaises(BrowserActionError):
                controller.stop_youtube_music()
            launch.assert_not_called()

    def test_close_reports_when_controlled_chrome_is_not_open(self):
        controller = BrowserController()
        with patch("app.computer.browser._controller", controller):
            with self.assertRaises(BrowserActionError):
                browser_action("browser_close")


if __name__ == "__main__":
    unittest.main()
