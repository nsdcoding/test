"""Small subtitle strip near the bottom -> build/subs.ass"""
import os
from timeline import B, END
VERT = os.environ.get("VERT") == "1"

PH = [  # (line, start, end, text)
    (0, 0.0, 0.9, "Who are you?"),
    (0, 1.1, 3.95, "Try to answer, without mentioning anyone else."),
    (1, 0.0, 2.35, "No family.  No friends."),
    (1, 2.65, 6.9, "No teachers.  No language that someone gave you.  Not even your name."),
    (2, 0.0, 1.75, "It is harder than it sounds."),
    (2, 1.95, 3.75, "Maybe, it is impossible."),
    (3, 0.25, 3.6, "In the sixteen hundreds, the French philosopher Ren\u00e9 Descartes"),
    (3, 3.8, 6.65, "went looking for the one thing he could not doubt."),
    (4, 0.45, 2.1, "He doubted his senses."),
    (4, 2.45, 5.55, "He doubted the world, and even his own body."),
    (4, 6.15, 7.9, "And he found one certainty."),
    (4, 8.35, 11.1, "I think, therefore I am."),
    (5, 0.3, 2.65, "In that picture, the self begins alone."),
    (5, 3.1, 5.75, "A single mind, sealed inside itself,"),
    (5, 6.05, 8.1, "looking out at everyone else."),
    (6, 0.35, 1.8, "It was a powerful idea."),
    (6, 2.95, 5.6, "And much of the modern world still thinks this way."),
    (6, 6.3, 10.0, "Independent.  Self made.  Separate."),
    (7, 0.0, 3.15, "But in southern Africa, there is a very different answer."),
    (7, 3.6, 5.75, "It is called Ubuntu."),
    (8, 0.3, 2.65, "It comes from a Zulu saying that means:"),
    (8, 2.85, 5.35, "a person is a person through other people."),
    (9, 0.35, 2.9, "Or, as the philosopher John Mbiti put it:"),
    (9, 3.3, 5.2, "I am, because we are."),
    (10, 0.45, 1.6, "Notice the order."),
    (10, 2.5, 7.15, "For Descartes, the self comes first, and other people come later."),
    (10, 7.9, 13.0, "In Ubuntu, other people come first, and the self is what grows between them."),
    (11, 0.0, 1.6, "Think about how you began."),
    (11, 2.3, 6.0, "Before you could think a single thought, someone held you."),
    (12, 0.3, 1.7, "Someone fed you."),
    (12, 2.15, 7.55, "Someone spoke to you, again and again, until the sounds became words."),
    (13, 0.0, 2.7, "Even the voice in your head, the one that says I,"),
    (13, 2.7, 5.5, "speaks a language you borrowed from others."),
    (14, 0.75, 2.25, "Your name was a gift."),
    (14, 2.7, 4.05, "Your fears were taught."),
    (14, 4.9, 7.55, "And your kindness was shown to you first."),
    (15, 0.35, 3.55, "Every person you have met has left something in you."),
    (15, 3.9, 7.7, "A habit.  A phrase.  A way of laughing."),
    (16, 0.0, 1.5, "You are not a single light."),
    (16, 1.7, 3.5, "You are a meeting place of many."),
    (17, 0.35, 2.25, "Pull one of those threads away,"),
    (17, 2.8, 4.25, "and you would be someone else."),
    (18, 0.55, 2.75, "So a self is not something you have."),
    (18, 3.05, 5.9, "It is something you keep becoming, together."),
    (19, 0.3, 2.6, "Ubuntu is not only a description."),
    (19, 3.15, 5.0, "It is a way to live."),
    (20, 0.0, 1.55, "If I am made through you,"),
    (20, 2.25, 4.75, "then your suffering is not separate from mine."),
    (21, 0.35, 3.1, "Archbishop Desmond Tutu described it simply."),
    (21, 3.85, 6.2, "My humanity is bound up in yours."),
    (22, 0.75, 4.7, "When one person is humiliated, all of us are made smaller."),
    (22, 5.3, 8.3, "When one is lifted, we all rise."),
    (23, 0.45, 4.25, "This is why, in Ubuntu, a stranger is not a threat."),
    (23, 4.7, 8.0, "A stranger is a part of you, that you have not met yet."),
    (24, 0.35, 4.45, "Welcome.  Forgiveness.  Sharing."),
    (24, 5.2, 10.1, "These are not sacrifices.  They are how a self stays whole."),
    (25, 0.25, 3.5, "When apartheid ended, Tutu drew on this idea"),
    (25, 3.75, 7.05, "to lead South Africa's Truth and Reconciliation Commission."),
    (25, 7.7, 11.25, "He believed a wounded people could only heal together."),
    (26, 0.6, 3.4, "And Ubuntu does not erase the individual."),
    (26, 3.95, 7.25, "Every light still burns with its own colour."),
    (27, 0.3, 2.65, "It only says that no light shines alone."),
    (27, 3.25, 5.75, "Its glow is made of every light around it."),
    (28, 0.0, 2.9, "In a world that keeps telling us to stand alone,"),
    (28, 3.0, 5.65, "that is a quiet kind of revolution."),
    (29, 0.3, 2.55, "So.  Who are you?"),
    (30, 0.3, 3.0, "Maybe the truest answer is not a single word,"),
    (30, 3.2, 5.0, "but a long list of names."),
    (31, 0.0, 1.5, "The people who raised you."),
    (31, 2.0, 4.75, "The ones who hurt you, and the ones who healed you."),
    (31, 5.25, 7.0, "The strangers who were kind."),
    (32, 0.0, 1.9, "You are, because they are."),
    (33, 0.35, 5.6, "And somewhere, right now, someone is becoming who they are, because of you."),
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
ev.append(f"Dialogue: 0,{ts(B[7] + 3.7)},{ts(B[7] + 7.4)},Title,,0,0,0,,{{\\fad(700,900)\\pos(960,300)}}ubuntu")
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
