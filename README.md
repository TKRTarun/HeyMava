Technical Documentation & Deployment Reference

HeyMava (“హే మావా”) Voice Assistant
Hands-Free Telugu & English macOS Assistant — Architecture, Setup & GitHub Workflow

1. Project Overview
HeyMava is a Python-based, hands-free desktop voice assistant engineered for macOS. It continuously monitors microphone input in the background for the Telugu wake phrase “హే మావా” (Hey Mava), interprets conversational Telugu and English commands via the Google Gemini API, automates macOS desktop interactions, and launches requested YouTube videos in Mozilla Firefox with natural Telugu voice feedback.

2. Repository Structure & Components
File / Directory	Role	Description
mava.py	Core Engine	Runs the continuous wake-word listening loop, processes speech recognition, invokes Gemini intent parsing, and triggers YouTube playback.
vision_click.py	GUI & Vision Module	Handles macOS desktop automation, screen coordinate detection, and automated UI interactions.
requirements.txt	Dependencies	Lists pinned Python libraries (such as SpeechRecognition, PyAudio, and google-genai) for reproducible installation.
README.md	Documentation	Repository landing documentation detailing features, prerequisites, installation steps, and usage instructions.
.gitignore	Git Exclusions	Prevents local virtual environments (venv/), log files (*.log), cache folders (__pycache__/), and .env secrets from being uploaded.
3. System Prerequisites
Operating System: macOS (Apple Silicon or Intel) with Microphone, Accessibility, and Screen Recording permissions granted to Terminal.
Runtime & Tools: Python 3.9+, Homebrew package manager (for portaudio), and Mozilla Firefox.
Credentials: A valid Google Gemini API key stored securely as the GEMINI_API_KEY environment variable (never hardcoded in source files).
HeyMava (“హే మావా”) — Project Documentation & Setup Guide
Page 1 of 2
4. Local Installation & Execution
Run the following commands in macOS Terminal to clone the repository, configure the virtual environment, install dependencies, and start the assistant:

git clone https://github.com/TKRTarun/HeyMava.git
cd HeyMava
brew install portaudio
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your_gemini_api_key_here"
python mava.py
Once the console displays Listening for హే మావా..., speak the wake phrase followed by your command (for example, “యూట్యూబ్‌లో బెంచ్ సేల్స్ వీడియో ప్లే చెయ్”).

5. GitHub Repository & Deployment Reference
Attribute	Configuration Details
Author	Yerramreddygari Tarun Kumar Reddy (TKR)
GitHub Repository	https://github.com/TKRTarun/HeyMava.git (Branch: main)
Local Project Path	~/HeyMava (/Users/yerramreddytarunkumarreddy/HeyMava)
Desktop Launcher	~/Desktop/Start_HeyMava.command (executable shell script for one-click startup)
Daily Git Update Workflow
Whenever changes are made to mava.py or vision_click.py, push updates to GitHub using:

cd ~/HeyMava
git add .
git commit -m "Update voice assistant features"
git push
One-Click macOS Desktop Launcher Setup
To launch HeyMava without manually opening Terminal and activating venv each session, generate an executable .command launcher on the Desktop:

printf '#!/bin/bash\ncd ~/HeyMava\nsource venv/bin/activate\npython mava.py\n' > ~/Desktop/Start_HeyMava.command
chmod +x ~/Desktop/Start_HeyMava.command
Security Note: Always verify that no API keys appear in tracked Python files (grep -n "AIza" *.py) before committing changes to a public GitHub repository, and authenticate terminal pushes with a GitHub Personal Access Token (repo scope).
HeyMava (“హే మావా”) — Project Documentation & Setup Guide
