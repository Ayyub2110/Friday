import os
import subprocess
import webbrowser
import json
import psutil
try:
    import pyautogui
    from duckduckgo_search import DDGS
    from PIL import ImageGrab
except ImportError:
    pass

class FridayTool:
    """Base framework class for all Friday OS native capabilities."""
    name = "base_tool"
    description = "base description"
    schema = {}
    dangerous = False

    def execute(self, **kwargs):
        raise NotImplementedError("Execution logic missing.")

# ================================
# ⚙ SYSTEM & HARDWARE CONTROL
# ================================
class SystemInfoTool(FridayTool):
    name = "system_info"
    description = "Retrieves CPU, RAM, and Battery percentages."
    schema = {}
    dangerous = False
    
    def execute(self):
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory()
        battery = psutil.sensors_battery()
        
        bat_status = f"{battery.percent}% {'(Plugged In)' if battery.power_plugged else '(Discharging)'}" if battery else "Desktop PC (No Battery)"
        return f"CPU Usage: {cpu}% | RAM Use: {ram.percent}% ({ram.used // (1024**3)}GB / {ram.total // (1024**3)}GB) | Battery: {bat_status}"

class PowerStateTool(FridayTool):
    name = "shutdown_restart"
    description = "Shuts down or restarts the physical hardware."
    schema = {"method": "shutdown OR restart"}
    dangerous = True # HIGHLY DANGEROUS
    
    def execute(self, method):
        if method == "shutdown":
            os.system("shutdown /s /t 10")
            return "System initiating shutdown sequence in 10 seconds. (Safe to cancel: shutdown /a)"
        elif method == "restart":
            os.system("shutdown /r /t 10")
            return "System initiating restart sequence in 10 seconds."
        return f"Unknown method: {method}"

# ================================
# 🌐 WEB & BROWSING
# ================================
class WebSearchTool(FridayTool):
    name = "search_web"
    description = "Quietly fetches text results from the internet via DuckDuckGo without opening a browser."
    schema = {"query": "string"}
    dangerous = False
    
    def execute(self, query):
        try:
            results = DDGS().text(query, max_results=3)
            if results:
                return "\n".join([f"- {r['title']}: {r['body']}" for r in results])
            return "No internet results found."
        except Exception as e:
            return f"Web search failed: {str(e)}"

class OpenBrowserSearchTool(FridayTool):
    name = "open_browser_and_search"
    description = "Opens the default GUI web browser visibly in front of the user to a search query."
    schema = {"query": "string"}
    dangerous = False
    
    def execute(self, query):
        webbrowser.open(f"https://duckduckgo.com/?q={query}")
        return f"Browser opened searching for: {query}"

# ================================
# 📂 FILE OPERATIONS
# ================================
class FileOpsTool(FridayTool):
    name = "file_operations"
    description = "Creates, reads, deletes, or lists files in the system."
    schema = {"action": "create OR read OR delete OR list", "path": "absolute path", "content": "string (only if action=create)"}
    dangerous = True # User should know if Friday is deleting or overwriting files
    
    def execute(self, action, path, content=""):
        try:
            if action == "list":
                if os.path.exists(path):
                    files = os.listdir(path)
                    return f"Contents of {path}: {', '.join(files[:20])}" # Limit cap for LLM context
                return f"Path {path} does not exist."
            elif action == "read":
                with open(path, 'r', encoding='utf-8') as f:
                    return f.read()[:2000] # Cap read size
            elif action == "create":
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return f"Successfully created/overwritten file at {path}"
            elif action == "delete":
                if os.path.isfile(path):
                    os.remove(path)
                    return f"File {path} permanently deleted."
                return "File not found to delete."
        except Exception as e:
            return f"File operation error: {e}"

# ================================
# 🖥️ GUI & APPLICATION EXECUTION
# ================================
class OpenApplicationTool(FridayTool):
    name = "open_application"
    description = "Initiates standard application processes (e.g. notepad, calc, chrome)."
    schema = {"app_name": "string"}
    dangerous = False 
    
    def execute(self, app_name):
        try:
            # The 'start' command cleanly forks the process on Windows
            os.system(f"start {app_name}")
            return f"Executed command to open: {app_name}"
        except Exception as e:
            return f"Open App Failure: {e}"

class CloseApplicationTool(FridayTool):
    name = "close_application"
    description = "Force closes an application process by executable name (e.g., notepad.exe)."
    schema = {"process_name": "string"}
    dangerous = True # Could close unsaved work
    
    def execute(self, process_name):
        res = os.system(f"taskkill /IM {process_name} /F")
        return "Application closed successfully." if res == 0 else f"Failed to close {process_name}."

class ScreenshotTool(FridayTool):
    name = "take_screenshot"
    description = "Captures the user's primary monitor display state to the disk."
    schema = {}
    dangerous = False
    
    def execute(self):
        filename = "friday_vision_cache.png"
        ImageGrab.grab().save(filename)
        return f"Visual array captured successfully and saved as {filename}."

# ================================
# 🦾 PHYSICAL AUTOMATION & MEDIA
# ================================
class MouseControlTool(FridayTool):
    name = "control_mouse"
    description = "Moves the mouse to an absolute (X,Y) pixel and/or clicks."
    schema = {"x": "int", "y": "int", "click": "boolean"}
    dangerous = False
    
    def execute(self, x, y, click):
        screen_w, screen_h = pyautogui.size()
        if x > screen_w or x < 0 or y > screen_h or y < 0:
            return f"Coordinates ({x},{y}) out of physical bounds ({screen_w}x{screen_h})"
            
        pyautogui.moveTo(x, y, duration=0.25)
        if click:
            pyautogui.click()
            return f"Mouse moved to {x},{y} and executed left-click."
        return f"Mouse hovered exactly at {x},{y}."

class KeyboardTypeTool(FridayTool):
    name = "keyboard_type"
    description = "Takes control of the user's physical keyboard to type out strings automatically."
    schema = {"text": "string"}
    dangerous = False
    
    def execute(self, text):
        pyautogui.write(text, interval=0.01)
        return "Typed phrase successfully via PyAutoGUI."

class MediaControlTool(FridayTool):
    name = "media_control"
    description = "Controls multimedia output globally."
    schema = {"action": "playpause OR volumeup OR volumedown OR volumemute"}
    dangerous = False
    
    def execute(self, action):
        keys = ["playpause", "volumeup", "volumedown", "volumemute"]
        if action in keys:
            # Often needs multple taps for volume to be noticeable
            repeats = 5 if 'volume' in action and 'mute' not in action else 1
            for _ in range(repeats):
                pyautogui.press(action)
            return f"Media macro '{action}' fired successfully against Windows host."
        return f"Invalid macro: {action}"

# ================================
# 🧠 DYNAMIC SCRIPT EXECUTION
# ================================
class PythonExecutionTool(FridayTool):
    name = "run_python_script"
    description = "Compiles and executes pure Python source code in the host memory. Used for dynamic math, algorithms, or APIs."
    schema = {"code": "valid python string"}
    dangerous = True # Extreme remote code execution risk
    
    def execute(self, code):
        try:
            # Safely capture stdout
            import io
            import contextlib
            output_capture = io.StringIO()
            with contextlib.redirect_stdout(output_capture):
                exec(code)
            return f"Script Output: {output_capture.getvalue()}"
        except Exception as e:
            return f"Python Execution Exception: {e}"


# ================================
# 🗄️ REGISTRY INITIALIZATION
# ================================
class ToolRegistry:
    def __init__(self):
        self.tools = {}
        self._load_defaults()
        
    def _load_defaults(self):
        """Instantiate and load all native classes globally into Friday's brain"""
        tool_classes = [
            SystemInfoTool(), PowerStateTool(), WebSearchTool(), 
            OpenBrowserSearchTool(), FileOpsTool(), OpenApplicationTool(),
            CloseApplicationTool(), ScreenshotTool(), MouseControlTool(),
            KeyboardTypeTool(), MediaControlTool(), PythonExecutionTool()
        ]
        for t in tool_classes:
            self.tools[t.name] = t
            
    def get_tool(self, name):
        return self.tools.get(name)

    def print_llm_schema(self):
        """Generates the massive text block dynamically instructing the ReAct loop"""
        lines = []
        for name, instance in self.tools.items():
            schema_str = json.dumps(instance.schema)
            warn = " [DANGEROUS: REQUIRES APPROVAL]" if instance.dangerous else ""
            lines.append(f"- {name}: {instance.description} | Input: {schema_str}{warn}")
        return "\n".join(lines)
