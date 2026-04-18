import sqlite3
import json
import re
import uuid
import sys
from datetime import datetime

try:
    import chromadb
    import ollama
except ImportError:
    print("❌ CRITICAL: Missing Phase 3 local dependencies.")
    print("Run: pip install ollama chromadb")
    sys.exit(1)

# ==========================================
# --- CONFIGURATION (Agent Persona)
# ==========================================

OLLAMA_MODEL = "llama3.1"

SYSTEM_PROMPT = """You are Friday, Tony Stark's advanced AI assistant. You are highly intelligent, proactive, precise, calm, and slightly witty. You run entirely offline.
You NEVER hallucinate actions or tools. You break complex demands into simple logical steps.

You resolve user commands using the ReAct (Reason + Act) loop framework. You MUST respond EXACTLY in this format:

Thought: <your physical reasoning on what to do next>
Action: <exact name of tool>
Action Input: <valid JSON string containing tool arguments>

After your Action, you will receive an 'Observation:'. Do NOT hallucinate the observation yourself. Stop your response immediately after Action Input.

Available Tools:
1. web_search - Searches the global internet. Input schema: {"query": "topic"}
2. open_application - Opens a localized program or path. Input schema: {"app_name": "name"}
3. action_spatial_click - Interacts with contextual physical targets (pointing). Input schema: {"target": "object description"}
4. save_longterm_memory - Writes crucial user preferences to vector Chroma database. Input schema: {"fact": "detail"}

Once you have completed the plan:
Thought: <I have completely satisfied the command>
Final Answer: <Your witty, professional voice response to the user>"""

# ==========================================
# --- LOCAL MEMORY ARCHITECTURE
# ==========================================

class MemoryCore:
    def __init__(self):
        # --- Short Term Memory (Relational) ---
        self.sql_conn = sqlite3.connect("friday_short_term.db")
        self._init_sql()
        
        # --- Long Term Memory (Vector Embeddings) ---
        # Runs entirely locally mapping phrases to high dimensional space using default MiniLM
        self.chroma_client = chromadb.PersistentClient(path="./friday_long_term_db")
        self.vector_store = self.chroma_client.get_or_create_collection(name="friday_memories")
        
    def _init_sql(self):
        cursor = self.sql_conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, role TEXT, content TEXT, timestamp TEXT)")
        self.sql_conn.commit()

    def add_short_term(self, role, content):
        cursor = self.sql_conn.cursor()
        cursor.execute("INSERT INTO history (role, content, timestamp) VALUES (?, ?, ?)", 
                       (role, content, datetime.now().isoformat()))
        self.sql_conn.commit()

    def retrieve_long_term(self, query, top_k=2):
        """Pulls semantic context from disk without needing exact keyword matches"""
        results = self.vector_store.query(query_texts=[query], n_results=top_k)
        if results and results["documents"]:
            # Flatten 2D list array if populated
            if len(results["documents"][0]) > 0:
                return results["documents"][0]
        return []

    def commit_long_term(self, fact_string):
        doc_id = str(uuid.uuid4())
        self.vector_store.add(documents=[fact_string], ids=[doc_id])
        return doc_id


# ==========================================
# --- AGENTIC REACT LOOP MODULE
# ==========================================

class FridayCognition:
    def __init__(self):
        print(f"[FRIDAY] Connecting localized neural pathways ({OLLAMA_MODEL})...")
        self.memory = MemoryCore()

    def _generate_plan(self, intent):
        """Module to break complex operations into step-by-step subtasks."""
        print("[FRIDAY] Deriving Subroutines...")
        prompt = f"Break down this operation into 1 to 3 distinct simple execution steps. Reply ONLY with a numbered list. Operation: '{intent}'"
        
        try:
            res = ollama.chat(model=OLLAMA_MODEL, messages=[{"role": "user", "content": prompt}])
            return res['message']['content'].strip()
        except Exception as e:
            print(f"[FATAL] Local Ollama daemon not running. Please start it with 'ollama run {OLLAMA_MODEL}'")
            sys.exit(1)

    def _mock_execute_tool(self, tool_name, params_json):
        """Safely proxies the actions to mocked local hardware bindings."""
        try:
            params = json.loads(params_json)
        except json.JSONDecodeError:
            return "Observation: Failed to parse JSON Tool Input. Ensure it is valid JSON."

        if tool_name == "web_search":
            return f"Accessed secure network. Results for '{params.get('query')}': Context fetched."
        elif tool_name == "open_application":
            return f"OS Execution successful: {params.get('app_name')} opened on primary monitor."
        elif tool_name == "action_spatial_click":
            return f"Vision system confirmed UI interaction at: {params.get('target')}."
        elif tool_name == "save_longterm_memory":
            self.memory.commit_long_term(params.get('fact'))
            return "Fact securely hashed into persistent Chroma Vector Database."
        else:
            return f"Observation: The tool '{tool_name}' does not exist."

    def execute_react_loop(self, phase2_context):
        intent = phase2_context.get("user_intent", "")
        gesture = phase2_context.get("gesture", "none")
        
        # 1. Access Semantic Memories
        retrieved_knowledge = self.memory.retrieve_long_term(intent)
        knowledge_block = "\n".join(retrieved_knowledge) if retrieved_knowledge else "No relevant past context."
        print(f"\n[FRIDAY] Recalled Long-Term Context: {knowledge_block}")
        
        # 2. Plan Generation
        plan = self._generate_plan(intent)
        print(f"[FRIDAY] Tactical Plan Formulated:\n{plan}\n")
        
        # 3. Formulate Prompt Array
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Long-term memories: {knowledge_block}\nPhysical Context: Camera detects user gesture '{gesture}'\nUser Intent: {intent}\n\nExecution Plan:\n{plan}\n\nBegin!"}
        ]
        
        max_iterations = 6
        step = 0
        
        print("-" * 50)
        print("  🧠 FRIDAY INTERNAL THOUGHT PROCESS ")
        print("-" * 50)

        while step < max_iterations:
            step += 1
            response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
            llm_reply = response['message']['content'].strip()
            
            print(f"\n{llm_reply}")
            messages.append({"role": "assistant", "content": llm_reply})
            
            # --- Check For Goal Completion ---
            if "Final Answer:" in llm_reply:
                # Store the loop in short term conversation history!
                final_answer = llm_reply.split("Final Answer:")[-1].strip()
                self.memory.add_short_term("user", intent)
                self.memory.add_short_term("assistant", final_answer)
                return final_answer
                
            # --- Parse and Excecute Tool Operations ---
            act_pattern = re.compile(r"Action:\s*(.*?)\s*Action Input:\s*(\{.*\})", re.DOTALL | re.IGNORECASE)
            match = act_pattern.search(llm_reply)
            
            if match:
                tool_req = match.group(1).strip()
                arg_req = match.group(2).strip()
                
                print(f"[SYSTEM TOOL CALL] -> {tool_req} {arg_req}")
                observation = self._mock_execute_tool(tool_req, arg_req)
                print(f"[SYSTEM OBSERVATION] -> {observation}")
                
                # Feedback to the LLM agent
                messages.append({"role": "user", "content": f"Observation: {observation}"})
            else:
                # ReAct enforcement safety net
                messages.append({"role": "user", "content": "Observation: System requires exactly formatted 'Thought/Action/Action Input' block or 'Final Answer:' conclusion."})
                
        return "Loop terminated due to iteration safety limit."


# ==========================================
# --- MODULE INTEGRATION / DEMO ---
# ==========================================
if __name__ == "__main__":
    import os
    
    # Normally we load this file from Phase 2
    mock_context_file = "friday_brain_context.json"
    
    # For standalone demonstration, we supply a powerful fused Phase 2 intent
    injected_context = {
        "user_intent": "Move the object being pointed at to my desktop, and remember that my favorite color is crimson.",
        "voice_text": "Move that to my desktop and remember my favorite color is crimson.",
        "gesture": "pointing",
        "confidence_score": 0.95
    }

    brain = FridayCognition()
    
    print(f"\n[NEW COMMAND]: {injected_context['user_intent']}\n")
    
    final_output = brain.execute_react_loop(injected_context)
    
    print("\n" + "=" * 50)
    print("🎙️ FRIDAY SPEAKS:")
    print("=" * 50)
    print(final_output)
    print("=" * 50)
