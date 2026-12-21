"""Small subtitle strip near the bottom -> build/subs.ass"""
import os
from timeline import B, END
VERT = os.environ.get("VERT") == "1"

PH = [  # (line, start, end, text)
    (0, 0.0, 0.85, "Who are you?"),
    (0, 1.2, 3.95, "Try to answer, without mentioning anyone else."),
    (1, 0.0, 2.35, "No family.  No friends."),
    (1, 2.6, 6.9, "No teachers.  No language that someone gave you.  Not even your name."),
    (2, 0.25, 1.9, "It is harder than it sounds."),
    (2, 2.35, 4.4, "Maybe, it is impossible."),
    (3, 0.35, 1.95, "In the sixteen hundreds,"),
    (3, 2.05, 7.25, "the French philosopher Ren\u00e9 Descartes went looking for the one thing he could not doubt."),
    (4, 0.3, 4.5, "He doubted his senses.  He doubted the world, and even his own body."),
    (4, 5.0, 7.4, "And he found one certainty."),
    (4, 7.85, 9.4, "I think, therefore I am."),
    (5, 0.2, 2.65, "In that picture, the self begins alone."),
    (5, 3.05, 5.5, "A single mind, sealed inside itself,"),
    (5, 5.8, 7.6, "looking out at everyone else."),
    (6, 0.2, 2.2, "It was a powerful idea."),
    (6, 3.15, 6.05, "And much of the modern world still thinks this way."),
    (6, 6.7, 11.7, "Independent.  Self made.  Separate."),
    (7, 0.0, 3.05, "But in southern Africa, there is a very different answer."),
    (7, 3.35, 4.65, "It is called Ubuntu."),
    (8, 0.35, 2.8, "It comes from a Zulu saying that means:"),
    (8, 3.0, 5.4, "a person is a person through other people."),
    (9, 0.3, 2.9, "Or, as the philosopher John Mbiti put it:"),
    (9, 3.25, 5.2, "I am, because we are."),
    (10, 0.0, 2.6, "Think about how you began."),
    (10, 2.6, 6.05, "Before you could think a single thought, someone held you."),
    (11, 0.4, 3.55, "Someone fed you.  Someone spoke to you,"),
    (11, 3.7, 7.6, "again and again, until the sounds became words."),
    (12, 0.7, 4.1, "Even the voice in your head, the one that says I,"),
    (12, 4.4, 7.1, "speaks a language you borrowed from others."),
    (13, 0.25, 3.95, "Your name was a gift.  Your fears were taught."),
    (13, 4.5, 7.4, "And your kindness was shown to you first."),
    (14, 0.3, 3.55, "Every person you have met has left something in you."),
    (14, 3.85, 7.7, "A habit.  A phrase.  A way of laughing."),
    (15, 0.0, 3.85, "You are not a single light.  You are a meeting place of many."),
    (16, 0.0, 3.7, "Pull one of those threads away, and you would be someone else."),
    (17, 0.35, 2.7, "Ubuntu is not only a description."),
    (17, 2.95, 4.75, "It is a way to live."),
    (18, 0.2, 4.75, "If I am made through you, then your suffering is not separate from mine."),
    (19, 0.55, 3.35, "Archbishop Desmond Tutu described it simply."),
    (19, 4.0, 6.65, "My humanity is bound up in yours."),
    (20, 0.3, 4.05, "When one person is humiliated, all of us are made smaller."),
    (20, 4.6, 7.3, "When one is lifted, we all rise."),
    (21, 0.7, 4.25, "This is why, in Ubuntu, a stranger is not a threat."),
    (21, 4.7, 8.0, "A stranger is a part of you, that you have not met yet."),
    (22, 0.0, 5.1, "Welcome.  Forgiveness.  Sharing."),
    (22, 5.1, 9.85, "These are not sacrifices.  They are how a self stays whole."),
    (23, 0.0, 4.9, "And Ubuntu does not erase the individual.  Every light still burns with its own colour."),
    (24, 0.0, 3.3, "It only says that no light shines alone."),
    (24, 3.9, 6.55, "Its glow is made of every light around it."),
    (25, 0.0, 2.9, "So.  Who are you?"),
    (26, 0.3, 5.6, "Maybe the truest answer is not a single word, but a long list of names."),
    (27, 0.7, 2.3, "The people who raised you."),
    (27, 3.4, 6.55, "The ones who hurt you, and the ones who healed you."),
    (27, 7.2, 9.1, "The strangers who were kind."),
    (28, 0.0, 2.3, "You are, because they are."),
    (29, 0.35, 5.5, "And somewhere, right now, someone is becoming who they are, because of you."),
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
ev.append(f"Dialogue: 0,{ts(B[7] + 3.4)},{ts(B[7] + 7.6)},Title,,0,0,0,,{{\\fad(700,900)\\pos(960,300)}}ubuntu")
ev.append(f"Dialogue: 0,{ts(END - 5.2)},{ts(END - 0.7)},Sub,,0,0,0,,{{\\fad(900,900)}}ubuntu  ·  I am because we are")
if VERT:
    P = dict(W=1080, H=1920, FS=54, ML=110, MV=600, FX=540, FY=700)
else:
    P = dict(W=1920, H=1080, FS=40, ML=200, MV=62, FX=960, FY=330)
head = head.replace("{W}", str(P["W"])).replace("{H}", str(P["H"])).replace("{FS}", str(P["FS"]))
head = head.replace("{ML}", str(P["ML"])).replace("{MV}", str(P["MV"]))
ev = [e.replace("{FX}", str(P["FX"])).replace("{FY}", str(P["FY"])) for e in ev]
open("build/subs_v.ass" if VERT else "build/subs.ass", "w").write(head + "\n".join(ev) + "\n")
print(len(ev), "events")
