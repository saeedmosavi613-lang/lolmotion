"""LOLMOTION: six-role autonomous comedy video pipeline."""
import asyncio, json, logging, os, re, subprocess, time, xml.etree.ElementTree as ET
from pathlib import Path
import requests

LOG = logging.getLogger("lolmotion")

ANIMATION_STYLE = """Cinematic 2D illustrated storybook/comic animation; expressive consistent characters with stable face, hairstyle and clothing across every scene; hand-inked dark clean outlines; richly detailed historical streets, shops, interiors and atmospheric environments; painterly cel shading; cinematic teal/amber or story-matched color grading; layered foreground, midground and background; dramatic readable lighting; vertical 9:16 composition. No photorealism, no plastic 3D, no childish flat vector art, no text, no logos, no watermarks. Keep the lead character visually identical in every scene."""

def experimental_nasreddin_story():
    """Deterministic, locked pilot story. Trend discovery cannot replace it."""
    character = ("Mullah Nasreddin: middle-aged witty Persian village man, warm olive skin, large expressive dark eyes, "
                 "thick black moustache, cream turban, deep teal robe, brown leather belt and worn sandals. "
                 "AI donkey: small grey donkey, large kind eyes, one slightly bent ear, brass-and-copper mechanical "
                 "harness with a tiny glowing blue indicator. Keep both designs identical in every frame.")
    scenes = [
        {"fa":"ملانصرالدین بالاخره یک الاغ خرید؛ اما این یکی هوش مصنوعی داشت!","en":"Nasreddin bought a donkey. This one had AI!","image_prompt":"Establishing shot in a richly detailed 19th-century Persian bazaar. Nasreddin proudly presents his small grey AI donkey beside a spice stall, warm morning light."},
        {"fa":"فروشنده گفت: هرچی بپرسی جواب می‌ده؛ حتی آینده رو!","en":"The seller said it answers anything—even the future!","image_prompt":"Inside a crowded old Persian bazaar, a sly merchant demonstrates the donkey's tiny glowing brass-and-copper AI harness while Nasreddin listens suspiciously."},
        {"fa":"ملانصرالدین پرسید: فردا پولدار می‌شم؟ الاغ گفت: اول بدهی‌هات رو بده!","en":"Will I be rich tomorrow? Pay your debts first!","image_prompt":"Medium shot: Nasreddin asks eagerly, the donkey's blue indicator glows as it answers; Nasreddin's smile collapses in comic disbelief."},
        {"fa":"ملانصرالدین اخم کرد: من جواب مثبت می‌خواستم، نه حسابرسی!","en":"I wanted good news, not an audit!","image_prompt":"Nasreddin throws his hands up dramatically in the bazaar, donkey remains calm and clever, nearby merchants try not to laugh."},
        {"fa":"پرسید: پس لااقل بگو چطور پولدار شم؟","en":"Then at least tell me how to get rich!","image_prompt":"Nasreddin leans close to the donkey with a conspiratorial whisper, colorful Persian rugs and lanterns behind them."},
        {"fa":"الاغ گفت: خیلی ساده؛ منو بفروش، پولش رو بده طلبکارات!","en":"Easy. Sell me and pay your creditors!","image_prompt":"The donkey calmly points its muzzle toward a nearby auction sign; Nasreddin freezes, eyes wide, while the bazaar erupts in laughter."},
        {"fa":"ملانصرالدین گفت: این دیگه هوش مصنوعی نیست؛ هوشِ طلبکاراست!","en":"That's not artificial intelligence. That's creditor intelligence!","image_prompt":"Final punchline wide shot: Nasreddin drags the stubbornly wise donkey away through the bazaar, both fully visible, expressive comic reactions at sunset."}
    ]
    narration = ("ملانصرالدین بالاخره تصمیم گرفت یک الاغ بخرد، اما این بار سراغ الاغ معمولی نرفت. "
                 "فروشنده با افتخار گفت این یکی هوش مصنوعی دارد و هر سؤالی بپرسی جواب می‌دهد، حتی آینده را. "
                 "ملانصرالدین ذوق کرد و پرسید: فردا پولدار می‌شوم؟ الاغ چراغ آبی روی گردنش را روشن کرد و گفت: "
                 "اول بدهی‌هایت را بده! ملانصرالدین اخم کرد و گفت من جواب مثبت می‌خواستم، نه حسابرسی! "
                 "بعد کمی فکر کرد و پرسید: پس لااقل بگو چطور پولدار شوم؟ الاغ خیلی خونسرد جواب داد: "
                 "خیلی ساده؛ من را بفروش و پولش را بده طلبکارهایت! ملانصرالدین چند لحظه به الاغ خیره ماند، "
                 "بعد رو به فروشنده کرد و گفت: این دیگر هوش مصنوعی نیست؛ هوشِ طلبکارهاست! "
                 "از آن روز به بعد، ملانصرالدین فقط با الاغی مشورت می‌کرد که قبض و قسط‌هایش را نمی‌شناخت.")
    return {"title":"ملانصرالدین و الاغ هوشمند","hook":"ملانصرالدین یک الاغ هوش مصنوعی خرید؛ اولین جوابش نابودش کرد!",
            "category":"folklore","narration":narration,"character_bible":character,
            "rights_confirmed":True,"scenes":scenes}
TOPICS = [("زندگی روزمره","everyday_life"),("روابط و خانواده","relationships"),("کار و پول","work_money"),("ملانصرالدین و حکایت","folklore"),("ضرب‌المثل‌ها","proverbs"),("طنز اجتماعی","social_satire"),("طنز موقعیت جهانی","global_situations")]
FALLBACKS = [
 {"category":"work_money","title":"تخفیف نجات‌بخش","hook":"رفتم خرید که پول پس‌انداز کنم؛ فروشنده گفت تخفیف ویژه داریم!","scenes":[("گفتم عالیه! چقدر تخفیف؟","I asked, how much is the discount?"),("گفت هفتاد درصد؛ فقط باید سه تا بخری!","Seventy percent, if you buy three!"),("منم سه تا خریدم که صرفه‌جویی کنم.","So I bought three to save money."),("خانه فهمیدم فقط یکی لازم داشتم.","At home, I remembered I only needed one."),("ولی از نظر حسابداری، خرید اضافه هم خودش نوعی سرمایه‌گذاریه!","In my accounting, extra shopping is an investment!")],"narration":"رفتم خرید که پول پس‌انداز کنم، چون آخر ماه بود و تصمیم گرفته بودم از این به بعد آدم حسابگری باشم. قبل از ورود به فروشگاه حتی فهرست نوشته بودم و به خودم قول داده بودم فقط چیزهای ضروری را بخرم. فروشنده با لبخند گفت تخفیف ویژه داریم. گفتم چقدر؟ گفت هفتاد درصد، فقط باید سه تا بخری. اول خواستم منطقی فکر کنم، اما کلمه تخفیف تمام منطق را خاموش کرد. سه تا خریدم و با افتخار از فروشگاه بیرون آمدم. در راه خانه هم به خودم تبریک می‌گفتم که چه معامله هوشمندانه‌ای کردم. وقتی رسیدم فهمیدم فقط یکی لازم داشتم و دو تای دیگر احتمالاً تا سال بعد در کابینت می‌مانند. همسرم پرسید پس‌اندازت کجاست؟ گفتم پولم کم نشده، فقط به شکل کالا درآمده! تازه اگر روزی به سه تا نیاز پیدا کنم، دیگر مجبور نیستم خرید کنم. از نظر حسابداری من، خرید اضافه هم نوعی سرمایه‌گذاری بلندمدت است؛ فقط هنوز بازارش را پیدا نکرده‌ام!"},
 {"category":"everyday_life","title":"جلسه اضطراری با مغز","hook":"امشب تصمیم گرفتم زود بخوابم؛ مغزم جلسه فوق‌العاده تشکیل داد.","scenes":[("ساعت یازده: بخوابیم که فردا سرحال باشیم.","11 PM: Let's sleep early."),("مغزم: یادت هست سال‌ها پیش چی گفتی؟","My brain: Remember what you said years ago?"),("من: الان وقت این خاطره نیست!","Me: This is not the time!"),("مغزم: پس سؤال مهم؛ پنگوئن‌ها زانو دارند؟","My brain: Do penguins have knees?"),("ساعت سه صبح شد و جلسه هنوز ادامه داشت.","It's 3 AM. The meeting is still going.")],"narration":"امشب تصمیم گرفتم زود بخوابم تا فردا بالاخره آدم موفقی باشم. ساعت یازده گوشی را کنار گذاشتم، چراغ را خاموش کردم و پتو را تا زیر چانه کشیدم. هنوز چشم‌هایم گرم نشده بود که مغزم گفت یادت هست چند سال پیش جلوی همه چه حرف خجالت‌آوری زدی؟ گفتم لطفاً الان نه، فردا باید زود بیدار شوم. مغزم گفت قبول، پس یک سؤال کوتاه: پنگوئن‌ها زانو دارند؟ گفتم نمی‌دانم و خوابم برد؟ نه! حالا باید جواب را پیدا می‌کردم. بعد یاد یک قبض پرداخت‌نشده افتادم، بعد قرار فردا، بعد اینکه چرا آدم‌ها در عکس‌های قدیمی این‌قدر عجیب لباس می‌پوشیدند. هر بار که می‌خواستم بخوابم، مغزم موضوع تازه‌ای رو می‌کرد؛ انگار جلسه هیئت‌مدیره بود و من تنها کارمند شیفت شب. ساعت یک شد، دو شد و بالاخره سه صبح رسید. به مغزم گفتم جلسه تمام است. گفت فقط یک مورد دیگر مانده: فردا چرا باید زود بیدار شویم؟"},
 {"category":"relationships","title":"فقط پنج دقیقه","hook":"وقتی می‌گویی پنج دقیقه دیگر آماده‌ام و همه می‌دانند یعنی چه.","scenes":[("گفتم پنج دقیقه دیگه آماده‌ام.","I said, five more minutes."),("اول فقط یک پیام جواب می‌دادم.","I only had one message to answer."),("بعد یک ویدئوی سی ثانیه‌ای دیدم.","Then I watched a 30-second video."),("بعد دنبال شارژر گشتم.","Then I looked for my charger."),("پنج دقیقه برای من یک مفهوم فلسفیه!","Five minutes is a philosophical concept!")],"narration":"به خانواده گفتم فقط پنج دقیقه دیگر آماده‌ام و با اطمینان کامل این جمله را تکرار کردم. همه هم سر تکان دادند، چون این جمله را بارها شنیده بودند. اول تصمیم گرفتم فقط یک پیام را جواب بدهم؛ پیام تبدیل شد به سه پیام و بعد یک گروه خانوادگی که همه در آن هم‌زمان سؤال می‌پرسیدند. گوشی را کنار گذاشتم و خواستم کفش‌هایم را پیدا کنم، اما شارژر را دیدم و گفتم همین حالا آن را هم مرتب کنم. بعد یک ویدئوی سی ثانیه‌ای باز شد که ظاهراً نکته مهمی درباره زندگی داشت. وقتی تمام شد، ویدئوی بعدی خودش پخش شد و من هم برای احترام به الگوریتم تماشا کردم. ناگهان یادم افتاد اصلاً دنبال چه چیزی می‌گشتم. از اتاق بیرون آمدم و پرسیدم کسی کفش من را دیده؟ جواب دادند کفش‌ها از صبح جلوی در منتظرند، فقط صاحبشان هنوز در قرن دیگری زندگی می‌کند. بالاخره آماده شدم و دیدم همه رفته‌اند. از آن روز فهمیدم پنج دقیقه برای من واحد زمان نیست؛ یک مفهوم فلسفی است که هرگز اندازه‌گیری نشده!"}
]

def gemini(prompt):
    """Generate JSON with bounded retries and a secondary model for transient outages."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None

    primary = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    fallback_models = [
        model.strip()
        for model in os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite").split(",")
        if model.strip()
    ]
    models = list(dict.fromkeys([primary, *fallback_models]))
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9},
    }
    errors = []

    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        for attempt in range(2):
            try:
                response = requests.post(url, json=payload, timeout=(10, 40))
                response.raise_for_status()
                result = response.json()
                text = result["candidates"][0]["content"]["parts"][0]["text"]
                data = json.loads(text)
                LOG.info("Gemini story content generated successfully with model %s", model)
                return data
            except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as error:
                errors.append(f"{model} attempt {attempt + 1}: {error}")
                LOG.warning("Gemini model %s failed (attempt %s/2): %s", model, attempt + 1, error)
                if attempt == 0:
                    time.sleep(2)
        LOG.warning("Gemini primary/fallback model exhausted: %s", model)

    raise RuntimeError("All Gemini models failed: " + " | ".join(errors[-4:]))

class TrendHunter:
    """Trend discovery is inspiration only; it never grants clip reuse rights."""
    def run(self, feedback, count=8):
        found=[]
        for geo in ("US","IR"):
            try:
                r=requests.get(f"https://trends.google.com/trending/rss?geo={geo}",timeout=10,headers={"User-Agent":"LOLMOTION/1.0"})
                r.raise_for_status()
                root=ET.fromstring(r.content)
                for item in root.findall(".//item")[:6]:
                    title=(item.findtext("title") or "").strip()
                    if title: found.append({"topic":f"ایده طنز از ترند روز: {title}","category":"global_situations"})
            except Exception as e: LOG.info("Trend feed unavailable: %s",e)
        weights=feedback.get("category_weights",{})
        ranked=sorted(TOPICS,key=lambda x:float(weights.get(x[1],1)),reverse=True)
        offset=int(time.strftime("%j"))%len(ranked)
        found += [{"topic":name,"category":cat} for name,cat in ranked[offset:]+ranked[:offset]]
        unique=[]; seen=set()
        for x in found:
            k=(x["topic"],x["category"])
            if k not in seen: unique.append(x); seen.add(k)
            if len(unique)>=count: break
        return unique

class ComedyWriter:
    def write(self, topic, seed=0, previous=None, issues=None):
        if previous:
            prompt=("سناریوی طنز فارسی زیر را با حفظ ایده اصلی اصلاح کن. ایرادها: "+json.dumps(issues,ensure_ascii=False)+
                   " خروجی فقط JSON شامل title,hook,category,narration,scenes باشد. scenes آرایه ۶ تا ۹ شیء با fa و en. سناریو جسورانه اما غیرتوهین‌آمیز و دارای پایان غافلگیرکننده باشد: "+
                   json.dumps(previous,ensure_ascii=False))
        else:
            prompt=("یک داستان طنز فارسی کاملاً تازه و جسورانه اما غیرتوهین‌آمیز برای ویدئوی ۶۰ تا ۷۵ ثانیه‌ای بساز. "+
                    "فقط JSON شامل title,hook,category,narration,scenes باشد. scenes آرایه ۶ تا ۹ شیء با fa و en، زیرنویس انگلیسی طبیعی و کوتاه، روایت فارسی ۱۱۰ تا ۱۳۰ کلمه برای صدای حداقل ۶۰ ثانیه‌ای، پایان غافلگیرکننده. "+
                    "یک کلید character_bible برای توصیف ثابت شخصیت اصلی و برای هر صحنه یک کلید image_prompt با توضیح تصویری دقیق انگلیسی اضافه کن. ویژگی‌های شخصیت در تمام صحنه‌ها ثابت بماند. "+
                    "سبک بصری اجباری: "+ANIMATION_STYLE+" موضوع: "+topic["topic"])
        try:
            data=gemini(prompt)
            if data and len(data.get("scenes",[]))>=5 and data.get("narration"): return data
        except Exception as e: LOG.warning("Gemini fallback: %s",e)
        matches=[x for x in FALLBACKS if x["category"]==topic["category"]]
        item=(matches or FALLBACKS)[seed%len(matches or FALLBACKS)]
        return {"title":item["title"],"hook":item["hook"],"category":item["category"],"narration":item["narration"],
                "scenes":[{"fa":a,"en":b} for a,b in item["scenes"]]}

class VoiceDirector:
    def choose(self, story):
        text=story["title"]+story["narration"]
        if any(w in text for w in ("ملانصرالدین","حکایت","کدخدا")): return "fa-IR-FaridNeural","wise_playful"
        if any(w in text for w in ("مغز","جلسه","خانواده","دوست")): return "fa-IR-DilaraNeural","expressive_comedic"
        return "fa-IR-FaridNeural","energetic_comedic"


def generate_voiceover(text, voice, audiofile):
    """Use Microsoft's neural Persian voice first; keep Piper and eSpeak as fallbacks."""
    edge_error_message = "Edge TTS was not attempted"
    try:
        import edge_tts
        mp3file = Path(audiofile).with_suffix(".edge.mp3")

        async def synthesize():
            await edge_tts.Communicate(text, voice, rate="-5%", volume="+0%", pitch="+0Hz").save(str(mp3file))

        asyncio.run(synthesize())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3file), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(audiofile)],
            check=True, capture_output=True, text=True, timeout=180,
        )
        mp3file.unlink(missing_ok=True)
        if Path(audiofile).exists() and Path(audiofile).stat().st_size > 100:
            return "edge-tts-neural"
        raise RuntimeError("Edge TTS did not create a valid WAV file")
    except Exception as edge_error:
        edge_error_message = str(edge_error)
        LOG.warning("Edge neural TTS unavailable; trying Piper: %s", edge_error_message)

    model = Path(os.getenv("PIPER_MODEL", "voices/fa_IR-gyro-medium.onnx"))
    try:
        from piper import PiperVoice
        if model.exists():
            piper_voice = PiperVoice.load(str(model))
            import wave
            with wave.open(str(audiofile), "wb") as wav_file:
                piper_voice.synthesize_wav(text, wav_file)
            if Path(audiofile).exists() and Path(audiofile).stat().st_size > 100:
                return "piper-fa-IR-gyro"
        else:
            LOG.warning("Piper Persian voice model not found at %s", model)
    except Exception as piper_error:
        LOG.warning("Piper TTS unavailable; trying eSpeak-NG: %s", piper_error)

    try:
        subprocess.run(
            ["espeak-ng", "-v", "fa", "-s", "130", "-w", str(audiofile), text],
            check=True, capture_output=True, text=True, timeout=180,
        )
        if not Path(audiofile).exists() or Path(audiofile).stat().st_size < 100:
            raise RuntimeError("eSpeak-NG did not create a valid audio file")
        return "espeak-ng"
    except Exception as fallback_error:
        raise RuntimeError(
            "All Persian TTS providers failed. "
            f"Edge TTS: {edge_error_message}; final fallback: {fallback_error}"
        ) from fallback_error

def build_narration(story):
    """Use the authored narration once; scene captions are not a second script."""
    narration = str(story.get("narration") or "").strip()
    if not narration:
        narration = str(story.get("hook") or "").strip()
    return (narration + " اگر از این داستان خوشت آمد، صفحه را دنبال کن تا قسمت بعدی را از دست ندهی.").strip()


def wrap_text(text, max_width, measure):
    """Wrap text at word boundaries without losing any characters."""
    words = str(text).split()
    if not words:
        return []
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and measure(candidate) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
        while measure(current) > max_width and len(current) > 1:
            cut = len(current)
            while cut > 1 and measure(current[:cut]) > max_width:
                cut -= 1
            lines.append(current[:cut])
            current = current[cut:]
    if current:
        lines.append(current)
    return lines


def draw_wrapped_text(draw, text, center, top, font, fill, max_width, shape=lambda value: value, line_gap=12, max_lines=None):
    """Draw centered, measured lines; return the next free y-coordinate."""
    measure = lambda value: draw.textbbox((0, 0), shape(value), font=font)[2]
    lines = wrap_text(text, max_width, measure)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
    y = top
    for line in lines:
        rendered = shape(line)
        box = draw.textbbox((0, 0), rendered, font=font)
        height = box[3] - box[1]
        draw.text((center, y), rendered, font=font, fill=fill, anchor="mt")
        y += height + line_gap
    return y


def pad_audio_to_duration(audiofile, duration):
    """Create a WAV track padded with silence so MoviePy never reads past EOF."""
    source = Path(audiofile)
    padded = source.with_name(source.stem + "-padded.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(source), "-af", "apad", "-t", f"{float(duration):.3f}", "-c:a", "pcm_s16le", str(padded)],
        check=True, capture_output=True, text=True, timeout=180,
    )
    if not padded.exists() or padded.stat().st_size < 100:
        raise RuntimeError("FFmpeg did not create a valid padded narration track")
    return padded


class RealFootageProvider:
    """Fetch short public-domain/Creative-Commons video b-roll from Wikimedia Commons."""
    API = "https://commons.wikimedia.org/w/api.php"
    TERMS = {
        "everyday_life": "city street people",
        "relationships": "people conversation",
        "work_money": "market shopping",
        "folklore": "traditional market people",
        "proverbs": "people street",
        "global_situations": "public square people",
        "social_satire": "city crowd",
    }
    ALLOWED_LICENSES = ("cc0", "cc by", "cc-by", "public domain")

    def acquire(self, story, outdir):
        category = str(story.get("category", "everyday_life"))
        query = self.TERMS.get(category, "city street people")
        try:
            response = requests.get(
                self.API,
                params={
                    "action": "query", "format": "json", "generator": "search",
                    "gsrsearch": f"filetype:video {query}", "gsrnamespace": 6,
                    "gsrlimit": 8, "prop": "imageinfo",
                    "iiprop": "url|extmetadata",
                },
                headers={"User-Agent": "LOLMOTION/1.0 (video creator)"},
                timeout=20,
            )
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {})
            for page in pages.values():
                info = (page.get("imageinfo") or [{}])[0]
                url = info.get("url", "")
                meta = info.get("extmetadata", {})
                license_name = str(meta.get("LicenseShortName", {}).get("value", "")).lower()
                if not url.lower().endswith((".mp4", ".webm", ".ogv", ".ogg")):
                    continue
                if not any(term in license_name for term in self.ALLOWED_LICENSES):
                    continue
                target = outdir / ("commons-" + re.sub(r"[^a-zA-Z0-9]+", "-", str(page.get("title", "clip")))[:48] + Path(url).suffix)
                download = requests.get(url, stream=True, timeout=(15, 45), headers={"User-Agent": "LOLMOTION/1.0"})
                download.raise_for_status()
                total = 0
                with target.open("wb") as handle:
                    for chunk in download.iter_content(1024 * 256):
                        if not chunk:
                            continue
                        total += len(chunk)
                        if total > 24 * 1024 * 1024:
                            raise ValueError("Commons video exceeds 24 MB safety limit")
                        handle.write(chunk)
                if total < 4096:
                    target.unlink(missing_ok=True)
                    continue
                credit = {
                    "provider": "Wikimedia Commons",
                    "title": page.get("title", ""),
                    "source_url": url,
                    "license": meta.get("LicenseShortName", {}).get("value", ""),
                    "artist": meta.get("Artist", {}).get("value", ""),
                    "credit_required": "cc by" in license_name or "cc-by" in license_name,
                }
                (outdir / "asset_credits.json").write_text(
                    json.dumps([credit], ensure_ascii=False, indent=2), encoding="utf-8"
                )
                return target, credit
        except Exception as error:
            LOG.info("No licensed Commons footage available for this story: %s", error)
        return None, None


def draw_animated_scene(base_frame, t, scene_index, duration):
    """Render a lively, layered 2.5D cartoon scene with expressive acting and comic timing."""
    import math
    import numpy as np
    from PIL import Image, ImageDraw

    frame = Image.fromarray(np.asarray(base_frame).astype("uint8")).convert("RGB")
    # Supersampled illustration panel: clean curves and crisp silhouettes on mobile.
    scale = 2
    panel = Image.new("RGB", (652 * scale, 330 * scale), (20, 25, 50))
    d = ImageDraw.Draw(panel)
    def xy(box):
        return tuple(int(v * scale) for v in box)
    def ellipse(box, fill, outline=None, width=1):
        d.ellipse(xy(box), fill=fill, outline=outline, width=max(1, int(width * scale)))
    def rounded(box, radius, fill, outline=None, width=1):
        d.rounded_rectangle(xy(box), radius=int(radius * scale), fill=fill, outline=outline, width=max(1, int(width * scale)))
    def line(points, fill, width=2):
        d.line([(int(x*scale), int(y*scale)) for x,y in points], fill=fill, width=max(1,int(width*scale)), joint="curve")
    def polygon(points, fill, outline=None):
        pts=[(int(x*scale),int(y*scale)) for x,y in points]
        d.polygon(pts,fill=fill)
        if outline: d.line(pts+[pts[0]],fill=outline,width=2*scale,joint="curve")

    phase = float(t) * math.tau / max(float(duration), 0.5)
    beat = math.sin(float(t) * 7.5)
    bounce = abs(math.sin(float(t) * 5.2))
    drift = math.sin(float(t) * 0.75) * 5
    palettes = [
        ((28,39,76),(87,115,163),(255,190,92)),
        ((48,35,69),(139,82,120),(255,170,104)),
        ((18,62,72),(48,132,132),(255,215,105)),
        ((65,38,43),(157,91,72),(255,195,135)),
        ((30,45,65),(75,108,125),(255,207,86)),
        ((48,43,82),(105,91,159),(255,177,105)),
    ]
    sky, mid, accent = palettes[scene_index % len(palettes)]
    # Rich twilight gradient and distant parallax scenery.
    for y in range(330):
        p=y/329
        col=tuple(int(sky[k]*(1-p)+mid[k]*p) for k in range(3))
        d.line((0,y*scale,652*scale,y*scale),fill=col,width=scale)
    # Soft spotlight and floating atmosphere.
    ellipse((105+drift, -105, 555+drift, 345), (min(255,sky[0]+17),min(255,sky[1]+18),min(255,sky[2]+27)))
    for i in range(24):
        sx=(i*83+int(t*13))%652
        sy=18+(i*47)%190
        r=1.2+(i%3)*0.6
        ellipse((sx-r,sy-r,sx+r,sy+r), (230,225,196))
    # Scene-specific sets, with depth and foreground silhouettes.
    setting=scene_index%6
    if setting in (0,4):
        for i in range(6):
            bx=i*120-25
            h=90+(i*37)%90
            rounded((bx,205-h,bx+82,250),5,(27,37,62))
            for wx in range(3):
                for wy in range(2):
                    rounded((bx+12+wx*21,220-h+wy*28,bx+23+wx*21,232-h+wy*28),2,accent)
    elif setting==1:
        # Interior: framed picture, sofa and floor lamp.
        rounded((55,52,180,151),10,(226,179,111))
        rounded((65,62,170,141),5,(70,95,126))
        line([(540,70),(540,230)],(240,213,160),5)
        ellipse((510,45,570,105),accent)
        rounded((390,190,625,265),22,(113,69,90))
        rounded((410,175,600,230),18,(148,92,112))
    elif setting==2:
        # Market awning and colorful stalls.
        rounded((25,115,627,260),12,(48,67,75))
        for i in range(7):
            polygon([(30+i*86,115),(73+i*86,65),(116+i*86,115)], [accent,(220,105,100),(95,190,174)][i%3])
        for i in range(5):
            ellipse((60+i*118,205,105+i*118,250),[(235,100,85),(245,185,75),(100,190,150)][i%3])
    else:
        # Storybook courtyard / village.
        for i in range(5):
            bx=20+i*135
            rounded((bx,105+(i%2)*20,bx+110,260),8,(54,57,91))
            polygon([(bx-10,110+(i%2)*20),(bx+55,55+(i%2)*20),(bx+120,110+(i%2)*20)],(171,91,84))
            rounded((bx+38,170,bx+72,260),12,(31,36,57))
    # Ground plane, cast shadows and perspective lines.
    polygon([(0,250),(652,250),(652,330),(0,330)],(24,31,48))
    for i in range(8):
        line([(326,250),(i*105-50,330)],(45,55,75),1)
    ellipse((105,265,305,303),(17,23,38))
    ellipse((345,265,570,303),(17,23,38))
    # Comic burst behind the action.
    burst_x=326+int(18*math.sin(t*2.1)); burst_y=165+int(8*math.cos(t*2.8))
    for i in range(12):
        a=i*math.tau/12
        x1=burst_x+math.cos(a)*63; y1=burst_y+math.sin(a)*63
        x2=burst_x+math.cos(a)*83; y2=burst_y+math.sin(a)*83
        line([(x1,y1),(x2,y2)],(accent[0],accent[1],accent[2]),2)

    skin=(242,190,151); ink=(35,31,43)
    shirt_colors=[(246,143,91),(75,192,177),(157,137,229),(236,190,76)]
    # Two distinct characters, with walk cycles, squash/stretch and readable expressions.
    for person,cx0 in enumerate((224,444)):
        direction=1 if person==0 else -1
        walk=math.sin(t*8.5+person*math.pi)
        squash=1.0+0.055*math.sin(t*10+person)
        cx=cx0+int(10*math.sin(t*1.2+person*1.7))+int(drift)
        cy=203-int(12*bounce)+int(5*math.sin(t*5+person))
        # Legs and shoes.
        hip=cy+65
        leg_a=walk*17; leg_b=-walk*17
        line([(cx-13,hip),(cx-24+leg_a,cy+112)],ink,13)
        line([(cx+13,hip),(cx+24+leg_b,cy+112)],ink,13)
        ellipse((cx-43+leg_a,cy+103,cx-12+leg_a,cy+120),(247,194,112))
        ellipse((cx+12+leg_b,cy+103,cx+43+leg_b,cy+120),(247,194,112))
        # Body, collar and animated arms.
        shirt=shirt_colors[(scene_index+person)%len(shirt_colors)]
        rounded((cx-38,cy+7,cx+38,cy+83),22,shirt,(255,235,210),2)
        polygon([(cx-15,cy+8),(cx,cy+25),(cx+15,cy+8)],(245,225,202))
        arm_angle=math.sin(t*5+person*2.2)
        left_hand=(cx-62,cy+45+arm_angle*27)
        right_hand=(cx+62,cy+45-arm_angle*27)
        line([(cx-32,cy+25),left_hand],skin,12)
        line([(cx+32,cy+25),right_hand],skin,12)
        ellipse((left_hand[0]-8,left_hand[1]-8,left_hand[0]+8,left_hand[1]+8),skin)
        ellipse((right_hand[0]-8,right_hand[1]-8,right_hand[0]+8,right_hand[1]+8),skin)
        # Large expressive head with hair, ears, nose and brows.
        head_w=43*squash
        ellipse((cx-head_w-5,cy-91,cx-head_w+10,cy-61),skin)
        ellipse((cx+head_w-10,cy-91,cx+head_w+5,cy-61),skin)
        ellipse((cx-head_w,cy-112,cx+head_w,cy-28),skin,(255,229,204),2)
        hair=(45,35,43) if person==0 else (73,48,39)
        if person==0:
            ellipse((cx-43,cy-118,cx+44,cy-72),hair)
            for j in range(5):
                ellipse((cx-39+j*17,cy-116-(j%2)*7,cx-20+j*17,cy-94),hair)
        else:
            rounded((cx-43,cy-113,cx+43,cy-91),12,hair)
            ellipse((cx-42,cy-105,cx-18,cy-69),hair)
        eye_y=cy-77
        pupil_shift=math.sin(t*2.8+person)*3
        # Eyebrows lift in surprise; one character occasionally squints.
        brow_lift=8*max(0,math.sin(t*3.3+person*2))
        line([(cx-28,eye_y-10-brow_lift),(cx-10,eye_y-13+brow_lift*.2)],ink,4)
        line([(cx+10,eye_y-13+brow_lift*.2),(cx+28,eye_y-10-brow_lift)],ink,4)
        ellipse((cx-25,eye_y-3,cx-8,eye_y+17),(255,255,246))
        ellipse((cx+8,eye_y-3,cx+25,eye_y+17),(255,255,246))
        ellipse((cx-19+pupil_shift,eye_y+2,cx-10+pupil_shift,eye_y+13),ink)
        ellipse((cx+14+pupil_shift,eye_y+2,cx+23+pupil_shift,eye_y+13),ink)
        ellipse((cx-2,cy-67,cx+5,cy-59),(218,145,119))
        mouth_open=(0.5+0.5*math.sin(t*6+person*2))>0.58
        if mouth_open:
            ellipse((cx-12,cy-56,cx+13,cy-37),(105,39,52))
            ellipse((cx-5,cy-42,cx+7,cy-37),(255,190,180))
        else:
            line([(cx-12,cy-48),(cx,cy-44),(cx+12,cy-48)],(125,53,62),3)
        # Cheek blush and a little expressive highlight.
        ellipse((cx-34,cy-55,cx-22,cy-47),(235,132,128))
        ellipse((cx+22,cy-55,cx+34,cy-47),(235,132,128))
        ellipse((cx-21,cy-100,cx-13,cy-92),(255,245,222))

    # A scene prop changes by story beat and is tossed, bounced or spun in frame.
    prop_x=326+int(95*math.sin(t*2.1+scene_index))
    prop_y=176+int(28*math.sin(t*5.5))
    if setting==2:
        rounded((prop_x-28,prop_y-25,prop_x+28,prop_y+28),7,(235,166,83),(255,240,200),2)
        line([(prop_x-15,prop_y-25),(prop_x-9,prop_y-39),(prop_x+12,prop_y-39),(prop_x+18,prop_y-25)],(255,240,200),3)
    elif setting==1:
        rounded((prop_x-24,prop_y-35,prop_x+24,prop_y+35),9,(38,43,58),(255,255,255),2)
        rounded((prop_x-18,prop_y-25,prop_x+18,prop_y+22),5,(103,191,220))
        ellipse((prop_x-4,prop_y+26,prop_x+4,prop_y+32),(255,255,255))
    else:
        ellipse((prop_x-27,prop_y-27,prop_x+27,prop_y+27),accent,(255,245,220),3)
        ellipse((prop_x-8,prop_y-8,prop_x+8,prop_y+8),(36,42,65))
        line([(prop_x-17,prop_y-17),(prop_x+17,prop_y+17)],(255,255,255),3)
    # Motion streaks, sparkles and a comic speech bubble.
    for j in range(3):
        line([(prop_x-42-j*9,prop_y-12-j*8),(prop_x-30-j*9,prop_y-12-j*8)],(255,238,190),2)
    if int(t*2.5)%3==0:
        rounded((270,25,390,66),15,(255,250,228),(35,38,55),2)
        d.text((330*scale,45*scale),"?!",fill=(45,39,58),anchor="mm",stroke_width=0)
    # Foreground stage lip and subtle vignette.
    rounded((0,311,652,340),8,(18,24,40))
    for x in range(12,652,32):
        ellipse((x,316,x+2,318),(103,116,145))
    panel=panel.resize((652,330),Image.Resampling.LANCZOS)
    frame.paste(panel,(34,300))
    return np.asarray(frame)



class IllustrationGenerator:
    """Optional Gemini image generation; gracefully falls back if image access is unavailable."""
    MODEL = "gemini-2.5-flash-image"

    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = (os.getenv("GEMINI_IMAGE_MODEL") or self.MODEL).strip()

    def generate(self, story, scene, index, outdir, reference_image=None):
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is missing: AI illustration is mandatory in strict mode")
        import base64
        prompt = (
            ANIMATION_STYLE + "\\nStory: " + str(story.get("title", "")) +
            "\\nCharacter bible (must remain identical): " + str(story.get("character_bible", "")) +
            "\\nScene direction: " + str(scene.get("image_prompt") or scene.get("fa") or story.get("hook", "")) +
            "\\nCreate a polished, richly detailed hand-illustrated 2D storybook/comic frame, not vector clipart. "
            "Vertical 9:16 full-bleed composition. Strong cinematic staging, expressive acting, detailed historical Persian bazaar. "
            "If a reference image is supplied, use it ONLY to preserve exact character identity, face, costume and proportions; change pose, camera and environment to match this new scene. "
            "No lettering, subtitles, logos, UI or watermark."
        )
        parts=[{"text":prompt}]
        if reference_image and Path(reference_image).exists():
            parts.append({"inlineData":{"mimeType":"image/png","data":base64.b64encode(Path(reference_image).read_bytes()).decode("ascii")}})
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        payload = {"contents":[{"parts":parts}],
                   "generationConfig":{"responseModalities":["TEXT","IMAGE"],"imageConfig":{"aspectRatio":"9:16"}}}
        last_error = None
        for attempt in range(4):
            response = requests.post(url, json=payload, timeout=(15, 180))
            if response.status_code == 429:
                try:
                    error_data = response.json().get("error", {})
                except Exception:
                    error_data = {"message": response.text[:1200]}
                details = error_data.get("details", [])
                violations = [
                    violation
                    for detail in details
                    if detail.get("@type", "").endswith("QuotaFailure")
                    for violation in detail.get("violations", [])
                ]
                zero_quota = any(
                    str(item.get("quotaValue", "")) == "0"
                    for item in violations
                )
                error_text = json.dumps(error_data, ensure_ascii=False)
                if zero_quota:
                    raise RuntimeError(
                        f"Gemini image quota is zero for {self.model}. This cannot be fixed by code retries: "
                        "enable pay-as-you-go billing / an eligible paid tier for the Google AI Studio project "
                        f"used by GEMINI_API_KEY. API detail: {error_text[:1200]}"
                    )
                retry_delay = 8 * (2 ** attempt)
                for detail in details:
                    if detail.get("@type", "").endswith("RetryInfo"):
                        value = str(detail.get("retryDelay", "")).removesuffix("s")
                        try:
                            retry_delay = max(retry_delay, float(value))
                        except ValueError:
                            pass
                retry_delay = min(retry_delay, 60)
                last_error = f"429 rate limit (attempt {attempt + 1}/4): {error_text[:800]}"
                if attempt < 3:
                    LOG.warning("%s; waiting %.1fs before retry", last_error, retry_delay)
                    time.sleep(retry_delay)
                    continue
                raise RuntimeError(last_error)
            if response.status_code == 404:
                raise RuntimeError(f"Image model {self.model} returned 404: {response.text[:1000]}")
            response.raise_for_status()
            break
        parts_out = response.json()["candidates"][0]["content"]["parts"]
        for part in parts_out:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                target = Path(outdir) / f"scene-{index + 1:02d}-illustration.png"
                target.write_bytes(base64.b64decode(inline["data"]))
                return target
        raise RuntimeError(f"Image model returned no image for scene {index + 1}")


def cinematic_motion_frame(frame, t, duration):
    """Apply a subtle Ken Burns camera move to a generated illustration."""
    from PIL import Image
    import numpy as np
    image = Image.fromarray(frame)
    width, height = image.size
    progress = min(1.0, max(0.0, float(t) / max(float(duration), 0.1)))
    zoom = 1.0 + 0.045 * progress
    nw, nh = int(width * zoom), int(height * zoom)
    image = image.resize((nw, nh), Image.Resampling.LANCZOS)
    left = int((nw - width) * (0.35 + 0.3 * progress))
    top = int((nh - height) * (0.65 - 0.3 * progress))
    return np.asarray(image.crop((left, top, left + width, top + height)))


class VideoEditor:
    def render(self, story, outdir, index):
        import numpy as np
        from PIL import Image,ImageDraw,ImageFont
        from moviepy.editor import ImageClip,VideoClip,AudioFileClip,VideoFileClip,concatenate_videoclips
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            shape=lambda s:get_display(arabic_reshaper.reshape(s))
        except Exception: shape=lambda s:s
        voice,style=VoiceDirector().choose(story)
        outdir.mkdir(parents=True,exist_ok=True)
        vid=outdir/f"{story['id']}.mp4"; audiofile=outdir/f"{story['id']}.wav"
        narration=build_narration(story)
        provider=generate_voiceover(narration,voice,audiofile)
        LOG.info("Persian narration generated with %s",provider)
        source_audio=AudioFileClip(str(audiofile)); duration=max(60.0,float(source_audio.duration)); source_audio.close()
        padded_audiofile=pad_audio_to_duration(audiofile,duration)
        audio=AudioFileClip(str(padded_audiofile)); W,H=720,1280
        def font(size,bold=False,english=False):
            if english:
                p="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            else:
                p="/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
                if not Path(p).exists():
                    p="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            # Arabic is manually reshaped + bidi-reordered above, so BASIC prevents Pillow/RAQM from applying RTL a second time.
            layout=getattr(ImageFont,"Layout",None)
            engine=layout.BASIC if layout else None
            return ImageFont.truetype(p,size,layout_engine=engine) if Path(p).exists() else ImageFont.load_default()
        clips=[]
        (outdir / "asset_credits.json").unlink(missing_ok=True)
        footage_path, footage_credit = RealFootageProvider().acquire(story, outdir)
        footage_duration = 0.0
        if footage_path:
            try:
                real_clip = VideoFileClip(str(footage_path), audio=False)
                footage_duration = min(4.0, float(real_clip.duration))
                if footage_duration >= 2.0:
                    real_clip = (
                        real_clip.subclip(0, footage_duration)
                        .resize(height=H)
                        .crop(x_center=real_clip.w * H / real_clip.h / 2, y_center=H / 2, width=W, height=H)
                        .without_audio()
                    )
                    clips.append(real_clip)
                else:
                    real_clip.close()
                    footage_duration = 0.0
            except Exception as footage_error:
                LOG.warning("Licensed real footage could not be decoded: %s", footage_error)
                footage_duration = 0.0
        scene_duration = (duration - footage_duration) / len(story["scenes"])
        illustration_generator = IllustrationGenerator()
        strict_illustrations = os.getenv("REQUIRE_AI_ILLUSTRATIONS", "0") == "1"
        previous_illustration = None
        for n,scene in enumerate(story["scenes"]):
            try:
                illustration_path = illustration_generator.generate(story, scene, n, outdir, previous_illustration)
            except Exception:
                if strict_illustrations:
                    raise
                LOG.exception("Optional illustration failed; using procedural fallback")
                illustration_path = None
            if illustration_path:
                previous_illustration = illustration_path
            if illustration_path:
                try:
                    art = Image.open(illustration_path).convert("RGB")
                    scale = max(W / art.width, H / art.height)
                    art = art.resize((int(art.width * scale), int(art.height * scale)), Image.Resampling.LANCZOS)
                    left, top = (art.width - W) // 2, (art.height - H) // 2
                    im = art.crop((left, top, left + W, top + H))
                    from PIL import ImageEnhance
                    im = ImageEnhance.Brightness(im).enhance(0.72)
                except Exception as image_error:
                    LOG.warning("Could not use generated illustration: %s", image_error)
                    illustration_path = None
            if not illustration_path:
                im=Image.new("RGB",(W,H),(18,20,45))
                d0=ImageDraw.Draw(im)
                for y in range(H):
                    p=y/H; d0.line((0,y,W,y),fill=(int(18+15*p),int(18+8*p),int(45+30*p)))
            d=ImageDraw.Draw(im)
            d.text((W//2,100),"LOLMOTION",font=font(34,True,english=True),fill=(255,207,86),anchor="mm")
            d.rounded_rectangle((45,160,W-45,170),radius=5,fill=(70,70,100))
            d.rounded_rectangle((45,160,45+int((W-90)*(n+1)/len(story["scenes"])),170),radius=5,fill=(255,207,86))
            draw_wrapped_text(d,story["title"],W//2,225,font(30,True),(255,225,160),590,shape,line_gap=6,max_lines=2)
            d.rounded_rectangle((40,650,W-40,1080),radius=30,fill=(35,40,78),outline=(255,207,86),width=3)
            # Separate fixed-height caption zones prevent Persian and English from colliding.
            fa_font=font(34,True); en_font=font(22,english=True)
            fa_lines=wrap_text(scene["fa"],560,lambda value:(lambda b:b[2]-b[0])(d.textbbox((0,0),shape(value),font=fa_font)))
            if len(fa_lines)>4:
                fa_font=font(30,True)
            fa_lines=wrap_text(scene["fa"],560,lambda value:(lambda b:b[2]-b[0])(d.textbbox((0,0),shape(value),font=fa_font)))
            fa_height=sum((lambda b:b[3]-b[1])(d.textbbox((0,0),shape(line),font=fa_font))+8 for line in fa_lines[:4])
            fa_top=690+max(0,(175-fa_height)//2)
            draw_wrapped_text(d,scene["fa"],W//2,fa_top,fa_font,"white",560,shape,line_gap=8,max_lines=4)
            en_lines=wrap_text(scene["en"],560,lambda value:(lambda b:b[2]-b[0])(d.textbbox((0,0),value,font=en_font)))
            if len(en_lines)>4:
                en_font=font(20,english=True)
            en_height=sum((lambda b:b[3]-b[1])(d.textbbox((0,0),line,font=en_font))+6 for line in en_lines[:4])
            en_top=895+max(0,(155-en_height)//2)
            draw_wrapped_text(d,scene["en"],W//2,en_top,en_font,(195,205,230),560,line_gap=6,max_lines=4)
            d.text((W//2,1190),"FOLLOW FOR YOUR DAILY LAUGH",font=font(22,True,english=True),fill=(255,207,86),anchor="mm")
            # Generated storybook art gets a cinematic camera move; fallback art keeps procedural motion.
            base_frame = np.asarray(im)
            if illustration_path:
                animated_clip = VideoClip(
                    make_frame=lambda t, frame=base_frame, span=scene_duration:
                        cinematic_motion_frame(frame, t, span),
                    duration=scene_duration,
                )
            else:
                animated_clip = VideoClip(
                    make_frame=lambda t, frame=base_frame, scene_index=n, span=scene_duration:
                        draw_animated_scene(frame, t, scene_index, span),
                    duration=scene_duration,
                )
            clips.append(animated_clip)
        video=concatenate_videoclips(clips,method="compose").set_audio(audio.set_duration(duration)).set_duration(duration)
        video.write_videofile(str(vid),fps=24,codec="libx264",audio_codec="aac",preset="ultrafast",threads=2,logger=None)
        video.close(); audio.close(); [c.close() for c in clips]; audiofile.unlink(missing_ok=True); padded_audiofile.unlink(missing_ok=True)
        return vid,duration,voice,style

class QualityController:
    def review(self, path, duration, story):
        issues=[]
        if not story.get("rights_confirmed",True): issues.append("حقوق منبع تأیید نشده")
        if len(story.get("scenes",[]))<5 or any(not s.get("fa") or not s.get("en") for s in story.get("scenes",[])): issues.append("زیرنویس یا صحنه ناقص")
        try:
            raw=subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_type,width,height:format=duration","-of","json",str(path)],stderr=subprocess.STDOUT,timeout=20)
            data=json.loads(raw); streams=data["streams"]; v=next(s for s in streams if s["codec_type"]=="video")
            a=any(s["codec_type"]=="audio" for s in streams); actual=float(data["format"]["duration"])
            if abs(v["width"]/v["height"]-9/16)>0.015: issues.append("نسبت تصویر باید ۹:۱۶ باشد")
            if not a: issues.append("صدای روایت وجود ندارد")
            if actual<60 or duration<60: issues.append("مدت ویدئو کمتر از ۶۰ ثانیه است")
            # Sample two frames per second and compare pixels. A technically valid
            # slideshow with frozen cards must not receive a perfect QC score.
            try:
                import numpy as np
                frames = subprocess.check_output(
                    ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                     "fps=2,scale=32:32,format=gray", "-an", "-f", "rawvideo",
                     "-pix_fmt", "gray", "pipe:1"],
                    stderr=subprocess.STDOUT, timeout=45,
                )
                frame_size = 32 * 32
                count = len(frames) // frame_size
                if count < 8:
                    issues.append("فریم کافی برای بررسی حرکت وجود ندارد")
                else:
                    samples = np.frombuffer(frames[:count * frame_size], dtype=np.uint8).reshape(count, frame_size)
                    differences = np.mean(np.abs(np.diff(samples.astype(np.int16), axis=0)), axis=1)
                    moving = differences > 1.2
                    motion_ratio = float(np.mean(moving))
                    longest_still = current_still = 0
                    for is_moving in moving:
                        current_still = 0 if is_moving else current_still + 1
                        longest_still = max(longest_still, current_still)
                    if motion_ratio < 0.18 or longest_still > 6:
                        issues.append("حرکت تصویری کافی نیست؛ خروجی شبیه اسلاید ثابت است")
            except Exception as motion_error:
                issues.append("بررسی حرکت تصویر ناموفق: " + str(motion_error))
        except Exception as e: issues.append("بررسی فنی ویدئو ناموفق: "+str(e))
        return {"passed":not issues,"score":max(0,100-25*len(issues)),"issues":issues}


class BugFixer:
    """Self-healing runtime agent: repairs recoverable story/render failures and records incidents."""
    def __init__(self, outdir):
        self.outdir = Path(outdir)
        self.incidents = []

    def repair_story(self, story, issues):
        fixed = dict(story)
        scenes = []
        for scene in fixed.get("scenes", []):
            fa = re.sub(r"\s+", " ", str(scene.get("fa", "")).strip())
            en = re.sub(r"\s+", " ", str(scene.get("en", "")).strip())
            if fa and en:
                scenes.append({"fa": fa, "en": en})
        fixed["scenes"] = scenes
        fixed["title"] = re.sub(r"\s+", " ", str(fixed.get("title", "داستان طنز")).strip())[:90]
        fixed["narration"] = re.sub(r"\s+", " ", str(fixed.get("narration", "")).strip())
        fixed["hook"] = re.sub(r"\s+", " ", str(fixed.get("hook", fixed["title"])).strip())
        fixed["bugfix_notes"] = list(issues or [])
        return fixed

    def recover_render_error(self, story, error, attempt):
        message = f"{type(error).__name__}: {error}"
        self.incidents.append({"stage": "render", "attempt": attempt + 1, "story_id": story.get("id"), "error": message})
        LOG.exception("BugFixer caught render failure (attempt %s): %s", attempt + 1, message)
        for suffix in (".mp4", ".wav", "-padded.wav"):
            candidate = self.outdir / f"{story.get('id', 'unknown')}{suffix}"
            try:
                if candidate.exists() and candidate.stat().st_size < 1024:
                    candidate.unlink()
            except OSError:
                LOG.warning("BugFixer could not clean partial file %s", candidate)
        return self.repair_story(story, [message])

    def save_report(self):
        if not self.incidents:
            return
        self.outdir.mkdir(parents=True, exist_ok=True)
        report = self.outdir / "bugfix_report.json"
        existing = []
        if report.exists():
            try:
                existing = json.loads(report.read_text(encoding="utf-8"))
            except Exception:
                existing = []
        report.write_text(json.dumps(existing + self.incidents, ensure_ascii=False, indent=2), encoding="utf-8")


class GrowthAnalyst:
    def load(self,path):
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return {"category_weights":{},"approved":0,"rejected":0}

class PublishingManager:
    def send(self,path,story,score,env):
        token,chat=env.get("BOT_TOKEN"),env.get("CHAT_ID")
        if not token or not chat: raise RuntimeError("GitHub secrets BOT_TOKEN and CHAT_ID are required")
        caption=(f"🎬 LOLMOTION | {story['title']}\nدسته: {story['category']}\nشناسه: {story['id']}\nکیفیت: {score}/100\n\n{story['hook']}\n\n{story.get('caption_en','A little comedy, a lot of truth.')}\n\n#LOLMOTION #طنز #Comedy #Funny")
        credit_file = path.parent / "asset_credits.json"
        if credit_file.exists():
            try:
                credits = json.loads(credit_file.read_text(encoding="utf-8"))
                if credits:
                    credit = credits[0]
                    attribution = (
                        f"\n\n🎥 Source: {credit.get('title', 'Wikimedia Commons')} "
                        f"| {credit.get('license', '')} | {credit.get('source_url', '')}"
                    )
                    if credit.get("credit_required") and credit.get("artist"):
                        attribution += f" | Author: {credit['artist']}"
                    caption = caption[:max(0, 1024 - len(attribution))] + attribution
            except Exception as credit_error:
                LOG.warning("Could not format footage attribution: %s", credit_error)
        caption = caption[:1024]
        keyboard={"inline_keyboard":[[{"text":"✅ تأیید انتشار","callback_data":"approve:"+story["id"]},{"text":"❌ رد","callback_data":"reject:"+story["id"]}]]}
        with path.open("rb") as f:
            r=requests.post(f"https://api.telegram.org/bot{token}/sendVideo",data={"chat_id":chat,"caption":caption,"reply_markup":json.dumps(keyboard,ensure_ascii=False)},files={"video":(path.name,f,"video/mp4")},timeout=180)
        r.raise_for_status(); result=r.json()
        if not result.get("ok"): raise RuntimeError(str(result))
        return result["result"]

class LOLMOTION:
    def __init__(self,root=None,env=None):
        self.root=Path(root or "."); self.env=dict(os.environ if env is None else env)
        self.out=self.root/"output"; self.data=self.root/"data"
    def run(self,count=2,dry_run=False):
        self.data.mkdir(exist_ok=True); feedback=GrowthAnalyst().load(self.data/"feedback.json")
        bug_fixer=BugFixer(self.out)
        experiment = self.env.get("LOLMOTION_EXPERIMENT", os.getenv("LOLMOTION_EXPERIMENT", "")).strip()
        if experiment == "nasreddin_ai_donkey":
            topics=[{"topic":"ملانصرالدین و الاغ هوشمند","category":"folklore"}]
            count=1
            locked_story=experimental_nasreddin_story()
        else:
            topics=TrendHunter().run(feedback,max(6,count*3))
            locked_story=None
        results=[]
        for i,topic in enumerate(topics):
            if len(results)>=count: break
            story=locked_story.copy() if locked_story is not None else ComedyWriter().write(topic,i)
            story["id"]=f"lm-{time.strftime('%Y%m%d-%H%M%S')}-{i+1}"
            artifact=None; review=None
            for attempt in range(3):
                try:
                    path,duration,voice,style=VideoEditor().render(story,self.out,i)
                    artifact=path
                    review=QualityController().review(path,duration,story)
                    if review["passed"]:
                        break
                    LOG.warning("QC retry %s: %s",attempt+1,review["issues"])
                    if any("حقوق" in x for x in review["issues"]):
                        break
                    if locked_story is not None:
                        break
                    story=ComedyWriter().write(topic,i+attempt+1,story,review["issues"])
                    story=bug_fixer.repair_story(story,review["issues"])
                    story["id"]=f"lm-{time.strftime('%Y%m%d-%H%M%S')}-{i+1}-r{attempt+1}"
                except Exception as error:
                    story=bug_fixer.recover_render_error(story,error,attempt)
                    if attempt < 2 and locked_story is None:
                        story=ComedyWriter().write(topic,i+attempt+1,story,[str(error)])
                        story=bug_fixer.repair_story(story,[str(error)])
                        story["id"]=f"lm-{time.strftime('%Y%m%d-%H%M%S')}-{i+1}-fix{attempt+1}"
                    else:
                        review={"passed":False,"score":0,"issues":[f"خطای غیرقابل‌بازیابی: {error}"]}
                        break
            if not review or not review["passed"]:
                results.append({"status":"rejected","story_id":story["id"],"issues":review["issues"] if review else []}); continue
            if dry_run: results.append({"status":"ready_for_approval","story_id":story["id"],"video":str(artifact),"quality_score":review["score"]})
            else:
                message=PublishingManager().send(artifact,story,review["score"],self.env)
                results.append({"status":"sent_for_approval","story_id":story["id"],"telegram_message_id":message.get("message_id"),"quality_score":review["score"]})
        self.out.mkdir(exist_ok=True,parents=True)
        bug_fixer.save_report()
        (self.out/"run_report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
        return results
