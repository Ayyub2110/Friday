import json
import threading
import sys
import time

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.prompt import Prompt
    from core.sensory import FridaySenseEngine, state
    from core.brain import FridayAgenticBrain, AutonomousMonitor
except ImportError:
    print("Fatal Boot Failure: Requirements not fulfilled. Run 'pip install -r requirements.txt'")
    sys.exit(1)

console = Console()

class FridayApexEnvironment:
    def __init__(self):
        console.print(Panel(
            "[bold cyan]FRIDAY OS[/bold cyan]: Ultimate 7-Phase Cognitive Agent\n"
            "[dim]- Asynchronous PyAudio/MediaPipe Vision Hooks\n"
            "- Multi-thread Interrupts & Local Native Execution\n"
            "- Persistent ReAct Agent & Autonomous Hardware Interplay[/dim]",
            title="SYSTEM INITIALIZATION", title_align="left", border_style="cyan"
        ))
        
        with open("config.json", "r") as f:
            self.config = json.load(f)
            
        self.io = FridaySenseEngine(self.config)
        self.brain = FridayAgenticBrain(self.config, self.io)
        self.autonomy = AutonomousMonitor(self.brain)
        
        # Start Phase 6 Daemon Loop seamlessly
        threading.Thread(target=self.autonomy.loop_daemon, daemon=True).start()
        
        self.io.voice_speak("Friday OS deployed completely offline.")

    def run_cli_loop(self):
        while True:
            try:
                console.print(Panel("[italic]Provide string OR invoke predefined triggers like 'go autonomous', 'pause', 'override'[/italic]", border_style="dim"))
                cmd = Prompt.ask("\n[bold green]Command Input[/bold green]").strip()
                cmd_lower = cmd.lower()
                
                if cmd_lower in ["exit", "quit", "shutdown"]:
                    self.io.voice_speak("Powering down infrastructure.")
                    break
                    
                # Phase 6 Triggers
                if "go autonomous" in cmd_lower:
                    state.autonomous_state = True
                    console.print("[bold green]BACKGROUND AUTONOMY DAEMON ENGAGED.[/bold green]")
                    continue
                elif "pause" in cmd_lower:
                    state.autonomous_state = False
                    console.print("[dim yellow]BACKGROUND AUTONOMY PAUSED.[/dim yellow]")
                    continue
                    
                # Phase 1 / Phase 7 Interrupt Overrides via physical keyboard CLI mapping
                if "override" in cmd_lower or "clap" in cmd_lower:
                    console.print("[bold red]🚨 MANUAL OVERRIDE INITIATED[/bold red]")
                    self.io.trigger_biological_interrupt()
                    continue
                    
                # Execute Mission Process!
                console.print("\n[bold magenta]Processing ReAct Agent Array...[/bold magenta]")
                final_res, tool_trace = self.brain.process_react_sequence(cmd, "none")
                
                # Phase 5 Reinforcement Feedback Engine (GUI)
                if tool_trace and final_res != "ABORTED":
                    console.print(f"\n[cyan][RL Q-Node][/cyan] Tools invoked: {tool_trace}")
                    val = Prompt.ask("[italic dim]Did this properly execute the intent?[/italic dim] (y/n/skip)", choices=["y", "n", "skip", ""]).lower()
                    if val in ['y', 'n']:
                        self.brain.db.apply_rl_reward(cmd, tool_trace, val)
                        console.print("[bold green]Q-Table Policy Updated Locally![/bold green]")
                
            except KeyboardInterrupt:
                self.io.voice_speak("Shutting down.", block=True)
                break

if __name__ == "__main__":
    app = FridayApexEnvironment()
    app.run_cli_loop()
