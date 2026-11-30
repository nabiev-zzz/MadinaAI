import unittest
from types import SimpleNamespace

from app.voice.speech import choose_preferred_voice, edge_rate, edge_volume


class SpeechConfigurationTests(unittest.TestCase):
    def test_default_edge_rate_is_normal_speed(self):
        self.assertEqual(edge_rate(175), "+0%")

    def test_edge_rate_is_clamped(self):
        self.assertEqual(edge_rate(300), "+50%")
        self.assertEqual(edge_rate(80), "-50%")

    def test_edge_volume_uses_percent_offset(self):
        self.assertEqual(edge_volume(0.9), "-10%")
        self.assertEqual(edge_volume(1.0), "+0%")
        self.assertEqual(edge_volume(0.0), "-100%")

    def test_neural_playback_uses_raw_stream_without_numpy(self):
        import ast
        from pathlib import Path

        source = Path("app/voice/speech.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "RawOutputStream"
        ]
        self.assertTrue(calls, "Neural playback should use NumPy-free RawOutputStream")
        self.assertFalse(
            any(
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "play"
                for node in ast.walk(tree)
            ),
            "sounddevice.play() requires NumPy",
        )

    def test_uzbek_voice_is_preferred(self):
        russian = SimpleNamespace(name="Microsoft Irina Desktop", languages=(), id="ru")
        uzbek = SimpleNamespace(name="Uzbek Madina", languages=("uz-UZ",), id="uz")
        self.assertIs(choose_preferred_voice([russian, uzbek]), uzbek)

    def test_female_voice_is_fallback_when_no_uzbek_voice_exists(self):
        first = SimpleNamespace(name="Microsoft David", languages=(), id="male")
        female = SimpleNamespace(name="Microsoft Zira", languages=(), id="female")
        self.assertIs(choose_preferred_voice([first, female]), female)


if __name__ == "__main__":
    unittest.main()
