import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from lolmotion import ComedyWriter, QualityController, VoiceDirector, GrowthAnalyst

class AgentTests(unittest.TestCase):
    def test_writer_fallback_is_bilingual_original_story(self):
        story=ComedyWriter().write({"topic":"کار و پول","category":"work_money"})
        self.assertTrue(story["narration"])
        self.assertGreaterEqual(len(story["scenes"]),5)
        self.assertTrue(all(x["fa"] and x["en"] for x in story["scenes"]))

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
            with patch("lolmotion.subprocess.check_output",return_value=json.dumps(payload).encode()):
                result=QualityController().review(p,65,{"rights_confirmed":True,"scenes":[{"fa":"الف","en":"a"}]*5})
            self.assertTrue(result["passed"],result["issues"])

    def test_growth_analyst_reads_feedback(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"feedback.json"; p.write_text('{"category_weights":{"folklore":2}}')
            self.assertEqual(GrowthAnalyst().load(p)["category_weights"]["folklore"],2)

if __name__=="__main__": unittest.main()
