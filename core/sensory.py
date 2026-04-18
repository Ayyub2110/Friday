import threading
import time

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

class FridayGlobalState:
    loop_cancel_signal = False
    autonomous_state = False

state = FridayGlobalState()

class FridaySenseEngine:
    """Manages Phase 1 and Phase 7 Sensory integrations natively."""
    def __init__(self, config):
        self.config = config
        self.engine = pyttsx3.init() if pyttsx3 else None
        
        if self.engine:
            self.engine.setProperty('rate', config.get("personality", {}).get("voice_rate_speed", 180))
            for v in self.engine.getProperty('voices'):
                if "Zira" in v.name or "Female" in v.name:
                    self.engine.setProperty('voice', v.id)
                    break
                    
        self.is_speaking = False
        self._int_flag = False

    def trigger_biological_interrupt(self):
        """Hardware Hook: Mimics Phase 1 'Double Clap' / 'Closed Fist'"""
        self._int_flag = True
        state.loop_cancel_signal = True

    def voice_speak(self, text, block=False):
        if not self.engine: return
        
        if self.is_speaking: self.trigger_biological_interrupt()
        
        def run_thread(str_in):
            self.is_speaking = True
            self._int_flag = False
            for chunk in [s for s in str_in.replace('!', '.').split('.') if s.strip()]:
                if self._int_flag: break
                try:
                    self.engine.say(chunk)
                    self.engine.runAndWait()
                except: pass
            self.is_speaking = False
            
        t = threading.Thread(target=run_thread, args=(text,), daemon=True)
        t.start()
        if block: t.join()
