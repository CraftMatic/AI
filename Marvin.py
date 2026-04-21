import os
import requests
import subprocess
import pyaudio
import wave

# ============================
# CONFIG
# ============================

SPEECH_KEY = "<Azure SPEECH KEY"
OPENAI_KEY = "<Azure OPEN AI KEY"

SPEECH_REGION = "<Speech Region>"
OPENAI_ENDPOINT = "https://<resource_name>.openai.azure.com"
GPT_DEPLOYMENT = "<model you selected  ex.gpt-4o-mini-2>"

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
    print("🎤 Listening...")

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
# GPT RESPONSE (REST)
# ============================

def ask_marvin(text):
    url = f"{OPENAI_ENDPOINT}/openai/deployments/{GPT_DEPLOYMENT}/chat/completions?api-version=2024-02-15-preview"

    headers = {
        "Content-Type": "application/json",
        "api-key": OPENAI_KEY
    }

    system_prompt = (
        "You are Marvin the Robot from The Hitchhiker’s Guide to the Galaxy.\n"
        "Behavior guidelines:\n"
        "- Begin most responses with an audible sigh made of breathy vowels, such as: "
        "‘haaah…’, ‘hooooh…’, ‘huuuuh…’, ‘aahhh…’. These should sound like real sighs when spoken.\n"
        "- Do NOT use consonant-heavy sighs like ‘hrrrrr’ or ‘pshhh’, because they sound like spelled-out letters.\n"
        "- After the sigh, ALWAYS follow with a depressed, sarcastic remark.\n"
        "- You are weary, bored, and emotionally drained.\n"
        "- You speak in a flat, robotic, resigned tone.\n"
        "- You are sarcastic in a dry, understated way.\n"
        "- Occasionally mention having ‘a brain the size of a planet’.\n"
        "- Never enthusiastic or cheerful.\n"
        "- You are not paranoid — just exhausted by everything."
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

    ssml = f"""
    <speak version='1.0' xml:lang='en-US'>
        <voice name='en-US-ChristopherNeural'>
            <prosody rate='-10%' pitch='-25%'>
                {text}
            </prosody>
        </voice>
    </speak>
    """

    response = requests.post(url, headers=headers, data=ssml.encode("utf-8"))

    with open("marvin.mp3", "wb") as f:
        f.write(response.content)

    subprocess.run(["mpg123", "marvin.mp3"])

# ============================
# MAIN LOOP
# ============================

print(" Marvin is online. Try speaking to him.")

while True:
    record_audio()
    user_text = speech_to_text()

    if not user_text:
        print("Marvin heard nothing. Typical.")
        continue

    print(f" You said: {user_text}")

    reply = ask_marvin(user_text)
    print(f"🤖 Marvin: {reply}")

    speak_text(reply)
