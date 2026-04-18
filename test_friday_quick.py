import sys
import json
import re

# ==============================================================================
# Graceful Fallback System: 
# The user's system currently lacks major C++ dependencies (PyAudio, CV2, Ollama).
# This Quick Debugger completely bypasses those requirements so developers can 
# trace Friday's underlying logic sequences synchronously and linearly.
# ==============================================================================

# 1. We import the base Tool architecture from Phase 4 directly
try:
    from core.tools import FridayTool
except ImportError:
    # If folder structures aren't set up yet, fallback to local class
    class FridayTool:
        pass

# 2. Setup Dummy/Sample Tools for Tracing
class SayHelloTool(FridayTool):
    name = "say_hello"
    description = "Provides a greeting conversationally."
    schema = {"text": "string payload to speak"}
    
    def execute(self, text):
        return f"[MOCK HARDWARE SPEAKER ACTIVATED]: {text}"

class SystemInfoQuickTool(FridayTool):
    name = "get_system_info"
    description = "Fetches local OS metadata instantly without psutil."
    schema = {}
    
    def execute(self):
        import platform
        return f"OS Engine: {platform.system()} | Build: {platform.release()}"


def execute_diagnostic_pipeline():
    print("===========================================")
    print(" 🛠️  FRIDAY OS : QUICK PIPELINE TRACER  🛠️")
    print("===========================================")
    print("* Designed for rapid logic-tree debugging without local dependencies *\n")

    # Step A: Bypassing Mic/Camera
    voice_input = input("[INPUT] Enter your manual voice command: ")
    gesture_input = input("[INPUT] Enter a manual gesture context (e.g. 'pointing'): ")

    print("\n" + "-"*45)
    print(" ⚡ INITIATING LINEAR DATA PIPELINE ⚡ ")
    print("-"*45)
    
    # -----------------------------------------------
    print(f"➤ 1. [VOICE_TEXT]")
    print(f"   Received command: '{voice_input}'")
    print(f"   Visual gesture:   '{gesture_input}'")

    # -----------------------------------------------
    print(f"\n➤ 2. [FUSED_CONTEXT]")
    # Native Phase 2 logic mock
    fused_intent = voice_input
    if gesture_input.lower() == "pointing" and ("this" in voice_input.lower() or "that" in voice_input.lower()):
        fused_intent = voice_input.replace("that", "THE HIGHLIGHTED OBJECT").replace("this", "THE HIGHLIGHTED OBJECT")
    print(f"   Merged NLP Array: '{fused_intent}'")

    # -----------------------------------------------
    print(f"\n➤ 3. [AGENT_THOUGHT]")
    print(f"   Routing fused context toward LLM Brain...")
    
    agent_reply = ""
    try:
        import ollama
        system_rules = "You are a ReAct tool. Tools available: get_system_info (requires NO input), say_hello (requires 'text' param). Provide Thought, Action, Action Input, and Final Answer blocks exactly."
        request_obj = [{"role": "system", "content": system_rules}, {"role": "user", "content": fused_intent}]
        
        o_res = ollama.chat(model="llama3.1", messages=request_obj)
        agent_reply = o_res['message']['content']
        print("   (Ollama Daemon Connected: Inference Generated!)")
    except Exception:
        print("   [!] Ollama disconnected or missing. Simulating LLM backend mapping...")
        # Simulating LLM text generation dynamically based on the input words
        if "system" in voice_input.lower() or "cpu" in voice_input.lower() or "os" in voice_input.lower():
             agent_reply = "Thought: The user is requesting system diagnostics. I must engage the monitoring tool.\nAction: get_system_info\nAction Input: {}\n\nThought: The data has been retrieved.\nFinal Answer: Diagnostic checks are complete, sir."
        else:
             agent_reply = f'Thought: The user is speaking conversationally. I will respond.\nAction: say_hello\nAction Input: {{"text": "Hello there, regarding '{fused_intent}'!"}}\n\nThought: Communication delivered.\nFinal Answer: Interaction complete.'

    print(f"   [RAW OUTPUT BLOCK]:\n{chr(10)}{agent_reply}\n{chr(10)}")

    # -----------------------------------------------
    print(f"➤ 4. [TOOL_CALLS]")
    act_match = re.search(r"Action:\s*(.*?)\s*Action Input:\s*(\{.*\})", agent_reply, re.IGNORECASE | re.DOTALL)
    
    execution_result = "[No Physical Action Dictated]"
    if act_match:
        t_name = act_match.group(1).strip()
        t_json = act_match.group(2).strip()
        print(f"   Requested Tool Array: {t_name}")
        print(f"   Assigned JSON Payload : {t_json}")
        
        try:
            kwargs = json.loads(t_json)
            # Physical Execution Mock Router
            if t_name == "get_system_info": 
                execution_result = SystemInfoQuickTool().execute(**kwargs)
            elif t_name == "say_hello": 
                execution_result = SayHelloTool().execute(**kwargs)
            else:
                execution_result = f"Attempted to trigger unmounted tool: {t_name}"
        except json.JSONDecodeError:
            execution_result = "JSON Exception: The LLM output was malformed."
            
    print(f"   Execution Result    : {execution_result}")

    # -----------------------------------------------
    print(f"\n➤ 5. [RESULT]")
    final_match = re.search(r"Final Answer:\s*(.*)", agent_reply, re.IGNORECASE | re.DOTALL)
    if final_match:
        verbal_string = final_match.group(1).strip()
        print(f"   🗣️ FINAL FRIDAY AUDIO SYNTHESIS: \"{verbal_string}\"")
    else:
        print("   🗣️ [VOICE ENGINE FATAL]: Missing 'Final Answer' wrapper in LLM text.")

    print("\n[PROCESS TRACE COMPLETE]")

if __name__ == "__main__":
    try:
        execute_diagnostic_pipeline()
    except KeyboardInterrupt:
        print("\n\nPipeline aborted manually.")
