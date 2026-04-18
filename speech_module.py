import pyttsx3
import threading

class FridayVoice:
    """
    Manages Friday's organic TTS Persona and asynchronous speech cancellations.
    Built completely independently to prevent GUI/Terminal locking while audio plays.
    """
    def __init__(self):
        try:
            self.engine = pyttsx3.init()
            
            # Identity Tuning -> Prioritize female AI voice native to Windows OS
            voices = self.engine.getProperty('voices')
            for voice in voices:
                if "Zira" in voice.name or "Female" in voice.name or "Hazel" in voice.name:
                    self.engine.setProperty('voice', voice.id)
                    break
                    
            self.engine.setProperty('rate', 175) # Swift, professional conversational pacing
            self.is_speaking = False
            self._interrupt_flag = False
            self.available = True
        except Exception:
            self.available = False
            print("[WARN] Voice OS dependencies unmounted. Falling back to text mode.")

    def interrupt(self):
        """Throws a signal to force the voice feed to dump current chunk queues."""
        self._interrupt_flag = True

    def _speak_thread(self, audio_text: str):
        self.is_speaking = True
        self._interrupt_flag = False
        
        # Cutting text into logical sentence chunks guarantees rapid interrupt execution
        # (Windows SAPI5 blocks thread stops natively, so shorter chunks = faster termination)
        blocks = [s for s in audio_text.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        
        for block in blocks:
            if self._interrupt_flag:
                print(" [🗣️ Audio Feed Forcebly Interrupted...]")
                break
                
            try:
                self.engine.say(block.strip())
                self.engine.runAndWait()
            except Exception:
                pass
                
        self.is_speaking = False
        self._interrupt_flag = False

    def speak(self, text: str, wait=False):
        """Asynchronous execution of speech matching Tony Stark's assistant."""
        print(f"\n🔊 Friday: \"{text}\"")
        
        if not self.available:
            return
            
        if self.is_speaking:
            self.interrupt() 
            
        t = threading.Thread(target=self._speak_thread, args=(text,), daemon=True)
        t.start()
        
        if wait:
            t.join()
