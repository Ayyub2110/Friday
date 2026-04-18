import cv2
import mediapipe as mp
import numpy as np
import pyaudio
import threading
import time
import json
import collections
from datetime import datetime
from faster_whisper import WhisperModel

# ==========================================
# --- CONFIGURATION (Adjust as needed) ---
# ==========================================

# Amplitude thresholds for triggering
CLAP_THRESHOLD = 3000      # RMS amplitude for a sharp spike (like a clap)
SPEECH_THRESHOLD = 800     # RMS amplitude for sustained voice

RECORD_SECONDS = 8         # Duration to record after a trigger
RATE = 16000               # Whisper expects 16kHz audio
CHUNK = 1024               # Mic buffer chunk size
FORMAT = pyaudio.paInt16
CHANNELS = 1
WHISPER_MODEL_SIZE = "base" # Models: "tiny", "base", "small". Base is great for CPU.

# ==========================================
# --- GLOBAL STATE (Thread Communication)
# ==========================================

global_state = {
    "latest_gesture": "none",
    "is_recording": False,
    "last_trigger_time": 0
}
state_lock = threading.Lock()

# ==========================================
# --- VISION & GESTURE SYSTEM (Thread 1) --
# ==========================================

def recognize_gesture(hand_landmarks):
    """
    Classifies a hand gesture using MediaPipe landmarks.
    Does not use heavy ML models; relies entirely on 3D spatial points relative to hand joints.
    """
    lm = hand_landmarks.landmark
    fingers_open = []
    
    # 1. THUMB LOGIC: It moves on the X axis more than Y.
    # We compare tip (4) distance from center palm to base joint (3).
    is_left_hand = lm[5].x > lm[17].x # Simple heuristic based on index vs pinky base layout
    if is_left_hand:
        thumb_open = lm[4].x < lm[3].x
    else:
        thumb_open = lm[4].x > lm[3].x
    fingers_open.append(thumb_open)
    
    # 2. FOUR FINGERS LOGIC: Open if the tip (y axis) is above the middle joint (pip)
    # MediaPipe Origin (0,0) is top-left, so "above" means lower Y value coordinate.
    for tip, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]:
        fingers_open.append(lm[tip].y < lm[pip].y)
        
    # 3. GESTURE MATCHING
    if fingers_open == [True, True, True, True, True] or fingers_open == [False, True, True, True, True]:
        return "open_palm"
    elif fingers_open == [False, False, False, False, False]:
        return "closed_fist"
    elif fingers_open == [False, True, False, False, False] or fingers_open == [True, True, False, False, False]:
        return "pointing"
    elif fingers_open == [False, True, True, False, False] or fingers_open == [True, True, True, False, False]:
        return "peace"
    elif fingers_open[1:] == [False, False, False, False]:
        # Only thumb is extended; determine if up or down
        if lm[4].y < lm[5].y:  # Thumb tip is "above" index knuckle
            return "thumb_up"
        elif lm[4].y > lm[0].y:  # Thumb tip is "below" wrist
            return "thumb_down"
        
    return "unknown"

def camera_thread():
    """
    Constantly captures webcam feed, processes hands via MediaPipe,
    calculates the simple bounding box limits, and identifies current gestures.
    Runs persistently entirely on the CPU utilizing little overhead.
    """
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    
    cap = cv2.VideoCapture(0)
    
    with mp_hands.Hands(
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
        max_num_hands=1) as hands:
        
        while cap.isOpened():
            success, image = cap.read()
            if not success:
                time.sleep(0.1)
                continue

            # Mirror the view for a "selfie" presentation
            image = cv2.flip(image, 1)
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Forward pass: extract coordinates
            results = hands.process(rgb_image)
            gesture = "none"
            
            # Extrapolate gesture if landmarks detected
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    gesture = recognize_gesture(hand_landmarks)
            
            # Sync context safely among threads
            with state_lock:
                global_state["latest_gesture"] = gesture
                is_recording_now = global_state["is_recording"]
                
            # -- UI OVERLAYS --
            # Visual queue indicating system is currently "Recording" user voice
            rec_color = (0, 0, 255) if is_recording_now else (0, 255, 0)
            cv2.putText(image, f"Status: {'RECORDING' if is_recording_now else 'LISTENING'}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, rec_color, 2)
            cv2.putText(image, f"Current Gesture: {gesture}", (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            cv2.imshow('Friday OS - Vision Array', image)
            
            # Safe Exit Loop
            if cv2.waitKey(5) & 0xFF == 27: # ASCII `Esc`
                break
                
    cap.release()
    cv2.destroyAllWindows()


# ==========================================
# --- AUDIO & NATURAL LANGUAGE (Thread 2) --
# ==========================================

def process_audio_buffer(model, stream, trigger_source):
    """
    Triggered by either Clap or the Voice Buffer.
    Records 8 seconds block of command string + identifies concurrent visual inputs 
    and packages them as requested local AI output schema.
    """
    with state_lock:
        global_state["is_recording"] = True
        current_gesture = global_state["latest_gesture"]
        
    print(f"\n[TRIGGERED - Src: {trigger_source}] Starting {RECORD_SECONDS}s recording...")
    frames = []
    
    # Capture sequential frames corresponding to recording duration
    num_chunks = int(RATE / CHUNK * RECORD_SECONDS)
    for _ in range(num_chunks):
        try:
            data = stream.read(CHUNK, exception_on_overflow=False)
            frames.append(data)
        except Exception:
            pass

    with state_lock:
        global_state["is_recording"] = False
        
    print("[PROCESSING] Handing array to faster-whisper locally...")
    
    # Restructure bytes into a contiguous numpy array scaled between -1 and 1
    audio_bytes = b''.join(frames)
    audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    
    # Run the optimized whisper transformer implementation (CPU execution)
    segments, _ = model.transcribe(audio_np, beam_size=5, language="en")
    transcribed_text = " ".join([seg.text for seg in segments]).strip()
    
    # -- WAKE WORD FALLBACK LOGIC --
    # If the mic woke up purely due to talking (not a clap), we only respect it
    # if the sentence actually begins with, or holds, "Friday".
    if trigger_source == "voice_fallback":
        if "friday" not in transcribed_text.lower():
            print(f"[REJECTED] 'Friday' wake-word missing in sequence: '{transcribed_text}'")
            return
            
    # Success Block: System verified a command sequence
    output_schema = {
        "clap_detected": trigger_source == "clap",
        "voice_text": transcribed_text,
        "gesture": current_gesture,
        "timestamp": datetime.now().isoformat()
    }
    
    print("\n" + "="*40)
    print("        🤖 FRIDAY OS EVENT ")
    print("="*40)
    print(json.dumps(output_schema, indent=2))
    print("="*40 + "\n")
    print("[READY] Waiting for next sound spike...")


def audio_thread():
    """
    Initializes underlying mic hooks using PyAudio and listens to sequential buffered outputs.
    Traces audio Root Mean Square representations to track instantaneous "spikes" acting as hardware flags.
    """
    print(f"[INIT] Allocating Whisper Model ({WHISPER_MODEL_SIZE})... Allow up to ~15s")
    model = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
    
    p = pyaudio.PyAudio()
    stream = p.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)
    
    print("\n[✔] MICROPHONE ONLINE. Constant Monitoring Active.")
    print(f" -> Instant Trigger: Clap sequence (Amplitudial RMS > {CLAP_THRESHOLD})")
    print(f" -> Wake-Word Trigger: Speak \"Friday\" loudly over ambient (RMS > {SPEECH_THRESHOLD})")
    
    # Utilizing an un-bounded deque limits trailing state calculations
    ring_buffer = collections.deque(maxlen=8) 
    
    while True:
        with state_lock:
            # Prevents microphone collision reading chunks when process_audio handles stream recording
            if global_state["is_recording"]:
                time.sleep(0.1) 
                continue
                
        try:
            data = stream.read(CHUNK, exception_on_overflow=False)
            audio_data = np.frombuffer(data, dtype=np.int16)
            
            # Find the Root Mean Square to measure volume dynamics locally
            rms = np.sqrt(np.mean(np.square(audio_data.astype(np.float32))))
            ring_buffer.append(rms)
            
            current_time = time.time()
            
            # --- 1: CLAP TRIGGER (Sharp amplitude curve) ---
            if rms > CLAP_THRESHOLD:
                # Anti-Double Bounce Check
                with state_lock:
                    if current_time - global_state["last_trigger_time"] > (RECORD_SECONDS + 2):
                        global_state["last_trigger_time"] = current_time
                        process_audio_buffer(model, stream, trigger_source="clap")
                        ring_buffer.clear()
            
            # --- 2: WAKE WORD TRIGGER (Gentle sustained amplitude curve) ---
            elif len(ring_buffer) == ring_buffer.maxlen:
                avg_rms = sum(ring_buffer) / len(ring_buffer)
                if avg_rms > SPEECH_THRESHOLD:
                    with state_lock:
                        if current_time - global_state["last_trigger_time"] > (RECORD_SECONDS + 2):
                            global_state["last_trigger_time"] = current_time
                            process_audio_buffer(model, stream, trigger_source="voice_fallback")
                            ring_buffer.clear()
                            
        except Exception as e:
            continue

# ==========================================
# --- ROOT LAUNCH MANAGER 
# ==========================================

def main():
    print("""
    ==============================
       FRIDAY OS : PHASE 1 CORE   
    ==============================
    """)
    
    # Daemonized threading ensures safe environment closure if Main breaks
    t_vid = threading.Thread(target=camera_thread, daemon=True)
    t_aud = threading.Thread(target=audio_thread, daemon=True)
    
    t_vid.start()
    t_aud.start()
    
    try:
        # Keeps initial root thread isolated while processes distribute natively
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Exiting Friday OS safely...")

if __name__ == "__main__":
    main()
