import threading
import time
import psutil
import sqlite3
import sys
from datetime import datetime

# Inject Phase 5 (Which carries Phase 4 tools, Phase 3 Logic, and Phase 2 Contexts!)
try:
    from friday_phase5 import FridayOSMasterBrain
except ImportError:
    print("❌ CRITICAL: Could not resolve prior Friday builds. Missing friday_phase5.py")
    sys.exit(1)

# Audio Interface
try:
    import pyttsx3
    voice_engine = pyttsx3.init()
except ImportError:
    voice_engine = None

# ==========================================
# --- BACKGROUND AUTONOMY DAEMON CORE
# ==========================================
class AutonomousCore:
    def __init__(self, agent_brain):
        self.brain = agent_brain
        
        # State variables
        self.is_autonomous = False
        self.monitor_thread = None
        self.last_action_time = time.time()
        
        # ⚠️ CRITICAL SAFETY MUTEX: Prevents manual mic voice commands 
        # from colliding with background autonomous LLM logic simultaneously.
        self.system_lock = threading.Lock() 

    def _speak(self, text):
        if voice_engine:
            try:
                voice_engine.say(text)
                voice_engine.runAndWait()
            except Exception:
                pass

    def start(self):
        if self.is_autonomous: 
            return
        self.is_autonomous = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        print("\n🟢 [AUTONOMY] Background Multi-Threading Monitor ACTIVATED.")
        self._speak("Autonomous routine engaged. Running completely independent of manual commands.")
        
    def stop(self):
        self.is_autonomous = False
        print("\n⏸️ [AUTONOMY] Background Multi-Threading Monitor PAUSED.")
        self._speak("Autonomous awareness paused. Standing by for manual input.")
        
    def toggle(self, state: bool):
        if state: self.start()
        else: self.stop()

    def _evaluate_system_health(self) -> str:
        """Physical hardware queries to determine OS safety/stress."""
        cpu = psutil.cpu_percent(interval=1)
        ram_percent = psutil.virtual_memory().percent
        battery = psutil.sensors_battery()
        
        critical_issues = []
        
        if cpu > 85.0:
            critical_issues.append(f"CPU load massively spiked at {cpu}%")
        if ram_percent > 90.0:
            critical_issues.append(f"RAM memory critically drained at {ram_percent}%")
        if battery and battery.percent < 15 and not battery.power_plugged:
            critical_issues.append(f"Battery critically low at {battery.percent}%")
            
        return " | ".join(critical_issues)

    def _monitor_loop(self):
        """Infinite invisible thread monitoring metrics entirely passively."""
        while True:
            if not self.is_autonomous:
                time.sleep(2)
                continue
                
            try:
                # Tick-rate: Poll hardware exactly every 10 seconds without blocking main OS
                time.sleep(10)
                if not self.is_autonomous: continue
                
                # A 120-second minimum Cooldown protects your computer from LLM infinite loop spams
                if time.time() - self.last_action_time > 120: 
                    
                    health_status = self._evaluate_system_health()
                    
                    if health_status:
                        print(f"\n[⚠️ AUTONOMOUS TRIGGER LOGIC ENGAGED] {health_status}")
                        self._speak("Sir, I have detected a system anomaly. Initiating proactive logic flow analysis.")
                        self.last_action_time = time.time()
                        
                        # Generate Fake Manual Override Context directly for the brain
                        proactive_mission = {
                            "user_intent": f"AUTONOMOUS COMMAND (DO NOT IGNORE): {health_status}. Quickly investigate, report the metrics to the user, and physically shut down heavily draining applications if permissible.",
                            "voice_text": "",
                            "gesture": "none"
                        }
                        
                        # Wait until the User's manual requests are finished before interceding
                        with self.system_lock:
                            final_result = self.brain.execute_react_mission(proactive_mission)
                            
                        print("\n[AUTONOMY RESOLUTION LOG]:", final_result)
                        self._speak(final_result)
                        
            except Exception as e:
                print(f"[AUTONOMY DAEMON FATAL ERROR] {e}")


# ==========================================
# --- APEX TIER SYSTEM (Combines all 6 Phases)
# ==========================================
class FridayApexSystem:
    def __init__(self):
        print("""
        ==================================================
           FRIDAY OS Phase 6 : ULTIMATE AUTONOMY
        ==================================================
        [INFO] Threading combined Vision arrays, 
               PyAudio Nodes, ReAct Execution, 
               RL Feedback loops, and Always-On Monitoring
        ==================================================
        """)
        self.brain = FridayOSMasterBrain()
        self.autonomy = AutonomousCore(self.brain)

    def route_manual_event(self, context_dict: dict):
        text_lower = context_dict.get("voice_text", "").lower()
        
        # 1. Intercept Audio NLP Toggles before LLM deployment
        if "go autonomous" in text_lower or "enable autonomy" in text_lower:
            self.autonomy.toggle(True)
            return
            
        elif "pause" in text_lower or "disable autonomy" in text_lower:
            self.autonomy.toggle(False)
            return

        # 2. Standard Manual Invocation (Mic/Camera)
        with self.autonomy.system_lock:
            final_res = self.brain.execute_react_mission(context_dict)
            
        # 3. Verbal / Graphical Reply Handlers
        print("\n" + "="*50)
        print("🔊 FRIDAY OUTPUT MODULE:")
        print("="*50)
        print(final_res)
        print("="*50)
        
        if voice_engine:
            voice_engine.say(final_res)
            voice_engine.runAndWait()


# ==========================================
# --- MOCK SIMULATOR EXECUTION
# ==========================================
if __name__ == "__main__":
    system = FridayApexSystem()
    
    # 1. Enable System explicitly via Voice hook
    print("\n[MOCK] Engaging Autonomous Background State...")
    system.route_manual_event({
        "user_intent": "Enable background monitor operations globally.",
        "voice_text": "Friday go autonomous",
        "gesture": "none"
    })
    
    print("\n*System loop deployed successfully. Main Thread open and listening.*")
    print("*Press Ctrl+C at any time to permanently kill the Friday OS host.*")

    try:
        while True:
            # Main thread loops, representing infinite Mic/Camera streams from Phase 1.
            # It operates natively, entirely untethered from the monitor_loop threading.
            time.sleep(1) 
    except KeyboardInterrupt:
        print("\n🔌 [SHUTDOWN SEQUENCE] Friday Apex Disentangling Threads and Disengaging...")
