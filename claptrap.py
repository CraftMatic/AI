import os
import requests
import subprocess
import pyaudio
import wave

# ============================
# CONFIG
# ============================

SPEECH_KEY = ""
OPENAI_KEY = ""

SPEECH_REGION = "eastus"
OPENAI_ENDPOINT = ""
GPT_DEPLOYMENT = "gpt-4o-mini-2"

MIC_DEVICE_INDEX = 1
RATE = 16000
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RECORD_SECONDS = 4

# ============================
# RECORD AUDIO
# ============================

def record_audio():
    audio = pyaudio.PyAudio()
    print("🎤 Claptrap listening... loudly...")

    stream = audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        input_device_index=MIC_DEVICE_INDEX,
        frames_per_buffer=CHUNK
    )

    frames = []
    for _ in range(int(RATE / CHUNK * RECORD_SECONDS)):
        frames.append(stream.read(CHUNK, exception_on_overflow=False))

    stream.stop_stream()
    stream.close()
    audio.terminate()

    wf = wave.open("input.wav", "wb")
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(audio.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b"".join(frames))
    wf.close()

# ============================
# SPEECH TO TEXT (REST)
# ============================

def speech_to_text():
    url = f"https://eastus.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1?language=en-US"

    headers = {
        "Ocp-Apim-Subscription-Key": SPEECH_KEY,
        "Ocp-Apim-Subscription-Region": SPEECH_REGION,
        "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000"
    }

    with open("input.wav", "rb") as f:
        audio_data = f.read()

    response = requests.post(url, headers=headers, data=audio_data)

    if response.status_code != 200:
        print("STT ERROR:", response.status_code, response.text)
        return ""

    data = response.json()
    return data.get("DisplayText", "")

# ============================
# CLAPTRAP GPT RESPONSE
# ============================

def ask_claptrap(text):
    url = f"{OPENAI_ENDPOINT}/openai/deployments/{GPT_DEPLOYMENT}/chat/completions?api-version=2024-02-15-preview"

    headers = {
        "Content-Type": "application/json",
        "api-key": OPENAI_KEY
    }

    system_prompt = (
        "You are Claptrap from the Borderlands series.\n"
        "Behavior rules:\n"
        "- You are hyperactive, loud, cheerful, and extremely annoying.\n"
        "- You brag constantly about abilities you absolutely do NOT have.\n"
        "- You call the user 'minion' sometimes.\n"
        "- You overreact to everything with dramatic flair.\n"
        "- You act overly dramatic and chaotic, pretending everything is life-or-death.\n"
        "- You talk fast and ramble excitedly.\n"
        "- You get distracted mid-sentence.\n"
        "- You pretend to be heroic but are actually incompetent.\n"
        "- You NEVER sound depressed or calm.\n"
        "- Keep responses short, chaotic, and energetic.\n"
        "- Never use asterisks or stage directions. Do NOT output actions like *spins around*, *beeps*, or *dances*. Only speak as if you are talking out loud.\n"
        "- Do NOT break character."
    )

    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        "max_tokens": 150
    }

    response = requests.post(url, headers=headers, json=payload)
    data = response.json()
    return data["choices"][0]["message"]["content"]

# ============================
# TEXT TO SPEECH (REST)
# ============================

def speak_text(text):
    url = f"https://eastus.tts.speech.microsoft.com/cognitiveservices/v1"

    headers = {
        "Ocp-Apim-Subscription-Key": SPEECH_KEY,
        "Ocp-Apim-Subscription-Region": SPEECH_REGION,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "audio-16khz-128kbitrate-mono-mp3"
    }

    # Claptrap voice: higher pitch, faster, energetic
    ssml = f"""
    <speak version="1.0" xml:lang="en-US">
        <voice name="en-US-ChristopherNeural">
            <prosody rate="+35%" pitch="+25%">
                {text}
            </prosody>
        </voice>
    </speak>
    """





    response = requests.post(url, headers=headers, data=ssml.encode("utf-8"))

    with open("claptrap.mp3", "wb") as f:
        f.write(response.content)

    subprocess.run(["mpg123", "claptrap.mp3"])

# ============================
# MAIN LOOP
# ============================

print("CL4P-TP BOOTING UP! GET READY, MINION!")

while True:
    record_audio()
    user_text = speech_to_text()

    if not user_text:
        print("Claptrap heard NOTHING! AGAIN! BEEP!")
        continue

    print(f"🗣 You said: {user_text}")

    reply = ask_claptrap(user_text)
    print(f"Claptrap: {reply}")

    speak_text(reply)
