"""Small subtitle strip near the bottom -> build/subs.ass"""
import os
from timeline import B, END
VERT = os.environ.get("VERT") == "1"

PH = [  # (line, start, end, text) - times inside each narration line
    (0, 0.0, 1.85, "Two and a half thousand years ago,"),
    (0, 2.2, 4.8, "Plato asked us to imagine a cave."),
    (1, 0.0, 2.45, "Deep inside, prisoners sit in chains."),
    (1, 2.9, 6.95, "They have been there since birth, and they can only look at one thing: a wall."),
    (2, 0.4, 2.6, "Behind them, a fire burns."),
    (2, 2.85, 7.65, "And between the fire and the prisoners, people walk past, carrying objects."),
    (3, 0.2, 2.8, "So all the prisoners ever see are shadows."),
    (3, 3.25, 6.9, "A bird.  A tree.  A flower."),
    (4, 0.35, 3.2, "To them, these shadows are not copies of things."),
    (4, 3.7, 6.05, "The shadows are reality."),
    (5, 0.2, 2.5, "Now imagine one prisoner is set free."),
    (5, 3.05, 6.65, "They turn around, and the firelight hurts their eyes."),
    (6, 0.6, 4.1, "They climb, slowly, toward the mouth of the cave."),
    (6, 5.1, 8.2, "Every step is harder.  Every step is brighter."),
    (7, 0.35, 3.35, "Outside, they see real things for the first time."),
    (7, 3.55, 5.7, "Real trees.  Real birds."),
    (7, 6.25, 8.5, "And at last, the sun itself."),
    (8, 0.15, 2.75, "For Plato, this is what learning is."),
    (8, 3.05, 5.35, "Not pouring facts into an empty mind,"),
    (8, 5.65, 8.0, "but turning the whole self toward the light."),
    (9, 0.7, 2.85, "But when they return to free the others,"),
    (9, 3.15, 4.35, "the prisoners laugh."),
    (9, 5.0, 6.85, "The shadows feel safer."),
    (10, 0.4, 3.3, "So, which of your certainties are only shadows?"),
    (10, 3.8, 5.4, "And will you turn around?"),
]

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

head = """[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Caladea,{FS},&H20D3E6ED,&H000000FF,&H70120C08,&H90000000,0,1,0,0,100,100,1.2,0,1,1.3,1.6,2,{ML},{ML},{MV},1
Style: Title,Caladea,64,&H10D3E6ED,&H000000FF,&H00000000,&H00000000,0,1,0,0,100,100,14,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for i, a, b, txt in PH:
    ev.append(f"Dialogue: 0,{ts(B[i] + a)},{ts(B[i] + b)},Sub,,0,0,0,,{{\\fad(260,320)}}{txt}")
ev.append(f"Dialogue: 0,{ts(0.3)},{ts(2.3)},Title,,0,0,0,,{{\\fad(500,600)\\fs46}}the cave")
ev.append(f"Dialogue: 0,{ts(END - 5.2)},{ts(END - 0.7)},Sub,,0,0,0,,{{\\fad(900,900)}}Plato  ·  The Republic, Book VII")
if VERT:
    P = dict(W=1080, H=1920, FS=54, ML=110, MV=600, FX=540, FY=700)
else:
    P = dict(W=1920, H=1080, FS=40, ML=200, MV=62, FX=960, FY=330)
head = head.replace("{W}", str(P["W"])).replace("{H}", str(P["H"])).replace("{FS}", str(P["FS"]))
head = head.replace("{ML}", str(P["ML"])).replace("{MV}", str(P["MV"]))
ev = [e.replace("{FX}", str(P["FX"])).replace("{FY}", str(P["FY"])) for e in ev]
open("build/subs_v.ass" if VERT else "build/subs.ass", "w").write(head + "\n".join(ev) + "\n")
print(len(ev), "events")
