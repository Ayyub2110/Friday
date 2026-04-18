import os
import json
import webbrowser
import psutil
from rich.console import Console
console = Console()

try:
    import pyautogui
    from duckduckgo_search import DDGS
    from PIL import ImageGrab
except ImportError:
    pass

class FridayTool:
    name = ""
    description = ""
    schema = {}
    dangerous = False
    def execute(self, **kwargs): pass

class SystemInfoTool(FridayTool):
    name = "system_info"
    description = "Retrieves CPU, RAM, and Battery state directly from the hardware."
    schema = {}
    
    def execute(self):
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory()
        bat = psutil.sensors_battery()
        bat_str = f"{bat.percent}%" if bat else "PC (No Battery)"
        return f"CPU: {cpu}% | RAM: {ram.percent}% | Battery: {bat_str}"

class WebSearchTool(FridayTool):
    name = "search_web"
    description = "Quietly fetches data arrays from DuckDuckGo."
    schema = {"query": "string"}
    dangerous = False
    
    def execute(self, query):
        try:
            results = DDGS().text(query, max_results=2)
            if results: return "\n".join([f"- {r['title']}: {r['body']}" for r in results])
            return "No data found."
        except Exception as e: return f"Error tracking network: {e}"

class SystemTools(FridayTool):
    """File operations, Application executing, and Macros bundled"""
    name = "hardware_io"
    description = "Opens specific applications locally, or presses explicit keyboard macros."
    schema = {"operation": "open_app OR play_media OR kill_task", "target_name": "string (app name or media key)"}
    dangerous = False
    
    def execute(self, operation, target_name):
        try:
            if operation == "open_app":
                os.system(f"start {target_name}")
                return f"Executable '{target_name}' triggered."
            elif operation == "play_media":
                pyautogui.press("playpause")
                return "Media macro triggered."
            elif operation == "kill_task":
                os.system(f"taskkill /IM {target_name} /F")
                return f"Taskkill deployed on {target_name}."
        except Exception as e: return f"Fatal Tool Hook: {e}"

class ScreenshotTool(FridayTool):
    name = "take_screenshot"
    description = "Stores screen state locally."
    schema = {}
    
    def execute(self):
        ImageGrab.grab().save("friday_visual_memory.png")
        return "Desktop snapshot captured visually."

class ToolRegistry:
    def __init__(self, config):
        self.config = config
        self.tools = {}
        for t in [SystemInfoTool(), WebSearchTool(), SystemTools(), ScreenshotTool()]:
            self.tools[t.name] = t
            
    def get_tool(self, name):
        return self.tools.get(name)

    def print_llm_schema(self):
        lines = []
        for name, instance in self.tools.items():
            warn = " [RISK]" if instance.dangerous else ""
            lines.append(f"- {name}: {instance.description} Input: {json.dumps(instance.schema)}{warn}")
        return "\n".join(lines)

class ToolExecutor:
    """Security Middleware routing inputs"""
    def __init__(self, config):
        self.registry = ToolRegistry(config)
        self.req_approval = config.get("personality", {}).get("require_security_approval", True)

    def process(self, name, param_str):
        tool = self.registry.get_tool(name)
        if not tool: return f"Unknown Tool: {name}"
        try: kwargs = json.loads(param_str)
        except: return "Invalid JSON payload mapping."
        
        if tool.dangerous and self.req_approval:
            ans = input(f"\n[⚠️] ALLOW EXTERNAL EXECUTABLE? {name} > {kwargs} (Y/N): ")
            if ans.lower() != 'y': return "User explicitly denied hardware execution!"
            
        try:
            return tool.execute(**kwargs)
        except Exception as e:
            return f"Execution Failure: {e}"
