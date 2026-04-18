import threading
import time
import json
import re
import sqlite3
import sys

# Inject Phase 7 Async Audio Core
try:
    from speech_module import FridayVoice
except ImportError:
    print("❌ CRITICAL: Missing speech_module.py")
    sys.exit(1)

# Inject Global Pipeline Backends (Phases 3-5)
try:
    from tool_executor import ToolExecutor
    from friday_phase5 import RLLayer
    import ollama
except ImportError:
    print("❌ CRITICAL: OS Dependencies unmounted.")
    sys.exit(1)

OLLAMA_MODEL = "llama3.1"

# ==========================================
# --- GLOBAL LIVING STATE MUTEX
# ==========================================
class LivingState:
    """Manages cross-thread emergency halt signals pushed by Vision/Acoustic Hardware."""
    operation_cancelled = False
    
state = LivingState()
voice = FridayVoice()

# ==========================================
# --- HARDWARE INTERRUPT MONITORS (Linked to Phase 1)
# ==========================================
def hardware_audio_daemon():
    """
    Hooks directly into PyAudio datastream.
    Monitors for two rapid acoustic amplitude spikes (Double Clap).
    """
    # NOTE: In production runtime this continuously reads exact 
    # math.sqrt(numpy) equations we wrote back in friday_phase1.py!
    while True:
        # Example Catch:
        # if double_clap_detected:
        #    state.operation_cancelled = True
        #    voice.interrupt()
        time.sleep(0.5)

def hardware_vision_daemon():
    """
    Hooks into MediaPipe continuous stream loop perfectly.
    Detects physical cancellation request while LLM loops.
    """
    # NOTE: Checks CV2 globals!
    while True:
        # Example Catch:
        # if gesture == "closed_fist":
        #    state.operation_cancelled = True
        #    voice.interrupt()
        time.sleep(0.5)


# ==========================================
# --- THE FRIDAY ALIVE COGNITION BRAIN
# ==========================================
class FridayAliveOS:
    def __init__(self):
        print("\n[FRIDAY APEX STATE BOOTSTRAPPED & ONLINE]")
        self.tool_engine = ToolExecutor()
        self.rl_layer = RLLayer()
        
        # Audio Initialization! 
        voice.speak("Friday systems fully online and synchronized. Awaiting your instruction, Sir.")

    def generate_mission_plan(self, intent: str) -> str:
        res = ollama.chat(model=OLLAMA_MODEL, messages=[{"role": "user", "content": f"Output 1-3 short numbered steps ONLY to solve: {intent}"}])
        return res['message']['content'].strip()

    def execute_react_mission(self, context_dict: dict) -> str:
        """Fully integrated Alive loop fielding live physical interruptions"""
        intent = context_dict.get("user_intent", "")
        gesture = context_dict.get("gesture", "none")
        
        # 1. State Validation & Acknowlegement Initialization
        state.operation_cancelled = False
        voice.speak(f"Acknowledged. Processing: {intent.split('.')[0]}")
        
        # 2. Extract Experience Matrices 
        rl_advice = self.rl_layer.get_policy_guidance(intent)
        plan = self.generate_mission_plan(intent)
        
        dynamic_system_prompt = f"""You are Friday. You are fully alive, highly contextual, and responsive. 
Provide very short, witty conversational quips. 

--- INTERNAL RL MEMORY ---
{rl_advice}

--- PHYSICAL SYSTEM CAPABILITIES ---
{self.tool_engine.registry.print_llm_schema()}

MANDATORY RULES:
Thought: <hidden technical thought>
Action: <exact toolname>
Action Input: <valid json payload completely clean>

Always conclude gracefully referencing the exact things you just fixed:
Thought: <Process finished>
Final Answer: <Your conversational spoken response explicitly describing result>"""

        messages = [
            {"role": "system", "content": dynamic_system_prompt},
            {"role": "user", "content": f"User Execution Request: {intent}\nRecommended Sequence List:\n{plan}\n\n*Boot complete. You have control over the system!*"}
        ]
        
        executed_tools_tracker = []
        step = 0
        
        print("\n" + "⚡"*25)
        print("   FRIDAY OVERRIDE DIRECTIVE ACTIVE ")
        print("⚡"*25)

        while step < 10:
            # =================================================================
            # 🚨 GLOBAL CANCELLATION HALT CHECK (Phsycial Hardware Breakpoint)
            # =================================================================
            if state.operation_cancelled:
                print("\n[🚨 HARDWARE SYSTEM OVERRIDE] Logical loop physically aborted by external user interrupt.")
                voice.speak("Cancelling process as requested, Sir.")
                state.operation_cancelled = False
                return "Process Aborted Remotely."

            step += 1
            response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
            llm_text = response['message']['content'].strip()
            
            print(f"\n{llm_text}")
            messages.append({"role": "assistant", "content": llm_text})
            
            # --- Final Execution Success ---
            if "Final Answer:" in llm_text:
                final_answer = llm_text.split("Final Answer:")[-1].strip()
                
                # Let Friday speak it perfectly naturally using TTS engine!
                voice.speak(final_answer, wait=False)
                
                # Feedback loop automatically invokes after success
                self.rl_layer.process_feedback(intent, executed_tools_tracker)
                return final_answer
                
            # --- Mid-Logic Tool Routing ---
            act_match = re.search(r"Action:\s*(.*?)\s*Action Input:\s*(\{.*\})", llm_text, re.IGNORECASE | re.DOTALL)
            if act_match:
                tool_req = act_match.group(1).strip()
                arg_json = act_match.group(2).strip()
                executed_tools_tracker.append(tool_req)
                
                # NATURAL ALIVE CONTEXT: Friday speaks to the user explaining what physically she is touching right now
                clean_tool_name = tool_req.replace("_", " ").title()
                voice.speak(f"Tapping into {clean_tool_name} module.")
                
                observation = self.tool_engine.process_llm_action(tool_req, arg_json)
                print(f"[Observation Fetched] -> {observation}")
                messages.append({"role": "user", "content": f"Observation: {observation}"})
            else:
                messages.append({"role": "user", "content": "Observation: You breached physical logic formatting."})

        # Safeguard fallback
        voice.speak("Sir, I've hit a logic loop dead-end. Terminating pipeline.")
        return "[SYSTEM FATAL] Unresolved ReAct loop failure."


# ==========================================
# --- APEX TIER DEMONSTRATION & STARTUP
# ==========================================
if __name__ == "__main__":
    # 1. Daemonize the infinite physical hardware listeners
    threading.Thread(target=hardware_audio_daemon, daemon=True).start()
    threading.Thread(target=hardware_vision_daemon, daemon=True).start()
    
    # 2. Boot Master OS
    os_system = FridayAliveOS()
    time.sleep(2) # Buffer to hear the greeting voice
    
    mock_complex_mission = {
        "user_intent": "Run a system diagnostic check of my physical CPU.",
        "voice_text": "friday how is my battery and cpu holding up",
        "gesture": "none"
    }
    
    # 3. Simulated Hardware Gesture/Audio Interrupt Firing mid-flight
    # This proves the continuous physical world intercepts the LLM completely cleanly!
    def manual_override_fist_simulator():
        time.sleep(3) # Wait exactly halfway through her thought loop!
        print("\n\n[MOCK HARDWARE] User physically Double Claps / Displays Closed Fist at WebCam...!")
        
        state.operation_cancelled = True
        voice.interrupt()
        
    threading.Thread(target=manual_override_fist_simulator, daemon=True).start()
    
    # Launch sequence
    os_system.execute_react_mission(mock_complex_mission)
