import os, sys, json, subprocess, time
import pyautogui
from PIL import Image
from google import genai
from google.genai import types

pyautogui.FAILSAFE = False
target = " ".join(sys.argv[1:]).strip()
if not target:
    sys.exit(0)

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise SystemExit("GEMINI_API_KEY is required. Set it in the environment before running vision_click.py.")

# 1. Capture screen silently
img_path = "/tmp/mava_screen.png"
subprocess.run(["screencapture", "-x", img_path], check=True)
img = Image.open(img_path)

# 2. Ask Gemini Vision with bounding box for higher accuracy
client = genai.Client(api_key=api_key)
prompt = f"""You are controlling a macOS cursor. The user gave this voice instruction (in Telugu or English): "{target}".
Look at the screenshot and find the exact clickable UI element, YouTube video title/thumbnail, link, input box, or button the user wants to click.
Return ONLY valid JSON:
{{"found": true, "element_name": "short name", "box_2d": [ymin, xmin, ymax, xmax]}}
where box_2d values are normalized 0 to 1000. If nothing matches, return {{"found": false}}."""

resp = client.models.generate_content(
    model="gemini-flash-lite-latest",
    contents=[img, prompt],
    config=types.GenerateContentConfig(response_mime_type="application/json")
)

print("Vision response:", resp.text)
data = json.loads(resp.text)

if data.get("found") and "box_2d" in data:
    ymin, xmin, ymax, xmax = data["box_2d"]
    center_x = (xmin + xmax) / 2.0
    center_y = (ymin + ymax) / 2.0

    screen_w, screen_h = pyautogui.size()
    real_x = int((center_x / 1000.0) * screen_w)
    real_y = int((center_y / 1000.0) * screen_h)

    pyautogui.moveTo(real_x, real_y, duration=0.3)
    time.sleep(0.1)
    pyautogui.click(real_x, real_y)
    print(f"Clicked '{data.get('element_name')}' at ({real_x}, {real_y})")
else:
    print("Element not found on screen.")
