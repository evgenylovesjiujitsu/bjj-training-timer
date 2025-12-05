import tkinter as tk
from tkinter import ttk
import json
import os
from pathlib import Path
import threading
import platform

# Cross-platform sound support
if platform.system() == 'Darwin':  # macOS
    import subprocess
elif platform.system() == 'Windows':
    import winsound


class BJJTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("BJJ Training Timer")
        self.root.geometry("500x600")
        self.root.resizable(False, False)

        # Timer state
        self.is_running = False
        self.is_paused = False
        self.current_round = 0
        self.is_rest = False
        self.remaining_seconds = 0
        self.timer_thread = None

        # Config file path
        self.config_file = Path.home() / '.bjj_timer_config.json'

        # Load settings
        self.load_settings()

        # Build UI
        self.create_widgets()

    def load_settings(self):
        """Load settings from config file or use defaults"""
        defaults = {
            'round_duration': 5,
            'rest_duration': 1,
            'num_rounds': 5
        }

        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    settings = json.load(f)
                    self.round_duration = settings.get('round_duration', defaults['round_duration'])
                    self.rest_duration = settings.get('rest_duration', defaults['rest_duration'])
                    self.num_rounds = settings.get('num_rounds', defaults['num_rounds'])
            except:
                self.round_duration = defaults['round_duration']
                self.rest_duration = defaults['rest_duration']
                self.num_rounds = defaults['num_rounds']
        else:
            self.round_duration = defaults['round_duration']
            self.rest_duration = defaults['rest_duration']
            self.num_rounds = defaults['num_rounds']

    def save_settings(self):
        """Save current settings to config file"""
        settings = {
            'round_duration': self.round_duration,
            'rest_duration': self.rest_duration,
            'num_rounds': self.num_rounds
        }
        with open(self.config_file, 'w') as f:
            json.dump(settings, f)

    def create_widgets(self):
        """Create all UI elements"""
        # Settings Frame
        settings_frame = ttk.LabelFrame(self.root, text="Settings", padding=20)
        settings_frame.pack(pady=20, padx=20, fill='x')

        # Round duration
        ttk.Label(settings_frame, text="Round Duration (min):").grid(row=0, column=0, sticky='w', pady=5)
        self.round_entry = ttk.Entry(settings_frame, width=10)
        self.round_entry.insert(0, str(self.round_duration))
        self.round_entry.grid(row=0, column=1, padx=10)

        # Rest duration
        ttk.Label(settings_frame, text="Rest Duration (min):").grid(row=1, column=0, sticky='w', pady=5)
        self.rest_entry = ttk.Entry(settings_frame, width=10)
        self.rest_entry.insert(0, str(self.rest_duration))
        self.rest_entry.grid(row=1, column=1, padx=10)

        # Number of rounds
        ttk.Label(settings_frame, text="Number of Rounds:").grid(row=2, column=0, sticky='w', pady=5)
        self.rounds_entry = ttk.Entry(settings_frame, width=10)
        self.rounds_entry.insert(0, str(self.num_rounds))
        self.rounds_entry.grid(row=2, column=1, padx=10)

        # Display Frame
        display_frame = tk.Frame(self.root, bg='#2ecc71', relief='ridge', borderwidth=3)
        display_frame.pack(pady=20, padx=20, fill='both', expand=True)

        # Status label
        self.status_label = tk.Label(display_frame, text="READY",
                                     font=('Arial', 24, 'bold'),
                                     bg='#2ecc71', fg='white')
        self.status_label.pack(pady=20)

        # Round counter
        self.round_label = tk.Label(display_frame, text="Round 0 / 0",
                                    font=('Arial', 18),
                                    bg='#2ecc71', fg='white')
        self.round_label.pack(pady=10)

        # Timer display
        self.timer_label = tk.Label(display_frame, text="00:00",
                                    font=('Arial', 72, 'bold'),
                                    bg='#2ecc71', fg='white')
        self.timer_label.pack(pady=30)

        self.display_frame = display_frame

        # Control Buttons Frame
        button_frame = ttk.Frame(self.root)
        button_frame.pack(pady=20)

        self.start_btn = ttk.Button(button_frame, text="Start",
                                    command=self.start_timer, width=12)
        self.start_btn.grid(row=0, column=0, padx=5)

        self.pause_btn = ttk.Button(button_frame, text="Pause",
                                    command=self.pause_timer, width=12, state='disabled')
        self.pause_btn.grid(row=0, column=1, padx=5)

        self.reset_btn = ttk.Button(button_frame, text="Reset",
                                    command=self.reset_timer, width=12)
        self.reset_btn.grid(row=0, column=2, padx=5)

    def update_display(self):
        """Update timer display"""
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        self.timer_label.config(text=f"{minutes:02d}:{seconds:02d}")

        if self.is_rest:
            self.status_label.config(text="REST")
            self.display_frame.config(bg='#2ecc71')
            self.status_label.config(bg='#2ecc71')
            self.round_label.config(bg='#2ecc71')
            self.timer_label.config(bg='#2ecc71')
        else:
            self.status_label.config(text="SPARRING")
            self.display_frame.config(bg='#e74c3c')
            self.status_label.config(bg='#e74c3c')
            self.round_label.config(bg='#e74c3c')
            self.timer_label.config(bg='#e74c3c')

        self.round_label.config(text=f"Round {self.current_round} / {self.num_rounds}")

    def play_beep(self, duration=500, frequency=1000):
        """Play sound notification (cross-platform)"""
        try:
            if platform.system() == 'Darwin':  # macOS
                # Use afplay with system beep
                subprocess.run(['afplay', '/System/Library/Sounds/Ping.aiff'],
                               check=False, capture_output=True)
            elif platform.system() == 'Windows':
                winsound.Beep(frequency, duration)
            else:  # Linux
                # Try to use beep command or system bell
                os.system('echo -e "\a"')
        except:
            # Silent fallback
            pass

    def start_timer(self):
        """Start the training timer"""
        try:
            # Update settings from entries
            self.round_duration = int(self.round_entry.get())
            self.rest_duration = int(self.rest_entry.get())
            self.num_rounds = int(self.rounds_entry.get())
            self.save_settings()
        except ValueError:
            return

        if not self.is_running:
            self.is_running = True
            self.is_paused = False
            self.current_round = 1
            self.is_rest = False
            self.remaining_seconds = self.round_duration * 60

            # Update UI
            self.start_btn.config(state='disabled')
            self.pause_btn.config(state='normal', text='Pause')
            self.round_entry.config(state='disabled')
            self.rest_entry.config(state='disabled')
            self.rounds_entry.config(state='disabled')

            self.update_display()
            self.play_beep(200, 1000)

            # Start timer thread
            self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
            self.timer_thread.start()

    def run_timer(self):
        """Main timer loop"""
        while self.is_running and self.current_round <= self.num_rounds:
            if not self.is_paused:
                if self.remaining_seconds > 0:
                    self.root.after(0, self.update_display)
                    threading.Event().wait(1)
                    self.remaining_seconds -= 1
                else:
                    # Time's up - switch between sparring and rest
                    if not self.is_rest:
                        # End of sparring round
                        self.play_beep(500, 800)
                        if self.current_round < self.num_rounds:
                            # Start rest period
                            self.is_rest = True
                            self.remaining_seconds = self.rest_duration * 60
                        else:
                            # Training complete
                            self.is_running = False
                            self.root.after(0, self.training_complete)
                            break
                    else:
                        # End of rest period
                        self.play_beep(200, 1000)
                        self.is_rest = False
                        self.current_round += 1
                        self.remaining_seconds = self.round_duration * 60
            else:
                threading.Event().wait(0.1)

    def pause_timer(self):
        """Pause/Resume timer"""
        if self.is_running:
            self.is_paused = not self.is_paused
            if self.is_paused:
                self.pause_btn.config(text='Resume')
            else:
                self.pause_btn.config(text='Pause')

    def reset_timer(self):
        """Reset timer to initial state"""
        self.is_running = False
        self.is_paused = False
        self.current_round = 0
        self.is_rest = False
        self.remaining_seconds = 0

        # Update UI
        self.start_btn.config(state='normal')
        self.pause_btn.config(state='disabled', text='Pause')
        self.round_entry.config(state='normal')
        self.rest_entry.config(state='normal')
        self.rounds_entry.config(state='normal')

        self.status_label.config(text="READY")
        self.round_label.config(text=f"Round 0 / 0")
        self.timer_label.config(text="00:00")
        self.display_frame.config(bg='#2ecc71')
        self.status_label.config(bg='#2ecc71')
        self.round_label.config(bg='#2ecc71')
        self.timer_label.config(bg='#2ecc71')

    def training_complete(self):
        """Called when training session is complete"""
        self.play_beep(1000, 1500)
        self.status_label.config(text="COMPLETE!")
        self.start_btn.config(state='normal')
        self.pause_btn.config(state='disabled')
        self.round_entry.config(state='normal')
        self.rest_entry.config(state='normal')
        self.rounds_entry.config(state='normal')


if __name__ == "__main__":
    root = tk.Tk()
    app = BJJTimer(root)
    root.mainloop()