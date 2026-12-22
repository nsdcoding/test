"""Small subtitle strip near the bottom -> build/subs.ass"""
from timeline import B, END

PH = [  # (line, start, end, text)
    (0, 0.2, 3.9, "There is an old puzzle that the Greeks loved to argue about."),
    (1, 0.7, 3.6, "The hero Theseus sailed home in a wooden ship,"),
    (1, 3.95, 7.4, "and the people of Athens kept it in the harbour, to honour him."),
    (2, 0.7, 1.8, "But over the years,"),
    (2, 2.1, 3.9, "the planks began to rot."),
    (3, 0.2, 2.3, "So, one by one, they replaced them."),
    (3, 2.75, 3.9, "An old plank out."),
    (3, 4.6, 5.95, "A new plank in."),
    (4, 0.4, 4.35, "Until one day, not a single original piece was left."),
    (5, 0.0, 1.35, "So here is the question."),
    (5, 2.1, 3.4, "Is it still the same ship?"),
    (6, 0.2, 2.6, "If you say yes, then what makes it the same?"),
    (6, 2.8, 5.1, "Not the wood.  Every piece is new."),
    (7, 0.2, 3.85, "If you say no, then when did it stop being the ship of Theseus?"),
    (7, 4.4, 6.3, "Which plank was one too many?"),
    (8, 0.2, 5.1, "Centuries later, the philosopher Thomas Hobbes made it even harder."),
    (9, 0.45, 6.6, "Imagine someone gathered every old plank, and built them back together, exactly as before."),
    (10, 0.2, 1.7, "Now there are two ships."),
    (10, 2.15, 3.45, "Which one is the real one?"),
    (11, 0.4, 2.8, "This is not really a puzzle about boats."),
    (11, 2.95, 4.18, "It is about you."),
    (12, 0.4, 3.4, "Many of the cells in your body are replaced over the years."),
    (12, 3.7, 6.85, "Your thoughts, your tastes, your friends, your dreams."),
    (12, 7.1, 8.37, "They all change."),
    (13, 0.7, 4.5, "The child in your old photographs shares almost nothing with you now."),
    (13, 5.25, 8.04, "And yet, you look at that child, and say:  me."),
    (14, 0.0, 3.4, "Maybe what makes you, you, is not the material."),
    (14, 3.85, 6.5, "It is the shape.  The story."),
    (14, 7.05, 9.7, "The way each new piece is joined to the last."),
    (15, 0.4, 3.3, "The philosopher John Locke believed it was memory."),
    (15, 4.0, 8.09, "A thread that ties each version of you, to the one before."),
    (16, 0.4, 3.31, "So, do not be afraid of being rebuilt."),
    (17, 0.3, 1.85, "You are not the planks."),
    (17, 2.15, 3.81, "You are the voyage."),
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
Style: Sub,Caladea,40,&H20D3E6ED,&H000000FF,&H70120C08,&H90000000,0,1,0,0,100,100,1.2,0,1,1.3,1.6,2,200,200,62,1
Style: Title,Caladea,60,&H10D3E6ED,&H000000FF,&H00000000,&H00000000,0,1,0,0,100,100,12,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for i, a, b, txt in PH:
    ev.append(f"Dialogue: 0,{ts(B[i] + a)},{ts(B[i] + b)},Sub,,0,0,0,,{{\\fad(260,320)}}{txt}")
ev.append(f"Dialogue: 0,{ts(B[0] + 4.1)},{ts(B[1] + 2.2)},Title,,0,0,0,,{{\\fad(800,900)\\pos(960,250)}}the ship of theseus")
ev.append(f"Dialogue: 0,{ts(END - 5.0)},{ts(END - 0.6)},Sub,,0,0,0,,{{\\fad(900,900)}}the ship of theseus  ·  a puzzle as old as Plutarch")
open("build/subs.ass", "w").write(head + "\n".join(ev) + "\n")
print(len(ev), "events")
