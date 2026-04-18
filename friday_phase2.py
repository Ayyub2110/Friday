import json
import time
from datetime import datetime, timedelta
from collections import deque
import re

class FridayContextFusion:
    def __init__(self, time_window_seconds=2.0):
        # Queues for asynchronous temporal alignment
        self.voice_queue = []
        self.gesture_queue = []
        self.alignment_window = timedelta(seconds=time_window_seconds)
        
        # Final fused context queue for Phase 3 
        # deque(maxlen=100) ensures we don't leak memory locally over weeks
        self.context_memory = deque(maxlen=100)
        self.save_file = "friday_brain_context.json"

    def ingest_phase1_json(self, phase1_output):
        """
        Directly imports the unified JSON emitted by friday_phase1.py!
        Since Phase 1 naturally hooks the gesture to the end of the voice clip,
        we can instantly fuse it without temporal waiting.
        """
        voice = phase1_output.get("voice_text", "")
        gesture = phase1_output.get("gesture", "none")
        timestamp = phase1_output.get("timestamp", datetime.now().isoformat())
        
        return self._fuse_and_save(voice, gesture, timestamp)

    def ingest_async_stream(self, data_type, value, timestamp_str=None):
        """
        Independent Stream Alignment: 
        Takes separated stream inputs from an unlinked mic and camera, and 
        aligns them if they occur within 2 seconds of each other.
        """
        if timestamp_str is None:
            timestamp_str = datetime.now().isoformat()
        dt_obj = datetime.fromisoformat(timestamp_str)
        
        if data_type == "voice":
            self.voice_queue.append({"val": value, "time": dt_obj})
        elif data_type == "gesture":
            self.gesture_queue.append({"val": value, "time": dt_obj})
            
        return self._try_temporal_alignment()

    def _try_temporal_alignment(self):
        """Attempts to align separated voice/gesture events within the 2-second time window."""
        results = []
        # Voice is the primary driver of intent
        while self.voice_queue:
            v_event = self.voice_queue[0]
            matched_gesture = "none"
            match_index = -1
            
            # Look for the closest gesture within the +/- 2s boundary
            for i, g_event in enumerate(self.gesture_queue):
                time_diff = abs((v_event["time"] - g_event["time"]).total_seconds())
                if time_diff <= self.alignment_window.total_seconds():
                    matched_gesture = g_event["val"]
                    match_index = i
                    break 
                    
            if match_index != -1: 
                # Found a temporal match! Align and fuse.
                self.voice_queue.pop(0)
                # clear older unused gestures so memory stays clean
                self.gesture_queue = self.gesture_queue[match_index+1:]
                results.append(self._fuse_and_save(v_event["val"], matched_gesture, v_event["time"].isoformat()))
            else:
                # Fallback handler: Voice has been waiting LONGER than 2 seconds with no camera input
                if datetime.now() - v_event["time"] > self.alignment_window:
                    self.voice_queue.pop(0)
                    results.append(self._fuse_and_save(v_event["val"], "none", v_event["time"].isoformat()))
                else:
                    # Time window is still open, wait for more camera frames
                    break 
        return results

    def _fuse_and_save(self, voice_text, gesture, timestamp):
        """
        Intelligent Local NLP Fusion Logic: 
        Builds a rich deterministic user_intent by combining speech rules and visual state.
        """
        voice_lower = voice_text.lower().strip()
        
        # Phase missing input defaults
        intent = voice_text
        confidence = 0.70
        
        if not voice_lower and gesture in ["none", "unknown"]:
            return {} # Background noise / nothing meaningful 
            
        if not voice_lower and gesture not in ["none", "unknown"]:
            intent = f"Silent physical operation: user is {gesture}"
            confidence = 0.50
            
        # -- 🧠 Intelligent Fusions -----------------------------

        # 1. Spatial Target Selection (Pointing)
        if gesture == "pointing":
            pattern = re.compile(r'\b(that|this|there|it)\b', re.IGNORECASE)
            if pattern.search(voice_lower):
                # NLP replacement: "open that" -> "open the object being pointed at"
                intent = pattern.sub("the object being pointed at", voice_lower)
                confidence = 0.95
            else:
                intent = f"{voice_text} (Targeted to area being pointed at)"
                confidence = 0.85

        # 2. Halt / Scroll / Area Operations (Open Palm)
        elif gesture == "open_palm":
            if any(word in voice_lower for word in ["stop", "pause", "halt", "wait", "hold", "nevermind"]):
                intent = "System Operation Hard Stop / Halt manual override"
                confidence = 0.99
            elif "scroll" in voice_lower or "pan" in voice_lower:
                direction = "down" if "down" in voice_lower else "up" if "up" in voice_lower else "across"
                intent = f"Scroll the current window {direction}"
                confidence = 0.92
            else:
                intent = f"{voice_text} (Broad workspace application/focus)"
                confidence = 0.80

        # 3. Grabbing / Moving (Closed Fist)
        elif gesture == "closed_fist":
            if any(word in voice_lower for word in ["move", "grab", "drag", "take"]):
                intent = f"Drag and drop physical item: '{voice_text}'"
                confidence = 0.96
            else:
                intent = f"Apply rigid/grip action: {voice_text}"
                confidence = 0.82

        # 4. Binary Affirmation / Execution (Thumbs Up)
        elif gesture == "thumb_up":
            if any(word in voice_lower for word in ["yes", "confirm", "do it", "agree", "correct", "proceed"]):
                intent = "Explicit user confirmation / Execution authorized."
                confidence = 0.98
            else:
                intent = f"{voice_text} (Added confirmation override priority)"
                confidence = 0.88

        # 5. Binary Rejection (Thumbs Down)
        elif gesture == "thumb_down":
            if any(word in voice_lower for word in ["no", "cancel", "wrong", "stop"]):
                intent = "Explicit user rejection / Operation cancelled."
                confidence = 0.98

        # -- Pack Phase 2 Rich Context Dictionary --
        rich_context = {
            "user_intent": intent,
            "voice_text": voice_text,
            "gesture": gesture,
            "confidence_score": round(confidence, 2),
            "timestamp": timestamp
        }
        
        # Save state: Push to memory deque, then serialize locally for Phase 3 consumption
        self.context_memory.append(rich_context)
        try:
            with open(self.save_file, "w") as f:
                json.dump(list(self.context_memory), f, indent=4)
        except IOError as e:
            print(f"Warning: Missing OS write permissions for {self.save_file}")
            
        return rich_context


# ==========================================
# --- MODULE INDEPENDENT TESTING MAIN ---
# ==========================================
if __name__ == "__main__":
    fusion_engine = FridayContextFusion(time_window_seconds=2.0)
    
    print("""
    =======================================
      FRIDAY OS: PHASE 2 - CONTEXT FUSION  
    ======================================= 
    """)
    
    # Example Phase 1 Inputs demonstrating NLP matching conflicts and fusions
    phase1_mock_outputs = [
        {"voice_text": "open that browser immediately", "gesture": "pointing"},
        {"voice_text": "scroll down please", "gesture": "open_palm"},
        {"voice_text": "stop all operations", "gesture": "open_palm"},
        {"voice_text": "grab this to my desktop", "gesture": "closed_fist"},
        {"voice_text": "yes, do it", "gesture": "thumb_up"},
        {"voice_text": "what is the weather currently", "gesture": "none"}
    ]
    
    for count, test_input in enumerate(phase1_mock_outputs, 1):
        test_input["timestamp"] = datetime.now().isoformat()
        
        print(f"[{count}] RAW PHASE 1 EVENT:")
        print(f"    🎙️ Voice : '{test_input['voice_text']}'")
        print(f"    🖐️ Gesture : '{test_input['gesture']}'")
        
        # Run Fusion
        result_context = fusion_engine.ingest_phase1_json(test_input)
        
        print(f"    🧠 FUSED INTENT : {result_context['user_intent']}")
        print(f"    📊 CONFIDENCE   : {result_context['confidence_score']}")
        print("-" * 55)
        
    print(f"\n[SUCCESS] Memory context state serialized locally to '{fusion_engine.save_file}' ! Ready for Phase 3.")
