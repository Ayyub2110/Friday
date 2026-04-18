# Friday OS 

Friday is a fully local, offline, multimodal AI agent explicitly designed to act as your ultimate personal assistant (a parallel to Tony Stark's Friday). Operating 100% on your internal hardware using `llama3.1` via Ollama, Friday protects your data, costs absolutely 0 API fees, and possesses an advanced 7-tier cognitive architecture.

## Installation Architecture

Friday requires absolutely zero external API keys.

1. **Download Ollama:** Install the [Ollama Framework](https://ollama.com/) natively to your PC.
2. **Setup Pip:**
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: If Windows fails to compile PyAudio, install it via: `pip install pipwin && pipwin install pyaudio`)*
3. **Run 1-Click Environment:** Open `start_friday.bat` locally.

## Project Structure (7 Phases)

- `friday.py`: The Rich Application Terminal coordinating concurrent threads.
- `core/sensory.py` *(Phase 1 & 7)*: Connects to your native Camera and Microphones capturing hand gestures and amplitudes. Monitors acoustic Double-Claps for logical overrides. Also drives Friday's biological TTS Voice Engine.
- `core/memory.py` *(Phase 5 & 3)*: Tracks conversations inside locally relational SQLite, applies high-loss Deep Q-Learning Reinforcement arrays directly from user voice feedback, and saves concepts semantically into ChromaDB!
- `core/brain.py` *(Phase 2 & 6)*: Parses fused pointing + speech variables, extracting Intents, running ReAct agent trees, and supporting background Autonomy Daemons monitoring CPU/RAM thresholds while you ignore it.
- `core/tools.py` *(Phase 4)*: Extremely modular tool mapping. To inject a new tool into Friday's brain, simply add a subclass!

## How To Operate Friday
- **Trigger**: Speak loudly or lightly CLAP your hands near your mic. Speak naturally (e.g., *"Friday, pull up google"*). 
- **Physical Integration**: Point at standard screen sections and say *"that"*.
- **Hardware Interrupt / Emergency Halt**: If Friday begins to do something incorrect, **clap twice** quickly or show the camera a **Closed Fist**. The physical logic loops cut globally.
- **Go Autonomous**: Pass the voice command *"Go Autonomous"*; Friday will quietly analyze your system health implicitly in the background without needing prompts.
