import json, os, subprocess
from google.cloud import texttospeech as tts
from google.oauth2 import service_account
cr = service_account.Credentials.from_service_account_file(os.environ["SA"])
c = tts.TextToSpeechClient(credentials=cr)
lines = json.load(open("script.json"))
os.makedirs("audio", exist_ok=True)
durs = []
for i, t in enumerate(lines):
    r = c.synthesize_speech(input=tts.SynthesisInput(text=t),
        voice=tts.VoiceSelectionParams(language_code="en-US", name=os.environ.get("VOICE","en-US-Chirp3-HD-Achernar")),
        audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.LINEAR16, sample_rate_hertz=24000, speaking_rate=float(os.environ.get("RATE", "0.88"))))
    p = f"audio/l{i:02d}.wav"; open(p, "wb").write(r.audio_content)
    d = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]))
    durs.append(d); print(i, round(d,2))
json.dump(durs, open("durations.json","w"))
print("total", sum(durs))
