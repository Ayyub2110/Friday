import re
import ollama
import psutil
import time
import threading

# Modules
from core.tools import ToolExecutor
from core.memory import CoreMemory
from core.sensory import FridaySenseEngine, state

class FridayAgenticBrain:
    def __init__(self, config, io_engine: FridaySenseEngine):
        self.config = config
        self.model = config.get("brain", {}).get("llm_model", "llama3.1")
        self.db = CoreMemory()
        self.io = io_engine
        self.tools = ToolExecutor(config)
        self.sys_lock = threading.Lock()
        
    def _parse_plan(self, intent):
        res = ollama.chat(model=self.model, messages=[{"role": "user", "content": f"Output short numbered steps ONLY. Objective: {intent}"}])
        return res['message']['content'].strip()

    def process_react_sequence(self, intent, gesture="none"):
        # 1. Thread Mutual Exclusion (Blocks Background checks while Manual request runs)
        with self.sys_lock:
            state.loop_cancel_signal = False
            self.io.voice_speak("Analyzing vector.")
            
            # Phase 2 Context 
            if gesture == "pointing" and "that" in intent.lower():
                intent = intent.replace("that", "the object being contextually pointed at")
            
            # Phase 5 Q-Table Advice
            q_table = self.db.get_rl_policy(intent)
            # Phase 3 Embedded RAM
            deep = "\n".join(self.db.retrieve_deep_memory(intent)) if self.db.retrieve_deep_memory(intent) else "None"
            
            plan = self._parse_plan(intent)
            
            sys_str = f"""You are FRIDAY. You are fully alive. Execute using exact ReAct loop formatting.
--- DEEP CONTEXT LOGS ---
{deep}
--- RL PREVIOUS LEARNINGS ---
{q_table}
--- PHYSICAL OS CAPABILITIES ---
{self.tools.registry.print_llm_schema()}

FORMAT:
Thought: <thinking string>
Action: <exact registered toolname>
Action Input: <json payload>

Finished execution explicitly:
Thought: <Process terminating>
Final Answer: <Spoken response describing exact result>"""

            msgs = [{"role": "system", "content": sys_prompt} for sys_prompt in [sys_str]]
            msgs.append({"role": "user", "content": f"Hardware Vision: Gesture '{gesture}'\nIntent: {intent}\n\nExecution Blueprint:\n{plan}"})
            
            tracker = []
            for _ in range(12):
                if state.loop_cancel_signal:
                    state.loop_cancel_signal = False
                    self.io.voice_speak("Loop successfully killed, sir.", block=True)
                    return "ABORTED"
                
                resp = ollama.chat(model=self.model, messages=msgs)['message']['content']
                msgs.append({"role": "assistant", "content": resp})
                
                if "Final Answer:" in resp:
                    final = resp.split("Final Answer:")[-1].strip()
                    self.io.voice_speak(final)
                    return final, tracker  # Return trace array to Friday Core for Phase 5 Reward loop!
                    
                act = re.search(r"Action:\s*(.*?)\s*Action Input:\s*(\{.*\})", resp, re.IGNORECASE | re.DOTALL)
                if act:
                    t_name, t_json = act.group(1).strip(), act.group(2).strip()
                    tracker.append(t_name)
                    
                    self.io.voice_speak(f"Invoking {t_name.replace('_', ' ')}.")
                    try:
                        obs = self.tools.process(t_name, t_json)
                    except Exception as e:
                        obs = str(e)
                    msgs.append({"role": "user", "content": f"Observation: {obs}"})

            return "Fatal Array Exceeded.", tracker

class AutonomousMonitor:
    def __init__(self, brain: FridayAgenticBrain):
        self.brain = brain
        self.cfg = brain.config.get("autonomy", {})
        
    def loop_daemon(self):
        last_action = time.time()
        while True:
            if not getattr(state, 'autonomous_state', False):
                time.sleep(1)
                continue
                
            time.sleep(self.cfg.get("check_interval_seconds", 10))
            if time.time() - last_action < self.cfg.get("action_cooldown_seconds", 120): continue
            
            cpu = psutil.cpu_percent()
            issues = []
            if cpu > self.cfg.get("cpu_alert_threshold", 85.0): issues.append(f"CPU at {cpu}%")
            
            if issues:
                self.brain.io.voice_speak("Sir, background autonomy detected critical spike. Repairing.", block=False)
                last_action = time.time()
                res, _ = self.brain.process_react_sequence(f"URGENT SYSTEM CHECK: {issues}. Analyze status and kill redundant threads.")
                print(f"[AUTONOMY COMPLETE] -> {res}")
