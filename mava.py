import re
import json
import sys
sys.stdout.reconfigure(line_buffering=True)
import os
import subprocess
import time
import urllib.parse
import speech_recognition as sr
from gtts import gTTS
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise SystemExit("GEMINI_API_KEY is required. Set it in the environment before running Mava.")
client = genai.Client(api_key=api_key)

WAKE_WORDS = ["హే మావా", "హే మావ", "హే మామ", "ఏ మావా", "హే మా", "ఎమ్మెల్యే", "hey mava", "hey mama"]

SYSTEM_PROMPT = """
You are 'Mawa' (మావా), a hands-free macOS automation engine running on a MacBook Air M2.
Home directory: /Users/yerramreddytarunkumarreddy

Classify the user's Telugu voice command into ONE of these exact formats:

1. PLAY_YOUTUBE:<search query in English or Telugu>
  - Use when the user wants to play a song, video, movie trailer, tutorial, or music on YouTube (e.g., "యూట్యూబ్‌లో దేవర సాంగ్ ప్లే చెయ్", "పైథాన్ ట్యుటోరియల్ వీడియో ప్లే చెయ్").
2. MEDIA_KEY:<pause|play|fullscreen|mute|next_tab|close_tab>
  - Use when the user says pause/resume video, fullscreen, mute, next tab, or close tab.
3. CMD:<single safe executable zsh or osascript command>
  - Use for all other macOS controls:
    - Bluetooth ON: /opt/homebrew/bin/blueutil --power 1 || /usr/local/bin/blueutil --power 1
    - Bluetooth OFF: /opt/homebrew/bin/blueutil --power 0 || /usr/local/bin/blueutil --power 0
    - Wi-Fi ON: networksetup -setairportpower en0 on
    - Wi-Fi OFF: networksetup -setairportpower en0 off
    - Volume (0-100): osascript -e "set volume output volume 70"
    - Mute / Unmute system audio: osascript -e "set volume with output muted" (or "without output muted")
    - Brightness up: osascript -e 'tell application "System Events" to key code 144'
    - Brightness down: osascript -e 'tell application "System Events" to key code 145'
    - Dark Mode ON/OFF: osascript -e 'tell app "System Events" to tell appearance preferences to set dark mode to true' (or false)
    - Sleep Mac / System Sleep Mode: pmset sleepnow
    - Lock Screen / Display Sleep: pmset displaysleepnow
    - Screenshot to Desktop: screencapture -x /Users/yerramreddytarunkumarreddy/Desktop/screenshot_$(date +%s).png
    - Open/Close Apps, Search/Open/Create/Move files in /Users/yerramreddytarunkumarreddy
  - Output ONLY the raw command after CMD:, no markdown or backticks.
4. ECHO_REPLY:<natural, helpful response in Telugu script calling the user 'మావా'>
  - Use for questions, explanations, teaching, or casual conversation.
"""

chat_session = client.chats.create(
    model="gemini-flash-lite-latest",
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.3,
    )
)

def speak_telugu(text):
    print(f"మావా: {text}")
    mp3_path = "/Users/yerramreddytarunkumarreddy/HeyMava/reply.mp3"
    tts = gTTS(text=text, lang="te")
    tts.save(mp3_path)
    subprocess.run(["afplay", mp3_path])
    if os.path.exists(mp3_path):
        os.remove(mp3_path)
    time.sleep(0.4)

def play_top_youtube_video(query):
    import urllib.request, urllib.parse, time
    video_id = None
    try:
        q = urllib.parse.quote(query)
        req = urllib.request.Request(
            f"https://www.youtube.com/results?search_query={q}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
        m = re.search(r"\"videoId\":\"([a-zA-Z0-9_-]{11})\"", html)
        if m:
            video_id = m.group(1)
    except Exception as e:
        print(f"YouTube search fetch error: {e}", flush=True)

    video_url = (
        f"https://www.youtube.com/watch?v={video_id}&autoplay=1"
        if video_id
        else f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    )
    print(f"Opening YouTube URL: {video_url}", flush=True)
    res = subprocess.run(["open", "-a", "Google Chrome", video_url], check=False)
    if res.returncode != 0:
        subprocess.run(["open", video_url], check=False)
    time.sleep(3)
    subprocess.run(["osascript", "-e", 'tell application "System Events" to keystroke space'], check=False)


def handle_media_key(action):
    scripts = {
        "play": 'tell application "Google Chrome" to activate\ntell application "System Events" to keystroke space',
        "pause": 'tell application "Google Chrome" to activate\ntell application "System Events" to keystroke space',
        "fullscreen": 'tell application "System Events" to keystroke "f"',
        "mute": 'tell application "System Events" to keystroke "m"',
        "next_tab": 'tell application "System Events" to key code 48 using {control down}',
        "close_tab": 'tell application "System Events" to keystroke "w" using {command down}',
    }
    script = scripts.get(action.strip().lower())
    if script:
        subprocess.run(["osascript", "-e", script], check=True)

def execute_mac_command(telugu_command):
    cmd_lower = telugu_command.lower()

    # 0. System Sleep Mode (MacBook Sleep)
    if any(k in cmd_lower for k in ["సిస్టం ని స్లీప్", "సిస్టం స్లీప్", "స్లీప్ మోడ్", "లాప్‌టాప్ స్లీప్", "system sleep", "sleep mode"]):
        speak_telugu("సిస్టం ని స్లీప్ మోడ్ లో పెడుతున్నాను మావా.")
        subprocess.run(["pmset", "sleepnow"], check=False)
        return

    # 1. Stop Job Agent
    stop_words = ["ఆపు", "ఆపేయ్", "బంద్", "క్లోజ్", "stop", "cancel", "kill", "close", "quit", "abort"]
    if any(s in cmd_lower for s in stop_words) and any(
        t in cmd_lower for t in ["జాబ్", "అప్లై", "ఏజెంట్", "బ్రౌజర్", "క్రోమ్", "apply", "job", "agent", "browser", "chrome"]
    ):
        subprocess.run(["pkill", "-f", "apply_agent.py"], check=False)
        subprocess.run(["pkill", "-f", "JobAgent/browser_profile"], check=False)
        speak_telugu("సరే మావా, జాబ్ అప్లై ఏజెంట్‌ని ఆపేశాను.")
        return

    # 2. Start Job Agent
    if any(k in cmd_lower for k in ["జాబ్", "అప్లై", "అప్లికేషన్", "రెజ్యూమే", "పోర్టల్", "ఏజెంట్", "apply", "job", "resume", "portal"]):
        subprocess.Popen(["afplay", "/System/Library/Sounds/Tink.aiff"])
        speak_telugu("సరే మావా, నువ్వు చెప్పిన రోల్ మరియు రెజ్యూమేతో జాబ్ అప్లికేషన్ ఏజెంట్ స్టార్ట్ చేస్తున్నాను.")
        extract_prompt = f"""Extract the target job role and resume filename keyword from this command: "{telugu_command}".
Return ONLY valid JSON: {{"role": "extracted role or SOC Analyst", "resume": "resume keyword or empty string"}}."""
        r = client.models.generate_content(
            model="gemini-flash-lite-latest",
            contents=extract_prompt,
            config={"response_mime_type": "application/json"}
        )
        info = json.loads(r.text)
        role = info.get("role", "SOC Analyst").replace('"', '').replace("'", "")
        resume = info.get("resume", "").replace('"', '').replace("'", "")
        api_key = os.environ.get("GEMINI_API_KEY", "")

        py_bin = "/Users/yerramreddytarunkumarreddy/HeyMava/venv/bin/python"
        agent_script = "/Users/yerramreddytarunkumarreddy/JobAgent/apply_agent.py"
        shell_cmd = f"export GEMINI_API_KEY='{api_key}' && '{py_bin}' '{agent_script}' --role '{role}'"
        if resume:
            shell_cmd += f" --resume '{resume}'"
        shell_cmd += " --auto"

        osa_script = f'''tell application "Terminal"
    activate
    do script "{shell_cmd}"
end tell'''
        subprocess.Popen(["osascript", "-e", osa_script])
        return

    # 3. Vision Click
    if any(k in cmd_lower for k in ["క్లిక్", "నొక్కు", "సెలెక్ట్", "click", "press", "select"]):
        subprocess.Popen(["afplay", "/System/Library/Sounds/Tink.aiff"])
        subprocess.run([
            "/Users/yerramreddytarunkumarreddy/HeyMava/venv/bin/python",
            "/Users/yerramreddytarunkumarreddy/HeyMava/vision_click.py",
            telugu_command
        ])
        return

    # 4. Ask Gemini for Action / YouTube / System Command
    subprocess.Popen(["afplay", "/System/Library/Sounds/Tink.aiff"])
    response = chat_session.send_message(telugu_command)
    reply_raw = response.text.strip()

    if reply_raw.startswith("PLAY_YOUTUBE:"):
        query = reply_raw.replace("PLAY_YOUTUBE:", "", 1).strip()
        print(f"Playing YouTube: {query}")
        play_top_youtube_video(query)
        speak_telugu(f"యూట్యూబ్‌లో {query} వీడియో ప్లే చేస్తున్నాను మావా.")
    elif reply_raw.startswith("MEDIA_KEY:"):
        action = reply_raw.replace("MEDIA_KEY:", "", 1).strip().lower()
        if any(w in telugu_command.lower() for w in ["ప్లే", "play", "start", "resume"]):
            action = "play"
        print(f"Media action: {action}")
        handle_media_key(action)
        speak_telugu("సరే మావా.")
    elif reply_raw.startswith("CMD:"):
        action = reply_raw.replace("CMD:", "", 1).strip()
        print(f"Executing: {action}")
        try:
            subprocess.run(action, shell=True, check=True)
            speak_telugu("పని పూర్తయింది మావా.")
        except Exception as e:
            print(f"Error: {e}")
            speak_telugu("క్షమించు మావా, ఆ పని చేయడంలో చిన్న సమస్య వచ్చింది.")
    else:
        clean_reply = reply_raw.replace("ECHO_REPLY:", "", 1).strip()
        speak_telugu(clean_reply)

def listen_loop():
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.pause_threshold = 1.0
    recognizer.dynamic_energy_threshold = True

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.8)
        speak_telugu("నేను సిద్ధంగా ఉన్నాను మావా.")
        active_until = 0

        while True:
            try:
                is_awake = time.time() < active_until
                print("Listening (Active)..." if is_awake else "Listening for హే మావా...")
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=15)
                text = recognizer.recognize_google(audio, language="te-IN").lower()
                print(f"Heard: {text}")

                if any(p in text for p in ["ఆక్టివ్", "యాక్టివ్", "లిసనింగ్", "సరే మా", "నువ్వు చెప్పిన రోల్", "సిద్ధంగా ఉన్నాను", "పని పూర్తయింది"]):
                    continue

                has_wake = any(wake in text for wake in WAKE_WORDS)
                if True:
                    active_until = time.time() + 45
                    is_system_sleep = any(w in text for w in ["సిస్టం", "system", "లాప్", "laptop", "mac", "మోడ్", "mode"])
                    if any(s in text for s in ["బై మావా", "స్లీప్", "నిద్రపో", "సైలెంట్", "sleep", "silent"]) and not is_system_sleep:
                        active_until = 0
                        speak_telugu("సరే మావా, మళ్ళీ పిలిచినప్పుడు వస్తాను.")
                        continue

                    command = text
                    for wake in WAKE_WORDS:
                        command = command.replace(wake, "").strip()

                    if not command:
                        speak_telugu("చెప్పు మావా, ఏం చేయాలి?")
                        audio_cmd = recognizer.listen(source, timeout=6, phrase_time_limit=12)
                        command = recognizer.recognize_google(audio_cmd, language="te-IN")
                        print(f"Command: {command}")
                        active_until = time.time() + 45

                    execute_mac_command(command)
                    active_until = time.time() + 45

            except (sr.WaitTimeoutError, sr.UnknownValueError):
                pass
            except sr.RequestError:
                speak_telugu("ఇంటర్నెట్ కనెక్షన్ చెక్ చెయ్ మావా.")
                time.sleep(5)
            except Exception as e:
                print(f"Loop error: {e}")

if __name__ == "__main__":
    listen_loop()
import re
import json
import sys
sys.stdout.reconfigure(line_buffering=True)
import os
import subprocess
import time
import urllib.parse
import speech_recognition as sr
from gtts import gTTS
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise SystemExit("GEMINI_API_KEY is required. Set it in the environment before running Mava.")
client = genai.Client(api_key=api_key)

WAKE_WORDS = ["హే మావా", "హే మావ", "హే మామ", "ఏ మావా", "హే మా", "ఎమ్మెల్యే", "hey mava", "hey mama"]

SYSTEM_PROMPT = """
You are 'Mawa' (మావా), a hands-free macOS automation engine running on a MacBook Air M2.
Home directory: /Users/yerramreddytarunkumarreddy

Classify the user's Telugu voice command into ONE of these exact formats:

1. PLAY_YOUTUBE:<search query in English or Telugu>
  - Use when the user wants to play a song, video, movie trailer, tutorial, or music on YouTube (e.g., "యూట్యూబ్‌లో దేవర సాంగ్ ప్లే చెయ్", "పైథాన్ ట్యుటోరియల్ వీడియో ప్లే చెయ్").
2. MEDIA_KEY:<pause|play|fullscreen|mute|next_tab|close_tab>
  - Use when the user says pause/resume video, fullscreen, mute, next tab, or close tab.
3. CMD:<single safe executable zsh or osascript command>
  - Use for all other macOS controls:
    - Bluetooth ON: /opt/homebrew/bin/blueutil --power 1 || /usr/local/bin/blueutil --power 1
    - Bluetooth OFF: /opt/homebrew/bin/blueutil --power 0 || /usr/local/bin/blueutil --power 0
    - Wi-Fi ON: networksetup -setairportpower en0 on
    - Wi-Fi OFF: networksetup -setairportpower en0 off
    - Volume (0-100): osascript -e "set volume output volume 70"
    - Mute / Unmute system audio: osascript -e "set volume with output muted" (or "without output muted")
    - Brightness up: osascript -e 'tell application "System Events" to key code 144'
    - Brightness down: osascript -e 'tell application "System Events" to key code 145'
    - Dark Mode ON/OFF: osascript -e 'tell app "System Events" to tell appearance preferences to set dark mode to true' (or false)
    - Sleep Mac / System Sleep Mode: pmset sleepnow
    - Lock Screen / Display Sleep: pmset displaysleepnow
    - Screenshot to Desktop: screencapture -x /Users/yerramreddytarunkumarreddy/Desktop/screenshot_$(date +%s).png
    - Open/Close Apps, Search/Open/Create/Move files in /Users/yerramreddytarunkumarreddy
  - Output ONLY the raw command after CMD:, no markdown or backticks.
4. ECHO_REPLY:<natural, helpful response in Telugu script calling the user 'మావా'>
  - Use for questions, explanations, teaching, or casual conversation.
"""

chat_session = client.chats.create(
    model="gemini-flash-lite-latest",
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.3,
    )
)

def speak_telugu(text):
    print(f"మావా: {text}")
    mp3_path = "/Users/yerramreddytarunkumarreddy/HeyMava/reply.mp3"
    tts = gTTS(text=text, lang="te")
    tts.save(mp3_path)
    subprocess.run(["afplay", mp3_path])
    if os.path.exists(mp3_path):
        os.remove(mp3_path)
    time.sleep(0.4)

def play_top_youtube_video(query):
    import urllib.request, urllib.parse, time
    video_id = None
    try:
        q = urllib.parse.quote(query)
        req = urllib.request.Request(
            f"https://www.youtube.com/results?search_query={q}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
        m = re.search(r"\"videoId\":\"([a-zA-Z0-9_-]{11})\"", html)
        if m:
            video_id = m.group(1)
    except Exception as e:
        print(f"YouTube search fetch error: {e}", flush=True)

    video_url = (
        f"https://www.youtube.com/watch?v={video_id}&autoplay=1"
        if video_id
        else f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    )
    print(f"Opening YouTube URL: {video_url}", flush=True)
    res = subprocess.run(["open", "-a", "Google Chrome", video_url], check=False)
    if res.returncode != 0:
        subprocess.run(["open", video_url], check=False)
    time.sleep(3)
    subprocess.run(["osascript", "-e", 'tell application "System Events" to keystroke space'], check=False)


def handle_media_key(action):
    scripts = {
        "play": 'tell application "Google Chrome" to activate\ntell application "System Events" to keystroke space',
        "pause": 'tell application "Google Chrome" to activate\ntell application "System Events" to keystroke space',
        "fullscreen": 'tell application "System Events" to keystroke "f"',
        "mute": 'tell application "System Events" to keystroke "m"',
        "next_tab": 'tell application "System Events" to key code 48 using {control down}',
        "close_tab": 'tell application "System Events" to keystroke "w" using {command down}',
    }
    script = scripts.get(action.strip().lower())
    if script:
        subprocess.run(["osascript", "-e", script], check=True)

def execute_mac_command(telugu_command):
    cmd_lower = telugu_command.lower()

    # 0. System Sleep Mode (MacBook Sleep)
    if any(k in cmd_lower for k in ["సిస్టం ని స్లీప్", "సిస్టం స్లీప్", "స్లీప్ మోడ్", "లాప్‌టాప్ స్లీప్", "system sleep", "sleep mode"]):
        speak_telugu("సిస్టం ని స్లీప్ మోడ్ లో పెడుతున్నాను మావా.")
        subprocess.run(["pmset", "sleepnow"], check=False)
        return

    # 1. Stop Job Agent
    stop_words = ["ఆపు", "ఆపేయ్", "బంద్", "క్లోజ్", "stop", "cancel", "kill", "close", "quit", "abort"]
    if any(s in cmd_lower for s in stop_words) and any(
        t in cmd_lower for t in ["జాబ్", "అప్లై", "ఏజెంట్", "బ్రౌజర్", "క్రోమ్", "apply", "job", "agent", "browser", "chrome"]
    ):
        subprocess.run(["pkill", "-f", "apply_agent.py"], check=False)
        subprocess.run(["pkill", "-f", "JobAgent/browser_profile"], check=False)
        speak_telugu("సరే మావా, జాబ్ అప్లై ఏజెంట్‌ని ఆపేశాను.")
        return

    # 2. Start Job Agent
    if any(k in cmd_lower for k in ["జాబ్", "అప్లై", "అప్లికేషన్", "రెజ్యూమే", "పోర్టల్", "ఏజెంట్", "apply", "job", "resume", "portal"]):
        subprocess.Popen(["afplay", "/System/Library/Sounds/Tink.aiff"])
        speak_telugu("సరే మావా, నువ్వు చెప్పిన రోల్ మరియు రెజ్యూమేతో జాబ్ అప్లికేషన్ ఏజెంట్ స్టార్ట్ చేస్తున్నాను.")
        extract_prompt = f"""Extract the target job role and resume filename keyword from this command: "{telugu_command}".
Return ONLY valid JSON: {{"role": "extracted role or SOC Analyst", "resume": "resume keyword or empty string"}}."""
        r = client.models.generate_content(
            model="gemini-flash-lite-latest",
            contents=extract_prompt,
            config={"response_mime_type": "application/json"}
        )
        info = json.loads(r.text)
        role = info.get("role", "SOC Analyst").replace('"', '').replace("'", "")
        resume = info.get("resume", "").replace('"', '').replace("'", "")
        api_key = os.environ.get("GEMINI_API_KEY", "")

        py_bin = "/Users/yerramreddytarunkumarreddy/HeyMava/venv/bin/python"
        agent_script = "/Users/yerramreddytarunkumarreddy/JobAgent/apply_agent.py"
        shell_cmd = f"export GEMINI_API_KEY='{api_key}' && '{py_bin}' '{agent_script}' --role '{role}'"
        if resume:
            shell_cmd += f" --resume '{resume}'"
        shell_cmd += " --auto"

        osa_script = f'''tell application "Terminal"
    activate
    do script "{shell_cmd}"
end tell'''
        subprocess.Popen(["osascript", "-e", osa_script])
        return

    # 3. Vision Click
    if any(k in cmd_lower for k in ["క్లిక్", "నొక్కు", "సెలెక్ట్", "click", "press", "select"]):
        subprocess.Popen(["afplay", "/System/Library/Sounds/Tink.aiff"])
        subprocess.run([
            "/Users/yerramreddytarunkumarreddy/HeyMava/venv/bin/python",
            "/Users/yerramreddytarunkumarreddy/HeyMava/vision_click.py",
            telugu_command
        ])
        return

    # 4. Ask Gemini for Action / YouTube / System Command
    subprocess.Popen(["afplay", "/System/Library/Sounds/Tink.aiff"])
    response = chat_session.send_message(telugu_command)
    reply_raw = response.text.strip()

    if reply_raw.startswith("PLAY_YOUTUBE:"):
        query = reply_raw.replace("PLAY_YOUTUBE:", "", 1).strip()
        print(f"Playing YouTube: {query}")
        play_top_youtube_video(query)
        speak_telugu(f"యూట్యూబ్‌లో {query} వీడియో ప్లే చేస్తున్నాను మావా.")
    elif reply_raw.startswith("MEDIA_KEY:"):
        action = reply_raw.replace("MEDIA_KEY:", "", 1).strip().lower()
        if any(w in telugu_command.lower() for w in ["ప్లే", "play", "start", "resume"]):
            action = "play"
        print(f"Media action: {action}")
        handle_media_key(action)
        speak_telugu("సరే మావా.")
    elif reply_raw.startswith("CMD:"):
        action = reply_raw.replace("CMD:", "", 1).strip()
        print(f"Executing: {action}")
        try:
            subprocess.run(action, shell=True, check=True)
            speak_telugu("పని పూర్తయింది మావా.")
        except Exception as e:
            print(f"Error: {e}")
            speak_telugu("క్షమించు మావా, ఆ పని చేయడంలో చిన్న సమస్య వచ్చింది.")
    else:
        clean_reply = reply_raw.replace("ECHO_REPLY:", "", 1).strip()
        speak_telugu(clean_reply)

def listen_loop():
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.pause_threshold = 1.0
    recognizer.dynamic_energy_threshold = True

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.8)
        speak_telugu("నేను సిద్ధంగా ఉన్నాను మావా.")
        active_until = 0

        while True:
            try:
                is_awake = time.time() < active_until
                print("Listening (Active)..." if is_awake else "Listening for హే మావా...")
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=15)
                text = recognizer.recognize_google(audio, language="te-IN").lower()
                print(f"Heard: {text}")

                if any(p in text for p in ["ఆక్టివ్", "యాక్టివ్", "లిసనింగ్", "సరే మా", "నువ్వు చెప్పిన రోల్", "సిద్ధంగా ఉన్నాను", "పని పూర్తయింది"]):
                    continue

                has_wake = any(wake in text for wake in WAKE_WORDS)
                if True:
                    active_until = time.time() + 45
                    is_system_sleep = any(w in text for w in ["సిస్టం", "system", "లాప్", "laptop", "mac", "మోడ్", "mode"])
                    if any(s in text for s in ["బై మావా", "స్లీప్", "నిద్రపో", "సైలెంట్", "sleep", "silent"]) and not is_system_sleep:
                        active_until = 0
                        speak_telugu("సరే మావా, మళ్ళీ పిలిచినప్పుడు వస్తాను.")
                        continue

                    command = text
                    for wake in WAKE_WORDS:
                        command = command.replace(wake, "").strip()

                    if not command:
                        speak_telugu("చెప్పు మావా, ఏం చేయాలి?")
                        audio_cmd = recognizer.listen(source, timeout=6, phrase_time_limit=12)
                        command = recognizer.recognize_google(audio_cmd, language="te-IN")
                        print(f"Command: {command}")
                        active_until = time.time() + 45

                    execute_mac_command(command)
                    active_until = time.time() + 45

            except (sr.WaitTimeoutError, sr.UnknownValueError):
                pass
            except sr.RequestError:
                speak_telugu("ఇంటర్నెట్ కనెక్షన్ చెక్ చెయ్ మావా.")
                time.sleep(5)
            except Exception as e:
                print(f"Loop error: {e}")

if __name__ == "__main__":
    listen_loop()
