import json
import re
import sys
import sqlite3
from datetime import datetime

# Phase 4 Hardware Integration
from tool_executor import ToolExecutor

try:
    import ollama
except ImportError:
    print("❌ CRITICAL: Missing 'ollama' Python dependency.")
    sys.exit(1)

# Voice Audio Feedback Engine (Phase 5 Request)
try:
    import pyttsx3
    voice_engine = pyttsx3.init()
    voice_engine.setProperty('rate', 180) # Slight speedup for dynamic pacing
except ImportError:
    voice_engine = None
    print("[WARN] pyttsx3 not installed. Voice RL prompts converted to Text-Only.")

OLLAMA_MODEL = "llama3.1"

# ==========================================
# --- PHASE 5: REINFORCEMENT LEARNING Q-NODE
# ==========================================
class RLLayer:
    """
    Q-Learning Style Context Memory Table: 
    Actively reinforces winning behavior and heavily penalizes looping or failed sequences.
    """
    def __init__(self):
        self.conn = sqlite3.connect("friday_rl_memory.db")
        self._init_db()
        
    def _init_db(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS rl_policy (
                id INTEGER PRIMARY KEY,
                state_intent TEXT,
                action_sequence TEXT,
                q_score REAL,
                context_notes TEXT
            )
        """)
        self.conn.commit()

    def get_policy_guidance(self, intent: str) -> str:
        """Cross-references current user intent with past table permutations natively."""
        # Clean abstract keywords > 3 chars
        words = set([w.lower() for w in intent.split() if len(w) > 3])
        guidance_blocks = []
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT state_intent, action_sequence, q_score FROM rl_policy")
        
        for stored_intent, seq_json, score in cursor.fetchall():
            stored_words = set([w.lower() for w in stored_intent.split() if len(w) > 3])
            
            # Simplified Local Jaccard Overlap matching logic
            overlap = len(words & stored_words)
            if overlap >= 1 and len(stored_words) > 0:
                match_ratio = overlap / len(stored_words)
                
                # If command shares ~40% semantic text matches: Apply Policy!
                if match_ratio > 0.4:  
                    safe_seq = json.loads(seq_json)
                    if score >= 1.0:
                        guidance_blocks.append(f"✅ HIGH REWARD PAST SEQUENCE: For a similar request '{stored_intent}', the optimal tools historically used were {safe_seq}. Consider this winning path.")
                    elif score <= -1.0:
                        guidance_blocks.append(f"❌ PENALIZED PAST SEQUENCE: For a similar request '{stored_intent}', the previous attempt using {safe_seq} FAILED. Absolutely avoid generating this exact route again.")

        return "\n".join(guidance_blocks)

    def process_feedback(self, intent: str, tool_sequence: list):
        """End-Of-Episode Evaluation: Evaluates Agent operations sequentially for Policy Optimization."""
        if not tool_sequence:
            return  # The LLM executed zero actions, skip updating weights.
            
        print("\n" + "⚙"*50)
        print("     🧠 RL POLICY HUMAN-EVALUATION ")
        print("⚙"*50)
        
        # Deploy Physical Audio Evaluation Output
        if voice_engine:
            try:
                voice_engine.say("Did my operation sequence work effectively?")
                voice_engine.runAndWait()
            except Exception:
                pass
                
        user_val = input(f"[HRL Loop] Did tools sequence -> {tool_sequence} Properly resolve '{intent}'?\n(Y) = +1 Reward\n(N) = -1 Penalty\n(Skip) = Ignore\nYour Answer: ").strip().lower()
        
        reward = 0.0
        if user_val == 'y': reward = 1.0
        elif user_val == 'n': reward = -1.0
        else: return
        
        # Save array to physical disk state
        seq_str = json.dumps(tool_sequence)
        c = self.conn.cursor()
        c.execute("SELECT id, q_score FROM rl_policy WHERE state_intent=? AND action_sequence=?", (intent, seq_str))
        row = c.fetchone()
        
        if row:
            # Policy Exists -> Increment / Decrement the exact float weight
            new_score = row[1] + reward
            c.execute("UPDATE rl_policy SET q_score=? WHERE id=?", (new_score, row[0]))
            print(f"🔄 [RL-UPDATE] Existing Node Modified. New network sequence certainty scale: {new_score}")
        else:
            # Policy Unmapped -> Inject New Matrix Pathway
            c.execute("INSERT INTO rl_policy (state_intent, action_sequence, q_score, context_notes) VALUES (?, ?, ?, ?)", 
                      (intent, seq_str, float(reward), datetime.now().isoformat()))
            print(f"➕ [RL-NEW] Mapped novel unmapped Node. Base Reward Float applied: {reward}")
        
        self.conn.commit()


# ==========================================
# --- FRIDAY OS PRIMARY DIRECTORY BRAIN
# ==========================================
class FridayOSMasterBrain:
    def __init__(self):
        print(f"[FRIDAY OS] Fusing Local ReAct + RL Agent Logic Networks...")
        self.tool_engine = ToolExecutor()
        self.rl_layer = RLLayer()

    def _generate_mission_plan(self, intent: str) -> str:
        """Deconstructs the immediate User action independently of Memory scopes"""
        res = ollama.chat(model=OLLAMA_MODEL, messages=[{"role": "user", "content": f"Break this operation down into short numbered steps. Output digits only. Operation: {intent}"}])
        return res['message']['content'].strip()

    def execute_react_mission(self, context_dict: dict) -> str:
        intent = context_dict.get("user_intent", "")
        gesture = context_dict.get("gesture", "none")
        
        # 1. Engage Deep Q-Table RL System Guidance Array dynamically!
        rl_advice = self.rl_layer.get_policy_guidance(intent)
        if not rl_advice:
            rl_advice = "[CLEAN STATE] No highly relevant Q-Learning policies found. Proceed via standard system logic rules."
            
        print(f"\n[RL COGNITION POLICY LAYER]\n{rl_advice}\n")
        
        # 2. Extract Logic Plan
        plan = self._generate_mission_plan(intent)
        
        dynamic_prompt = f"""You are Friday, Tony Stark's offline AI Assistant. Respond securely inside ReAct constraints framework.

--- REINFORCEMENT LEARNING GUIDANCE (CRITICAL OVERRIDE) ---
{rl_advice}

--- HARDWARE EXTENSIBILITY API (YOUR ONLY KNOWN TOOLS) ---
{self.tool_engine.registry.print_llm_schema()}

You MUST parse physical executions perfectly formatted:
Thought: <thinking log>
Action: <exact registered toolname>
Action Input: <valid json payload string>

Conclude execution cleanly using keyword:
Final Answer: <Your voice response here>"""

        messages = [
            {"role": "system", "content": dynamic_prompt},
            {"role": "user", "content": f"Physical Vision Context: User Gesture is '{gesture}'\nUser Core Request: {intent}\n\nSuggested Plan Vector:\n{plan}\n\n*Boot sequence cleared. Waiting for primary Thread generation.*"}
        ]
        
        # Empty array representing Episodes during step operations
        executed_tools_tracker = []
        step = 0
        
        print("\n" + "="*55)
        print(" 🚀 FRIDAY OS : AGENTIC HARDWARE LOOP ACTIVE ")
        print("="*55)

        while step < 12:
            step += 1
            response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
            llm_text = response['message']['content'].strip()
            
            print(f"\n{llm_text}")
            messages.append({"role": "assistant", "content": llm_text})
            
            # --- MISSION CLOSEOUT & RL EVALUATION CHECK ---
            if "Final Answer:" in llm_text:
                final_answer = llm_text.split("Final Answer:")[-1].strip()
                
                # --- PHASE 5: Human Feedback Loop Trigger --- 
                # (Evaluates the array path before completely quitting)
                self.rl_layer.process_feedback(intent, executed_tools_tracker)
                return final_answer
                
            # --- CLI ACTION PARSING BOUNDARIES ---
            act_match = re.search(r"Action:\s*(.*?)\s*Action Input:\s*(\{.*\})", llm_text, re.IGNORECASE | re.DOTALL)
            if act_match:
                tool_req = act_match.group(1).strip()
                arg_json = act_match.group(2).strip()
                
                # Track what array logic the exact LLM invoked for RL optimization
                executed_tools_tracker.append(tool_req)
                
                # Push data securely through Phase 4 Security wrapper
                observation = self.tool_engine.process_llm_action(tool_req, arg_json)
                print(f"\n[Observation] -> {observation}")
                messages.append({"role": "user", "content": f"Observation: {observation}"})
            else:
                messages.append({"role": "user", "content": "Observation: You breached physical formatting constraints. Retry applying strict Thought/Action sequence strings."})

        return "[SYSTEM FATAL] Unresolved ReAct loop threshold exceeded. Safety Termination."


if __name__ == "__main__":
    agent = FridayOSMasterBrain()
    
    # Simple simulated input object identical to structures fetched securely through Voice/Camera
    mock_mission = {
        "user_intent": "Search the web to figure out how old Tony Stark is in the MCU, then evaluate taking a screenshot to save it.",
        "voice_text": "friday find out how old stark is and snap a pic.",
        "gesture": "open_palm"
    }
    
    print(f"\n🎯 [PHASE 5 DIRECTIVE]: '{mock_mission['user_intent']}'")
    
    final_output = agent.execute_react_mission(mock_mission)
    print("\n" + "="*50)
    print("🗣️ Friday:")
    print("="*50)
    print(final_output)
    print("="*50)
