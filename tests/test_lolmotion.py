import os
import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from lolmotion import ComedyWriter, QualityController, VoiceDirector, GrowthAnalyst, BugFixer, FALLBACKS, wrap_text, build_narration, pad_audio_to_duration, draw_animated_scene

class AgentTests(unittest.TestCase):
    def test_bugfixer_repairs_empty_and_whitespace_captions(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixer = BugFixer(tmp)
            story = {"title": "  عنوان   طنز ", "narration": " روایت   فارسی ", "scenes": [
                {"fa": "  متن فارسی  ", "en": " English  "}, {"fa": "", "en": "missing"}
            ]}
            fixed = fixer.repair_story(story, ["caption issue"])
            self.assertEqual(fixed["title"], "عنوان طنز")
            self.assertEqual(fixed["narration"], "روایت فارسی")
            self.assertEqual(fixed["scenes"], [{"fa": "متن فارسی", "en": "English"}])
            self.assertEqual(fixed["bugfix_notes"], ["caption issue"])

    def test_bugfixer_records_render_incident(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixer = BugFixer(tmp)
            fixed = fixer.recover_render_error({"id": "test-story", "title": "x", "scenes": []}, RuntimeError("render failed"), 0)
            fixer.save_report()
            report = json.loads((Path(tmp) / "bugfix_report.json").read_text(encoding="utf-8"))
            self.assertEqual(report[0]["story_id"], "test-story")
            self.assertIn("render failed", report[0]["error"])

    def test_fallback_narrations_are_long_enough_for_one_minute_video(self):
        for story in FALLBACKS:
            self.assertGreaterEqual(len(story["narration"].split()), 110)

    def test_writer_fallback_is_bilingual_original_story(self):
        story=ComedyWriter().write({"topic":"کار و پول","category":"work_money"})
        self.assertTrue(story["narration"])
        self.assertGreaterEqual(len(story["scenes"]),5)
        self.assertTrue(all(x["fa"] and x["en"] for x in story["scenes"]))

    def test_wrap_text_keeps_long_persian_captions_within_width(self):
        measure = lambda value: len(value)
        lines = wrap_text("این یک متن فارسی نسبتاً طولانی برای آزمون است", 12, measure)
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(measure(line) <= 12 for line in lines))
        self.assertEqual(" ".join(lines), "این یک متن فارسی نسبتاً طولانی برای آزمون است")

    def test_wrap_text_keeps_unbroken_long_word_visible(self):
        lines = wrap_text("abcdefghijk short", 6, len)
        self.assertEqual(lines, ["abcdef", "ghijk", "short"])

    def test_audio_is_padded_to_video_duration(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "voice.wav"
            source.write_bytes(b"source-audio" * 20)
            def fake_run(command, **kwargs):
                Path(command[-1]).write_bytes(b"padded-audio" * 20)
            with patch("lolmotion.subprocess.run", side_effect=fake_run) as run:
                padded = pad_audio_to_duration(source, 60)
            self.assertTrue(padded.exists())
            self.assertIn("apad", run.call_args.args[0])
            self.assertIn("60.000", run.call_args.args[0])

    def test_build_narration_does_not_repeat_hook_or_scene_captions(self):
        story = {
            "narration": "این متن روایت اصلی است.",
            "hook": "این هوک نباید دوباره تکرار شود.",
            "scenes": [{"fa": "این زیرنویس نباید دوباره خوانده شود."}],
        }
        narration = build_narration(story)
        self.assertIn("این متن روایت اصلی است.", narration)
        self.assertNotIn(story["hook"], narration)
        self.assertNotIn(story["scenes"][0]["fa"], narration)


    def test_voice_is_selected_from_story_character(self):
        voice,style=VoiceDirector().choose({"title":"حکایت ملانصرالدین","narration":"ملانصرالدین"})
        self.assertEqual(voice,"fa-IR-FaridNeural")
        self.assertEqual(style,"wise_playful")

    def test_qc_rejects_unlicensed_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.mp4"; p.write_bytes(b"x")
            result=QualityController().review(p,65,{"rights_confirmed":False,"scenes":[{"fa":"الف","en":"a"}]*5})
            self.assertFalse(result["passed"])
            self.assertTrue(any("حقوق" in x for x in result["issues"]))

    def test_qc_rejects_wrong_ratio_and_missing_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.mp4"; p.write_bytes(b"x")
            payload={"streams":[{"codec_type":"video","width":1280,"height":720}],"format":{"duration":"65"}}
            with patch("lolmotion.subprocess.check_output",return_value=json.dumps(payload).encode()):
                result=QualityController().review(p,65,{"rights_confirmed":True,"scenes":[{"fa":"الف","en":"a"}]*5})
            self.assertFalse(result["passed"])
            self.assertTrue(any("۹:۱۶" in x for x in result["issues"]))
            self.assertTrue(any("صدا" in x for x in result["issues"]))

    def test_qc_accepts_vertical_video_with_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.mp4"; p.write_bytes(b"x")
            payload={"streams":[{"codec_type":"video","width":720,"height":1280},{"codec_type":"audio"}],"format":{"duration":"65"}}
            animated_frames = b"".join(bytes([255 if i % 2 else 0]) * (32 * 32) for i in range(20))
            with patch("lolmotion.subprocess.check_output",side_effect=[json.dumps(payload).encode(),animated_frames]):
                result=QualityController().review(p,65,{"rights_confirmed":True,"scenes":[{"fa":"الف","en":"a"}]*5})
            self.assertTrue(result["passed"],result["issues"])

    def test_growth_analyst_reads_feedback(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"feedback.json"; p.write_text('{"category_weights":{"folklore":2}}')
            self.assertEqual(GrowthAnalyst().load(p)["category_weights"]["folklore"],2)


    def test_voiceover_prefers_piper_then_falls_back_when_unavailable(self):
        import sys
        from types import SimpleNamespace
        from unittest.mock import patch
        from lolmotion import generate_voiceover

        class BrokenEdgeCommunicate:
            def __init__(self, *args, **kwargs): pass
            async def save(self, path):
                raise RuntimeError("Edge TTS 403")

        def fake_run(command, **kwargs):
            Path(command[command.index("-w") + 1]).write_bytes(b"fallback-audio" * 20)

        edge = SimpleNamespace(Communicate=BrokenEdgeCommunicate)
        model = Path(os.getenv("PIPER_MODEL", "voices/fa_IR-gyro-medium.onnx"))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "voice.wav"
            with patch.dict(sys.modules, {"edge_tts": edge}), patch("lolmotion.subprocess.run", side_effect=fake_run) as run:
                provider = generate_voiceover("سلام دنیا", "fa-IR-DilaraNeural", target)
            self.assertIn(provider, {"piper-fa-IR-gyro", "espeak-ng"})
            self.assertGreater(target.stat().st_size, 100)
            if provider == "piper-fa-IR-gyro":
                self.assertTrue(model.exists())
                run.assert_not_called()
            else:
                run.assert_called_once()

from scripts.update_feedback import update

class FeedbackTests(unittest.TestCase):
 def test_approval_increases_weight(self):
  with tempfile.TemporaryDirectory() as d:
   r=update(Path(d)/"feedback.json","folklore","approve")
   self.assertEqual(r["category_weights"]["folklore"],1.15)
   self.assertEqual(r["approved"],1)
 def test_rejection_has_floor(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"feedback.json"; p.write_text(json.dumps({"category_weights":{"folklore":0.3}}))
   r=update(p,"folklore","reject")
   self.assertEqual(r["category_weights"]["folklore"],0.25)
 def test_invalid_decision_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError): update(Path(d)/"feedback.json","folklore","maybe")



class GeminiResilienceTests(unittest.TestCase):
    def test_gemini_retries_transient_503_then_uses_fallback_model(self):
        from types import SimpleNamespace
        from requests.exceptions import HTTPError
        from lolmotion import gemini

        def failed_response():
            response = SimpleNamespace()
            response.raise_for_status = lambda: (_ for _ in ()).throw(HTTPError("503 Service Unavailable"))
            return response

        payload = {"candidates": [{"content": {"parts": [{"text": '{"title":"test"}'}]}}]}
        success = SimpleNamespace(raise_for_status=lambda: None, json=lambda: payload)
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.8-flash"}):
            with patch("lolmotion.requests.post", side_effect=[failed_response(), failed_response(), success]) as post:
                with patch("lolmotion.time.sleep"):
                    result = gemini("make a story")
        self.assertEqual(result, {"title": "test"})
        self.assertEqual(post.call_count, 3)
        self.assertIn("models/gemini-3.8-flash:generateContent", post.call_args_list[0].args[0])
        self.assertIn("models/gemini-3.5-flash-lite:generateContent", post.call_args_list[2].args[0])



class AnimatedSceneTests(unittest.TestCase):
    def test_scene_animation_changes_character_pose_and_moving_prop(self):
        import numpy as np
        from PIL import Image
        base = np.zeros((1280, 720, 3), dtype=np.uint8)
        first = draw_animated_scene(base, 0.0, 0, 8.0)
        later = draw_animated_scene(base, 1.7, 0, 8.0)
        self.assertEqual(first.shape, (1280, 720, 3))
        self.assertGreater(float(np.mean(np.abs(first.astype(np.int16) - later.astype(np.int16)))), 1.0)

    def test_animated_scene_draws_inside_vertical_frame(self):
        import numpy as np
        base = np.zeros((1280, 720, 3), dtype=np.uint8)
        frame = draw_animated_scene(base, 2.0, 3, 9.0)
        self.assertEqual(frame.dtype, np.uint8)
        self.assertGreater(int(frame[450, 360].sum()), 0)

if __name__=="__main__": unittest.main()


class MotionQualityTests(unittest.TestCase):
    def test_qc_rejects_static_slideshow_even_when_technical_specs_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "static.mp4"
            p.write_bytes(b"x")
            probe = {
                "streams": [
                    {"codec_type": "video", "width": 720, "height": 1280},
                    {"codec_type": "audio"},
                ],
                "format": {"duration": "65"},
            }
            # 20 identical 32x32 grayscale frames sampled at 2 fps.
            static_frames = bytes(20 * 32 * 32)
            with patch(
                "lolmotion.subprocess.check_output",
                side_effect=[json.dumps(probe).encode(), static_frames],
            ) as check:
                result = QualityController().review(
                    p, 65,
                    {"rights_confirmed": True,
                     "scenes": [{"fa": "الف", "en": "a"}] * 6},
                )
            self.assertFalse(result["passed"])
            self.assertTrue(any("حرکت" in issue for issue in result["issues"]))
            self.assertEqual(check.call_count, 2)


class CinematicIllustrationTests(unittest.TestCase):
    def test_image_generator_fails_closed_without_api_key(self):
        from lolmotion import IllustrationGenerator
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "CLOUDFLARE_AI_WORKER_URL is missing"):
                IllustrationGenerator().generate({}, {}, 0, Path("."))

    def test_cinematic_motion_preserves_vertical_frame_dimensions(self):
        import numpy as np
        from lolmotion import cinematic_motion_frame
        frame = np.zeros((1280, 720, 3), dtype=np.uint8)
        moved = cinematic_motion_frame(frame, 2.0, 8.0)
        self.assertEqual(moved.shape, frame.shape)

    def test_storybook_style_requires_character_continuity(self):
        from lolmotion import ANIMATION_STYLE
        self.assertIn("identical", ANIMATION_STYLE)
        self.assertIn("9:16", ANIMATION_STYLE)
        self.assertIn("storybook", ANIMATION_STYLE)


class LockedPilotStoryTests(unittest.TestCase):
    def test_nasreddin_experiment_is_deterministic_and_has_seven_scenes(self):
        from lolmotion import experimental_nasreddin_story
        story = experimental_nasreddin_story()
        self.assertEqual(story["title"], "ملانصرالدین و الاغ هوشمند")
        self.assertEqual(story["category"], "folklore")
        self.assertEqual(len(story["scenes"]), 7)
        self.assertIn("ملانصرالدین", story["narration"])
        self.assertIn("طلبکار", story["narration"])
        self.assertTrue(all(scene.get("image_prompt") for scene in story["scenes"]))
        self.assertIn("AI donkey", story["character_bible"])

    def test_image_generator_uses_current_supported_model_default(self):
        from lolmotion import IllustrationGenerator
        with patch.dict(os.environ, {"GEMINI_IMAGE_MODEL":""}, clear=True):
            generator = IllustrationGenerator()
        self.assertEqual(generator.model, "@cf/black-forest-labs/flux-1-schnell")


class CloudflareIllustrationTests(unittest.TestCase):
    def test_missing_worker_url_fails_closed_without_fallback(self):
        from lolmotion import IllustrationGenerator
        with patch.dict(os.environ, {"BOT_TOKEN":"test-token"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "CLOUDFLARE_AI_WORKER_URL is missing"):
                IllustrationGenerator().generate({}, {"image_prompt":"test"}, 0, Path("."))

    def test_cloudflare_image_response_is_saved_and_verified(self):
        import base64, io
        from PIL import Image
        from lolmotion import IllustrationGenerator
        buffer = io.BytesIO()
        Image.new("RGB", (256, 256), (120, 80, 40)).save(buffer, format="JPEG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        response = unittest.mock.Mock()
        response.status_code = 200
        response.json.return_value = {"image": encoded, "model":"@cf/black-forest-labs/flux-1-schnell"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "CLOUDFLARE_AI_WORKER_URL":"https://worker.example", "BOT_TOKEN":"test-token"
        }):
            with patch("lolmotion.requests.post", return_value=response) as post:
                target = IllustrationGenerator().generate(
                    {"title":"ملانصرالدین و الاغ هوشمند","character_bible":"Nasreddin and donkey"},
                    {"image_prompt":"Persian bazaar scene"}, 0, Path(tmp)
                )
                self.assertTrue(target.exists())
                self.assertEqual(target.suffix, ".jpg")
                with Image.open(target) as image:
                    self.assertEqual(image.size, (256, 256))
        self.assertEqual(post.call_args.args[0], "https://worker.example/generate-image")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")
        self.assertEqual(post.call_args.kwargs["json"]["steps"], 4)

    def test_cloudflare_auth_failure_is_reported_without_fallback(self):
        from lolmotion import IllustrationGenerator
        response = unittest.mock.Mock()
        response.status_code = 401
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "CLOUDFLARE_AI_WORKER_URL":"https://worker.example", "BOT_TOKEN":"wrong"
        }):
            with patch("lolmotion.requests.post", return_value=response):
                with self.assertRaisesRegex(RuntimeError, "rejected authentication"):
                    IllustrationGenerator().generate({}, {"image_prompt":"test"}, 0, Path(tmp))
