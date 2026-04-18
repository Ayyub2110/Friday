import json
from tools import ToolRegistry

class ToolExecutor:
    """Middle-ware Engine resolving LLM Strings out into mapped API hardware commands."""
    
    def __init__(self):
        self.registry = ToolRegistry()

    def request_approval(self, prompt: str) -> bool:
        """Physical terminal interruption seeking explicit user grant."""
        print(f"\n[⚠️ SECURITY AUDIT INTERVENTION]")
        print("Friday is attempting to perform a potentially destructive/intrusive system modification!")
        print(f"REQUEST: {prompt}")
        response = input("Grant Authorization? (Y/N): ").strip().lower()
        return response == 'y'

    def process_llm_action(self, tool_name: str, params_json_str: str) -> str:
        """Takes raw LLM text outputs, validates them, and bridges execution."""
        
        # 1. Verification
        tool = self.registry.get_tool(tool_name)
        if not tool:
            return f"System Observation: Tool '{tool_name}' completely unknown or unmounted. Verify tool names from system schema exactly."

        # 2. Parsing JSON Argument Blocks
        try:
            kwargs = json.loads(params_json_str)
        except json.JSONDecodeError:
            return f"System Observation: Your Action Input for {tool_name} was illegally formatted. It MUST be valid parseable JSON. Do not include extraneous text."

        # 3. Security Boundary Execution Checking
        if tool.dangerous:
            auth = self.request_approval(f"Execute {tool.name} with params -> {kwargs}")
            if not auth:
                return f"System Observation: User formally REJECTED execution of {tool.name}. Proceed defensively."

        # 4. Standard Operation
        try:
            print(f"[⚙️ Hardware Sync] Firing native process: '{tool_name}' ...", end=" ")
            result_string = tool.execute(**kwargs)
            print("OK.")
            return f"System Observation: {result_string}"
        except TypeError as e:
             return f"System Observation: Hardware rejected execution. Misaligned parameters. Details: {e}"
        except Exception as e:
             return f"System Observation: Exception failure inside executable macro > {e}"
