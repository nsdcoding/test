"""Small subtitle strip near the bottom -> build/subs.ass"""
from timeline import B, END

PH = [  # (line, start, end, text) - times inside each narration line
    (0, 0.75, 3.5, "Every life begins as a single drop."),
    (0, 3.95, 6.2, "Small.  Uncertain."),
    (0, 6.85, 9.85, "Falling toward a world it does not yet understand."),
    (1, 0.3, 1.65, "Then it finds others."),
    (1, 2.0, 6.4, "Together, they become a stream, and the stream begins to move."),
    (2, 0.65, 2.85, "When we are young, we rush."),
    (2, 3.45, 5.5, "We want to be everywhere at once."),
    (2, 6.55, 9.3, "Louder.  Faster.  Further."),
    (3, 0.35, 2.15, "And then come the stones."),
    (3, 2.7, 5.0, "Failures.  Losses."),
    (3, 5.35, 6.75, "Doors that will not open."),
    (4, 0.3, 2.5, "But water never argues with a stone."),
    (4, 3.0, 5.2, "It simply finds another way around."),
    (5, 0.4, 2.6, "Slowly, the river learns."),
    (5, 2.85, 4.55, "The bend is not a detour."),
    (5, 4.7, 6.3, "The bend is the path."),
    (6, 0.3, 1.65, "There are seasons."),
    (6, 1.85, 3.7, "Some years are frozen and still."),
    (6, 4.05, 5.3, "Some are full of light."),
    (7, 0.0, 1.1, "Nothing stays."),
    (7, 1.5, 3.65, "Not the pain, and not the joy."),
    (7, 4.1, 6.2, "That is exactly what makes them precious."),
    (8, 0.25, 3.2, "And along the way, we give."),
    (8, 3.4, 5.85, "A field grows green because we passed."),
    (8, 6.45, 8.0, "A tree drinks."),
    (8, 8.45, 9.95, "A stranger rests."),
    (9, 0.45, 2.8, "In the end, the river does not disappear."),
    (9, 3.55, 4.55, "It widens."),
    (9, 4.95, 6.5, "It becomes the sea."),
    (10, 0.2, 2.1, "So don't hold on too tightly."),
    (10, 2.4, 5.4, "Flow.  Bend.  Give."),
    (10, 5.85, 8.1, "And trust where the water is taking you."),
]

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Caladea,40,&H20D3E6ED,&H000000FF,&H00000000,&H90000000,0,1,0,0,100,100,1.2,0,1,0,1.6,2,200,200,62,1
Style: Title,Caladea,64,&H10D3E6ED,&H000000FF,&H00000000,&H00000000,0,1,0,0,100,100,14,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for i, a, b, txt in PH:
    ev.append(f"Dialogue: 0,{ts(B[i] + a)},{ts(B[i] + b)},Sub,,0,0,0,,{{\\fad(260,320)}}{txt}")
ev.append(f"Dialogue: 0,{ts(0.3)},{ts(1.9)},Title,,0,0,0,,{{\\fad(500,600)\\fs46}}the river")
ev.append(f"Dialogue: 0,{ts(END - 3.6)},{ts(END - 0.6)},Title,,0,0,0,,{{\\fad(900,900)\\pos(960,330)}}flow")
open("build/subs.ass", "w").write(head + "\n".join(ev) + "\n")
print(len(ev), "events")
