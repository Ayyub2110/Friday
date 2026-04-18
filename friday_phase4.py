import json
import re
import uuid
import sys
from datetime import datetime

# Import the Phase 4 Extensible Engine
from tool_executor import ToolExecutor 
from tools import ToolRegistry     

try:
    import chromadb
    import ollama
except ImportError:
    print("❌ CRITICAL: Missing local AI dependencies.")
    print("Run: pip install ollama chromadb duckduckgo-search pyautogui psutil Pillow")
    sys.exit(1)

OLLAMA_MODEL = "llama3.1"

# ==========================================
# --- LOCAL MEMORY ARCHITECTURE (Phase 3)
# ==========================================
class MemoryCore:
    def __init__(self):
        import sqlite3
        self.sql_conn = sqlite3.connect("friday_short_term.db")
        self.sql_conn.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, role TEXT, content TEXT, timestamp TEXT)")
        
        self.chroma_client = chromadb.PersistentClient(path="./friday_long_term_db")
        self.vector_store = self.chroma_client.get_or_create_collection(name="friday_memories")
        
    def add_short_term(self, role, content):
        self.sql_conn.execute("INSERT INTO history (role, content, timestamp) VALUES (?, ?, ?)", 
                             (role, content, datetime.now().isoformat()))
        self.sql_conn.commit()

    def retrieve_long_term(self, query):
        results = self.vector_store.query(query_texts=[query], n_results=1)
        if results and results["documents"]:
            if len(results["documents"][0]) > 0:
                return results["documents"][0]
        return []

    def commit_long_term(self, fact_string):
        self.vector_store.add(documents=[fact_string], ids=[str(uuid.uuid4())])


# ==========================================
# --- CORE AGENT FRAMEWORK (Phase 4 Fusion)
# ==========================================
class FridayOSAgent:
    def __init__(self):
        print(f"[FRIDAY OS] Initializing Neural Network ({OLLAMA_MODEL})...")
        self.memory = MemoryCore()
        
        # Load Phase 4 Tool Ecosystem
        print(f"[FRIDAY OS] Mounting Extensible Tool Ecosystem...")
        self.tool_engine = ToolExecutor()
        
        # Dynamically compose the System Prompt injecting REAL registered functions
        dynamic_tools_schema = self.tool_engine.registry.print_llm_schema()
        
        self.SYSTEM_PROMPT = f"""You are Friday, Tony Stark's advanced AI assistant. You run fully locally, autonomously securely managing the user's OS system.
You NEVER hallucinate actions. You are highly precise, capable, calm, and witty. 

Resolve user commands strictly via the ReAct framework formatting:

Thought: <your precise logical reasoning step>
Action: <exact exact name of the tool to use>
Action Input: <strict JSON payload>

Wait for the external 'Observation:' to be fed back. 

--- EXHAUSTIVE TOOL ARSENAL ---
You are hard-wired ONLY into these physical capabilities:
{dynamic_tools_schema}

When finished, conclude execution explicitly:
Thought: <I have fulfilled the objective completely>
Final Answer: <Your final engaging response>"""

    def generate_plan(self, intent):
        print("\n[FRIDAY] Processing Logic Tree Subroutines...")
        try:
            res = ollama.chat(model=OLLAMA_MODEL, messages=[{"role": "user", "content": f"Break this operation down into simple short numbered steps ONLY. Task: {intent}"}])
            return res['message']['content'].strip()
        except Exception:
            print("[FATAL] Is Ollama daemon running? Use: 'ollama run llama3.1' in another terminal.")
            sys.exit(1)

    def execute_react_loop(self, context_dict):
        intent = context_dict.get("user_intent", "")
        gesture = context_dict.get("gesture", "none")
        
        # 1. Access Memory & Context
        memories = self.memory.retrieve_long_term(intent)
        mem_block = "\n".join(memories) if memories else "None"
        plan = self.generate_plan(intent)
        
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": f"Hardware Memory: {mem_block}\nVision Feed: User Gesture is '{gesture}'\nIntent Tracker: {intent}\n\nExecution Plan Array:\n{plan}\n\n*System booted. Awaiting first autonomous Thought.*"}
        ]
        
        print("\n" + "="*60)
        print("                 🧠 FRIDAY CORE LOOP ")
        print("="*60)

        step = 0
        while step < 10: # Increased iteration depth due to expansive new tool set
            step += 1
            response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
            llm_text = response['message']['content'].strip()
            
            print(f"\n{llm_text}")
            messages.append({"role": "assistant", "content": llm_text})
            
            # Mission Clear Check
            if "Final Answer:" in llm_text:
                final_answer = llm_text.split("Final Answer:")[-1].strip()
                self.memory.add_short_term("user", intent)
                self.memory.add_short_term("assistant", final_answer)
                return final_answer
                
            # Phase 4 Regex Tool Parser Handler
            act_match = re.search(r"Action:\s*(.*?)\s*Action Input:\s*(\{.*\})", llm_text, re.IGNORECASE | re.DOTALL)
            
            if act_match:
                tool_req = act_match.group(1).strip()
                arg_json_str = act_match.group(2).strip()
                
                # Execute mapped physical tool via tool_executor Engine (Has safety!)
                observation = self.tool_engine.process_llm_action(tool_req, arg_json_str)
                
                print(f"[{observation}]")
                messages.append({"role": "user", "content": f"Observation: {observation}"})
            else:
                messages.append({"role": "user", "content": "Observation: You crashed the pipeline. Format was completely invalid. Must use string sequence precisely: 'Thought/Action/Action Input' or exit pipeline manually using 'Final Answer:'"})
                
        return "[Error] Iteration limit (10) threshold hit."


# ==========================================
# --- DEMONSTRATION RUN ---
# ==========================================
if __name__ == "__main__":
    agent = FridayOSAgent()
    
    # Simulating a Phase 2 intent that requires internet + OS tools + planning
    mock_complex_intent = {
        "user_intent": "Take a screenshot of my current desktop, close notepad if it is open, and then lookup what the weather is today locally.",
        "voice_text": "friday, grab a screenshot, close notepad, and tell me the weather",
        "gesture": "open_palm",
    }
    
    print(f"\n🎯 NEW SYSTEM MISSION: '{mock_complex_intent['user_intent']}'")
    
    result = agent.execute_react_loop(mock_complex_intent)
    print("\n" + "="*60)
    print("🗣️ Friday Final Status:")
    print("="*60)
    print(result)
    print("="*60)
