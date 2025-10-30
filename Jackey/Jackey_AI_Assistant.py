from click import command
import speech_recognition as sr
import pyttsx3
import os
import subprocess
import webbrowser
import datetime
import requests
import google.generativeai as genai
import time
import json
from dotenv import load_dotenv
import logging
import struct
import threading
import pvporcupine
import sounddevice as sd

#import time
# time.sleep(1)


# -------------------- LOGGING --------------------
logging.basicConfig(filename='jackey.log', level=logging.INFO)
logging.info("Jackey started successfully.")

load_dotenv()

# -------------------- CONFIG --------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)

MEMORY_FILE = "jackey_memory.json"
MAX_HISTORY = 200  # recent conversation limit

conversation_active = False  # Flag to track if in conversation mode
silent_mode = False  # stays quiet until wake word is spoken again


# -------------------- MEMORY SYSTEM --------------------
def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r") as f:
                return json.load(f)
        except:
            return {"tasks": [], "history": []}
    return {"tasks": [], "history": []}

def save_memory(memory):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=4)

def remember_task(memory, task):
    memory["tasks"].append(task)
    save_memory(memory)
    speak(f"Got it Brother, I’ll remember that you asked me to {task}.")

def list_tasks(memory):
    if not memory["tasks"]:
        speak("You don't have any tasks right now.")
    else:
        speak("Here are your tasks:")
        for i, t in enumerate(memory["tasks"], 1):
            speak(f"{i}. {t}")

def clear_tasks(memory):
    memory["tasks"].clear()
    save_memory(memory)
    speak("All your tasks have been cleared, Brother.")

def remember_conversation(memory, user_input, response):
    memory["history"].append({"user": user_input, "jackey": response})
    if len(memory["history"]) > MAX_HISTORY:
        memory["history"].pop(0)
    save_memory(memory)

def forget_all(memory):
    memory["tasks"] = []
    memory["history"] = []
    save_memory(memory)
    speak("Memory cleared, Brother. I forgot everything we discussed.")

# -------------------- TTS FUNCTION --------------------
def speak(text):
    print(f"JACKEY: {text}")
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        male_voice = None
        preferred_names = ["david", "mark", "guy", "male"]
        for v in voices:
            if any(name in v.name.lower() for name in preferred_names):
                male_voice = v.id
                break
        if male_voice:
            engine.setProperty('voice', male_voice)
        engine.setProperty('rate', 190)
        engine.setProperty('volume', 1.0)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print(f"(Voice Error): {e}")

def stop_speaking_now():
    try:
        engine = pyttsx3.init()
        engine.stop()
    except:
        pass

# -------------------- LISTEN FUNCTION --------------------
def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎤 Listening...")
        r.adjust_for_ambient_noise(source, duration=0.5)
        audio = r.listen(source)
    try:
        query = r.recognize_google(audio).lower()
        print(f"YOU: {query}")
        return query
    except sr.UnknownValueError:
        speak("Sorry, I didn't catch that.")
        return ""
    except sr.RequestError:
        speak("Speech recognition service is unavailable.")
        return ""

# -------------------- GEMINI --------------------
def ask_gemini(prompt, memory=None):
    if not prompt.strip():
        return "Please say something, Brother."
    try:
        context = ""
        if memory and memory["history"]:
            last = [f" {h['user']} Jackey: {h['jackey']}" for h in memory["history"][-3:]]
            context = "\n".join(last)
        model = genai.GenerativeModel("gemini-2.0-flash")
        response = model.generate_content(f"{context}\nUser: {prompt}")
        reply = response.text or "Sorry Brother, I didn’t get a proper response."
        reply = reply.replace("Jackey:", "").replace("JACKEY:", "").strip()
        return reply
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return "Sorry Brother, I couldn't reach the AI service right now."

# -------------------- UTILITIES --------------------
def get_time():
    return datetime.datetime.now().strftime("%I:%M %p")

def get_date():
    return datetime.datetime.now().strftime("%A, %d %B %Y")

def get_weather(city="London"):
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
        res = requests.get(url).json()
        if res.get("main"):
            temp = res["main"]["temp"]
            desc = res["weather"][0]["description"]
            return f"The temperature in {city} is {temp}°C with {desc}."
        else:
            return "I couldn't fetch the weather right now."
    except Exception:
        return "Sorry, something went wrong while checking the weather."

# -------------------- APP LAUNCHER --------------------
def open_app(app_name):
    global conversation_active
    try:
        speak(f"Opening {app_name}, Brother.")
        if "chrome" in app_name:
            os.startfile("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe")
        elif "vscode" in app_name or "code" in app_name:
            os.startfile("C:\\Users\\vamsi\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe")
        elif "notepad" in app_name:
            os.startfile("C:\\Windows\\System32\\notepad.exe")
        elif "calculator" in app_name:
            os.startfile("C:\\Windows\\System32\\calc.exe")
        elif "cmd" in app_name or "command prompt" in app_name:
            os.startfile("C:\\Windows\\System32\\cmd.exe")
        elif "youtube" in app_name:
            webbrowser.open("https://www.youtube.com")
        elif "gmail" in app_name or "email" in app_name:
            webbrowser.open("https://mail.google.com")
        elif "google" in app_name:
            webbrowser.open("https://www.google.com")
        elif "explorer" in app_name or "files" in app_name:
            subprocess.Popen("explorer")
        elif "settings" in app_name:
            os.startfile("ms-settings:")
        elif "linkedin" in app_name:
            webbrowser.open("https://www.linkedin.com/in/vamsi-kattera-ba75aa331/")
        elif "github" in app_name:
            webbrowser.open("https://github.com/Vamsi-Kattera")
        elif "instagram" in app_name:
            webbrowser.open("https://www.instagram.com")
        elif "spotify" in app_name:
            os.startfile("C:\\Users\\vamsi\\AppData\\Roaming\\Spotify\\Spotify.exe")
        elif "whatsapp" in app_name:
            os.startfile("C:\\Users\\vamsi\\AppData\\Local\\WhatsApp\\WhatsApp.exe")
        elif "telegram" in app_name:
            os.startfile("C:\\Users\\vamsi\\AppData\\Roaming\\Telegram Desktop\\Telegram.exe")
        else:
            speak("I don't know this application yet.")
        # After action, go back to sleep
        conversation_active = False
    except Exception:
        speak("Something went wrong while opening that.")
        conversation_active = False

# -------------------- WEB SEARCH --------------------
def search_web(query):
    global conversation_active
    speak(f"Searching for {query}")
    webbrowser.open(f"https://www.google.com/search?q={query}")
    conversation_active = False  # go back to sleep after action

# -------------------- WAKE WORD --------------------
def on_wake():
    global conversation_active, silent_mode
    stop_speaking_now()

    # If Jackey was previously quiet, this brings him back
    if silent_mode:
        silent_mode = False
        conversation_active = True
        speak("I'm back, Brother!")
    else:
        conversation_active = True
        speak("Yes Brother?")

    # Conversation loop
    while conversation_active:
        command = listen()
        if not command:
            continue

        # BASIC INFO
        if "time" in command:
            speak(f"The time is {get_time()}")

        elif "date" in command or "today" in command:
            speak(f"Today is {get_date()}")

        elif "weather" in command:
            speak("Which city?")
            city = listen()
            if city:
                speak(get_weather(city))

        elif "open" in command:
            open_app(command)
            break  # exit conversation after action

        elif "search" in command:
            query = command.replace("search", "").strip()
            search_web(query)
            break

        elif "remember" in command:
            task = command.replace("remember", "").strip()
            remember_task(memory, task)

        elif "my tasks" in command or "list tasks" in command:
            list_tasks(memory)

        elif "clear tasks" in command:
            clear_tasks(memory)

        elif "forget everything" in command or "clear memory" in command:
            forget_all(memory)

        elif "show memory" in command or "what did i tell you" in command:
            if memory["tasks"]:
                speak("You asked me to remember:")
                for t in memory["tasks"]:
                    speak(t)
            else:
                speak("You didn't tell me to remember anything yet.")
        
        elif "quiet" in command or "silence" in command or "be quiet" in command:
            speak("Okay Brother, I’ll stay quiet until you call me again.")
            conversation_active = False
            silent_mode = True
            break

        else:
            reply = ask_gemini(command, memory)
            speak(reply)
            remember_conversation(memory, command, reply)

# Load API key from environment
PICOVOICE_API_KEY = os.getenv("PICOVOICE_API_KEY")

if not PICOVOICE_API_KEY:
    raise ValueError("Picovoice API key not found! Please add it to your .env file.")

porcupine = pvporcupine.create(
    access_key=PICOVOICE_API_KEY,
    keyword_paths=["brother_jackey.ppn"]
)

def audio_callback(indata, frames, time_info, status):
    if status:
        print(status)
    pcm = (indata[:, 0] * 32768).astype('int16')  # convert float32 to int16
    if len(pcm) == porcupine.frame_length:
        result = porcupine.process(pcm)
        if result >= 0:
            on_wake()

def start_wake_word_listener():
    threading.Thread(
        target=lambda: sd.InputStream(
            callback=audio_callback,
            channels=1,
            samplerate=porcupine.sample_rate,
            blocksize=porcupine.frame_length  # <-- add this
        ).start(),
        daemon=True
    ).start()

# -------------------- MAIN --------------------
if __name__ == "__main__":
    #time.sleep(1)  # wait for system to stabilize
    memory = load_memory()
    speak("Hello Brother, I am Jackey. Say 'brother Jackey' to wake me up.")
    time.sleep(0.1)
    start_wake_word_listener()
    while True:
        time.sleep(1)
