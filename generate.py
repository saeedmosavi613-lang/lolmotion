import os
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np
from moviepy.editor import ImageClip, AudioClip, CompositeVideoClip

WIDTH, HEIGHT = 720, 1280
FPS = 24
DURATION = 65

STORIES = [
    {
        "title": "WHEN YOU TRY TO SAVE MONEY",
        "lines": [
            "I decided to stop wasting money.",
            "No more coffee shops.",
            "No more online shopping.",
            "I was finally becoming responsible.",
            "Then I saw a discount.",
            "It was 70 percent OFF!",
            "I saved so much money!",
            "By spending money I didn't have."
        ]
    },
    {
        "title": "MY BRAIN AT 3 AM",
        "lines": [
            "Time to sleep.",
            "Wait... did I say something embarrassing in 2014?",
            "Why did I remember that?",
            "What if penguins have knees?",
            "I need to wake up in four hours.",
            "One last thought...",
            "What if my pillow is judging me?"
        ]
    }
]

def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def make_frame(title, text, index):
    image = Image.new("RGB", (WIDTH, HEIGHT), (15, 18, 38))
    draw = ImageDraw.Draw(image)

    for y in range(HEIGHT):
        shade = int(25 + 25 * y / HEIGHT)
        draw.line((0, y, WIDTH, y), fill=(shade, 15, 55))

    title_font = get_font(38)
    text_font = get_font(48)

    draw.text((WIDTH//2, 220), title, font=title_font,
              fill=(255, 210, 80), anchor="mm")

    draw.rounded_rectangle(
        (55, 390, WIDTH-55, 850),
        radius=35, fill=(30, 35, 75),
        outline=(255, 210, 80), width=4
    )

    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = current + " " + word
        if draw.textbbox((0, 0), test, font=text_font)[2] > 550:
            lines.append(current)
            current = word
        else:
            current = test

    if current:
        lines.append(current)

    start_y = 600 - len(lines) * 35
    for line in lines:
        draw.text((WIDTH//2, start_y), line.strip(),
                  font=text_font, fill="white", anchor="mm")
        start_y += 75

    draw.text((WIDTH//2, 1050), "LOLMOTION",
              font=get_font(34), fill=(255, 210, 80), anchor="mm")

    return np.array(image)

def make_video(story, number):
    lines = story["lines"]
    frames = []

    for i in range(len(lines)):
        frame = make_frame(story["title"], lines[i], i)
        frames.append(
            ImageClip(frame).set_duration(DURATION / len(lines))
        )

    video = CompositeVideoClip(
        [clip.set_start(i * DURATION / len(lines))
         for i, clip in enumerate(frames)],
        size=(WIDTH, HEIGHT)
    ).set_duration(DURATION)

    output = f"video_{number}.mp4"
    video.write_videofile(
        output,
        fps=FPS,
        codec="libx264",
        audio=False,
        preset="ultrafast",
        logger=None
    )

    video.close()
    print(f"Created {output}")

if __name__ == "__main__":
    for i, story in enumerate(STORIES, 1):
        make_video(story, i)
