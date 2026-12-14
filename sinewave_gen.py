import customtkinter as ctk
import asyncio
import time
from time import perf_counter_ns
import math
import os
import sys
import comtypes
import ctypes
import subprocess
import json
import numpy as np
from pysinewave import SineWave
from typing import Literal
from pathlib import Path
from PIL import Image
from pycaw.pycaw import AudioUtilities,  IAudioEndpointVolume, IMMDeviceEnumerator, EDataFlow, DEVICE_STATE
from pycaw.constants import CLSID_MMDeviceEnumerator

version = "12/14/2026"
class Tone_Generator():
    def __init__(self):    #Plays a continuous sine wave at the given frequency.0
        self.sinewave_running = False
        self.phase = 0
    async def run_sweep_frequency(self, start_hz: Literal["range 10 to 22000 (float)"], end_hz: Literal["range 10 to 22000 (float)"], num_steps: Literal["frequeny steps (int)"], channel: Literal["l", "r", "lr"], duration: Literal["seconds (float)"]):
        freqs = np.logspace (start=np.log10(start_hz), stop=np.log10(end_hz), num=num_steps, endpoint=True)
        start_pitch = self.frequency_to_pitch(freqs[0])
        target_delay = float(duration / len(freqs))
        delay = target_delay
        try:
            self.sinewave_running = True
            self.sinewave = SineWave(pitch=start_pitch, channels=2, samplerate=44100, channel_side=channel)  # pitch=0 means middle C, but we'll override with frequency
            f = 0
            self.sinewave.play()
            while f < len(freqs) and self.sinewave_running:# Loop with self correcting duration delay
                start_time_sec = time.perf_counter_ns()  / 1000000000
                self.update_sinewave(freqs[f])
                self.sinewave.set_frequency(freqs[f])
                await asyncio.sleep(delay)
                time_now_sec = time.perf_counter_ns()  / 1000000000
                elapsed_sec = time_now_sec - start_time_sec
                delay_diff = abs(elapsed_sec - target_delay)
                delay = target_delay - delay_diff
                time_remaining = int(duration - (abs(target_delay * (0 - f))))  + 1
                app.sweep_duration_lbl.configure(text = (f"Time Remaining = {time_remaining} Seconds"))
                app.freq_now_lbl.configure(text = f"Freq: {round(freqs[f],2)}")
                app.sweep_duration.set(time_remaining)
                app.update_idletasks()
                f += 1
            app.stop_gen()    
            app.sweep_duration_lbl.configure(text = (f"Sweep Duration = {duration} Seconds"))
            app.sweep_duration.set(duration)
            app.update_idletasks()
        except Exception as e:
            app.stop_gen()
            app.sweep_duration_lbl.configure(text = (f"Sweep Duration = {duration} Seconds"))
            app.sweep_duration.set(duration)
            app.update_idletasks()
    async def run_single_frequency(self, freq_hz: Literal["range 20 to 22000"], channel: Literal["l", "r", "lr"], duration: Literal["seconds"]):    #Plays a continuous sine wave at the given frequency.):
        try:
            self.sinewave_running = True
            wave_pitch = self.frequency_to_pitch(freq_hz)
            self.sinewave = SineWave(pitch=wave_pitch, pitch_per_second=1, decibels=0, decibels_per_second=1000, channels=2, samplerate=44100, channel_side=channel)# l, r, lr
            self.sinewave.set_frequency(freq_hz)
            self.sinewave.play()
            time_now=0
            start_time=perf_counter_ns()
            while self.sinewave_running:
                self.update_sinewave(freq_hz)
                app.update_idletasks()
                await asyncio.sleep(0.001)
                time_now = time.perf_counter_ns()
                elapsed_ns = time_now - start_time
                elapsed_sec = elapsed_ns / 1000000000
                time_remaining = int(duration - elapsed_sec) + 1
                app.freq_duration_lbl.configure(text = (f"Time Remaining = {time_remaining} Seconds"))
                app.freq_duration.set(time_remaining)
                if elapsed_sec >= duration:self.sinewave_running = False
            app.stop_gen()    
            app.freq_duration_lbl.configure(text = (f"Duration = {duration} Seconds"))
            app.freq_duration.set(duration)
            app.update_idletasks()
        except Exception as e:
            app.stop_gen()
            app.freq_duration_lbl.configure(text = (f"Duration = {duration} Seconds"))
            app.freq_duration.set(duration)
            app.update_idletasks()
    def update_sinewave(self, freq):
        app.canvas.delete("all")
        height = app.canvas.winfo_height()
        amplitude = height / 2.2
        width = app.canvas.winfo_width()
        points = []
        K = abs(0.59 / 19980.0)
        frequency = 0.01 - (K * (20 - freq))# Change Frequency Of Sinewave based on Linear Ratio Calculation
        for x in range(int(width)):
            y = (height / 2) + amplitude * math.sin(frequency * x + self.phase)
            points.append((x, y))
        for i in range(len(points)-1):
            app.canvas.create_line(points[i][0], points[i][1],
                            points[i+1][0], points[i+1][1],
                            fill=app.sinewave_color, width=2)
        self.phase += 0.1
        app.update_idletasks()
    def frequency_to_pitch(self, freq_hz):
        # Convert frequency (Hz) to PySineWave pitch value.
        return 9 + 12 * math.log2(freq_hz / 440)
    def pitch_to_frequency(self, pitch):
        # Convert frequency (Hz) to PySineWave pitch value.
        return 440 * 2**((pitch-9)/12)
class rwDialog(ctk.CTkToplevel):
    def __init__(self, parent, style: Literal["msgbox", "entry"], title, prompt, choices=None, 
                 icon: Literal["setup.png","check.png", "cancel.png", "info.png", "question.png", "warning.png"] = None, 
                 init_val=None, min_val=None, max_val=None):
        super().__init__(parent)
        self.style = style
        self.title(title)
        self.prompt = prompt
        self.choices = choices
        self.icon = icon
        self.init_val = init_val
        self.entry_var = ctk.StringVar(value=self.init_val)
        self.min_val = min_val
        self.max_val = max_val
        self.attributes("-topmost", True)
        self.grab_set()
        try:
            if App.popup_menu.winfo_exists():
                App.popup_menu.withdraw()
        except:pass        
        pgm_path=Path(__file__).parent.absolute()
        self.ico_path=os.path.join(pgm_path, 'sinewave.ico')
        self.after(350, self.wm_iconbitmap, self.ico_path)
        self.update_idletasks()
        self.screen_width = ctypes.windll.user32.GetSystemMetrics(0)
        self.screen_height = ctypes.windll.user32.GetSystemMetrics(1)
        self.min_window = ctypes.windll.user32.GetSystemMetrics(58)
        self.width = int(self.screen_width * 0.35)
        self.height = int(self.screen_height * 0.25)
        self.factor = (Default_DPI / 96.0)  # 96 is standard DPI for 1 point
        self.base_font_size = int(-18 * self.factor)
        self.bind("<Configure>", self.on_resize)
        self._resize_after_id = None
        self.rwDialog_font = ctk.CTkFont(family="Arial", size=self.base_font_size, weight="normal", slant="roman")
        self.result = None
        if self.icon != None:# Widget for the icon
            try:
                base_path = sys._MEIPASS
            except Exception:
                base_path = os.path.abspath(".")                
            self.iconfile=os.path.join(base_path, self.icon)
            if self.iconfile:
                icon_size = self.height * 0.2
                pil_icon = Image.open(self.iconfile)
                ctk_image = ctk.CTkImage(light_image=pil_icon, dark_image=pil_icon, size=(icon_size, icon_size)) 
                self.icon_label = ctk.CTkLabel(self, image=ctk_image, text="")
                self.icon_label.pack(expand=True, pady=(5, 0))
        self.label = ctk.CTkLabel(self, text=prompt, font=self.rwDialog_font, anchor="w", justify="left")# Widgets for the dialog
        self.label.pack(pady=(10, 10))
        if self.style == "entry": 
            if self.choices is not None:
                if type(self.choices)==list:# List
                    self.cbo_frame = ctk.CTkFrame(self)
                    self.cbo_frame.pack(fill= "x", expand=True, padx=(20, 20))
                    self.combobox = ctk.CTkComboBox(self.cbo_frame, values=self.choices, font=self.rwDialog_font, command=self.on_select,
                                                    justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
                    self.combobox.pack(fill= "x", expand=True, padx=(0, 0))
                    self.combobox.focus_set() # Set focus to the entry widget
                    self.combobox.bind("<ButtonRelease-1>", self.on_mouse_release)
                    menu = self.combobox._dropdown_menu
                    menu.configure(font = self.rwDialog_font)  # set dropdown font size
                    if init_val!= None: 
                        self.combobox.set(init_val)
                    self.combobox.update_idletasks()
                else:# String
                    self.entry_var.set(self.choices)
                    self.entry = ctk.CTkEntry(master=self, textvariable=self.entry_var, justify="center", font=self.rwDialog_font)
                    self.entry.pack(fill="x", expand=True, pady=(0, 0), padx=(10, 10))
                    self.entry.focus_set() # Set focus to the entry widget
                    self.entry.update_idletasks()
            else:
                self.entry = ctk.CTkEntry(self, textvariable=self.entry_var, font=self.rwDialog_font)
                self.entry.pack(pady=(0, 5), expand=True)
                self.entry.focus_set() # Set focus to the entry widget
                self.entry.update_idletasks()
        self.button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.button_frame.pack(pady=10, expand=True)
        Language = "English"  # Default language
        if Language == "English": 
            txt1 = "OK"
            txt2 = "Cancel" 
        elif Language == 'Spanish': 
            txt1 = "Vale"
            txt2 = "Cancelar"
        else:# No Language Selected    
            txt1 = "OK"
            txt2 = "Cancel" 
        self.ok_button = ctk.CTkButton(self.button_frame, text=txt1, font=self.rwDialog_font, command=self.on_ok)
        self.ok_button.pack(side="left", padx=(10, 30), expand=True)
        self.cancel_button = ctk.CTkButton(self.button_frame, text=txt2, font=self.rwDialog_font, command=self.on_cancel)
        self.cancel_button.pack(side="right", padx=(30, 10), expand=True)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.update_idletasks()
        self.required_height = self.winfo_reqheight()
        self.x = int((self.screen_width / 2) - (self.width / 2))
        self.y = int((self.screen_height / 2) - (self.required_height / 2))
        self.geometry(f"{self.width}x{self.required_height}+{self.x}+{self.y}")
        self.update_idletasks()
        parent.wait_window(self)
    def on_resize(self, event):
        if self._resize_after_id:# Debounce the Resize handler
            self.after_cancel(self._resize_after_id)
        self._resize_after_id = self.after(100, self.handle_resize)                    
    def handle_resize(self):
        try:# Update Font Size And Icon Image    
            width = self.winfo_width()
            scale_w = width / self.width
            height = self.winfo_height()
            scale_h = height / self.required_height
            scale = min(scale_w, scale_h)  # Keep proportions
            font_size = int(self.base_font_size * scale)
            self.rwDialog_font.configure(size=font_size)
            icon_size = (self.height * 0.2) * scale
            pil_icon = Image.open(self.iconfile)
            ctk_image = ctk.CTkImage(light_image=pil_icon, dark_image=pil_icon, size=(icon_size, icon_size)) 
            self.icon_label.configure(image=ctk_image, size=(icon_size, icon_size))
        except Exception:
            return
    def on_ok(self):
        self.grab_release()
        if self.style == "entry":
            if self.choices is not None:
                if type(self.choices)==list:
                    self.result = self.combobox.get()
                else: 
                    self.result = self.entry_var.get()
            else:self.result = self.entry_var.get()
        else:self.result = self.ok_button.cget("text")           
        self.destroy() # Close the dialog
        self.update_idletasks()
        return self.result    
    def on_cancel(self):
        self.update_idletasks()
        self.grab_release()
        self.result = None
        self.destroy() # Close the dialog
        return self.result
    def on_mouse_release(self, event):
        self.update_idletasks()
    def on_select(self, choice):
        self.on_ok()                
class RoundedDoubleVar(ctk.DoubleVar):
    def set(self, value):
        try:
            # Ensure value is numeric and round to 2 decimals
            rounded_value = np.round(float(value), 2)
            super().set(rounded_value)
        except (ValueError, TypeError):
            # If invalid input, default to 0.00
            super().set(0.00)
    def get(self):
        # Always return as float rounded to 2 decimals
        return np.round(float(super().get()), 2)
class App(ctk.CTk):#CustomTkinter window controlled by asyncio instead of mainloop().
    def __init__(self):
        super().__init__()
        self.svv_resources = self.resource_path("soundvolumeview\\bin")
        self.soundvolumeview_path=os.path.join(self.svv_resources,"SoundVolumeView.exe")
        self.output_devices = []
        self.devices = []
        self.commands = []
        self.screen_width = ctypes.windll.user32.GetSystemMetrics(0)
        self.screen_height = ctypes.windll.user32.GetSystemMetrics(1)
        self.loop = asyncio.new_event_loop()# Timer Loop
        self.user=os.getlogin()
        self.title_txt=[f"{self.user}'s Audio Tone Generator:", f" Version: {version}"]
        self.title(self.title_txt[0] + self.title_txt[1].rjust(40+len(self.title_txt[1])))
        self.configure(fg_color=("#00416a","#555555"))
        self.wm_attributes("-topmost",True)
        self.protocol("WM_DELETE_WINDOW", self.sinewave_destroy)
        self.resizable(True, True)
        self.bind("<Configure>", self.on_resize)
        self._resize_after_id = None
        pgm_path=Path(__file__).parent.absolute()
        self.ico_path=os.path.join(pgm_path, 'sinewave.ico')
        self.iconbitmap(default=self.ico_path)# self.and children
        self.iconbitmap(self.ico_path)
        self.last_geometry=ctk.StringVar(value="")
        global Language
        Language = "English"
        global Default_DPI
        data = self.read_setup()
        if len(data)==1 :# Only Theme Exist Or No DPI
            Default_DPI = self.winfo_fpixels('1i')
            data["1"] = Default_DPI
            with open('Config.json', 'w') as json_file:
                json.dump(data, json_file, indent=4)
            json_file.close()
        else:
            Default_DPI = data["1"]
        self.Theme = ctk.StringVar()        
        self.Volume_Now_Txt=ctk.StringVar()
        self.Volume_Level = ctk.IntVar(value=30)
        self.Audio_Channel = ctk.StringVar(value="lr")
        self.Generator_Type = ctk.StringVar(value="Single Tone Generator")
        self.Frequency = RoundedDoubleVar(value=1000.00)
        self.Frequency_Entry = ctk.StringVar()
        self.Frequency_Entry.trace_add("write",self.on_freq_change)
        self.Frequency_Duration = ctk.IntVar(value=10)
        self.Sweep_Duration = ctk.IntVar(value=10)
        self.From_Freq = RoundedDoubleVar(value=500.00)
        self.From_Freq_Entry = ctk.StringVar(value="500.00")
        self.From_Freq_Entry.trace_add("write",self.on_from_freq_change)
        self.To_Freq = RoundedDoubleVar(value=5000.00)
        self.To_Freq_Entry = ctk.StringVar(value="5000.00")
        self.To_Freq_Entry.trace_add("write",self.on_to_freq_change)
        self.From_Note = ctk.StringVar(value="E")
        self.From_Octave = ctk.IntVar(value=0)
        self.To_Note = ctk.StringVar(value="E")
        self.To_Octave = ctk.IntVar(value=10)
        self.Var_Freq = ctk.BooleanVar(value=True)
        self.Var_Note = ctk.BooleanVar(value=False)
        self.Step = ctk.IntVar(value=200)
        self.sinewave_color = ""
        default_device=AudioUtilities.GetSpeakers()# Initialize Master Volumn Slider
        self.output_devices=[]
        self.active_device=default_device.FriendlyName
        self.interface = default_device.EndpointVolume
        self.init_audio()
        Default_DPI = self.winfo_fpixels('1i')
        std_sizes=[-16, -20, -18]
        self.base_font_sizes = []
        factor = (Default_DPI / 96.0)  # 96 is standard DPI for 1 point
        for f in range(len(std_sizes)):
            self.base_font_sizes.append(int(std_sizes[f] * factor))  # adjust for high‑DPI        
        self.slider_font=ctk.CTkFont(family='Arial', size=self.base_font_sizes[0], weight='normal', slant='italic')# Play List
        self.title_font=ctk.CTkFont(family='Arial', size=self.base_font_sizes[1], weight='normal', slant='italic')# Play List
        self.Octave_Numbers = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10']
        self.notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        self.Octaves = []
        self.Octaves.append([16.35, 17.32, 18.35, 19.45, 20.06, 21.83, 23.12, 24.50, 25.96, 27.50, 29.14, 30.87])
        self.Octaves.append([32.70, 34.65, 36.71, 38.89, 41.20, 43.65, 46.25, 49.00, 51.91, 55.00, 58.27, 61.74])
        self.Octaves.append([65.41, 69.30, 73.42, 77.78, 82.41, 87.31, 92.50, 98.00, 103.83, 110.00, 116.54, 123.47])
        self.Octaves.append([130.81, 138.59, 146.83, 155.56, 164.81, 174.61, 185.00, 196.00, 207.65, 220.00, 233.08, 246.94])
        self.Octaves.append([261.63, 277.18, 293.66, 311.13, 329.63, 349.23, 369.99, 392.00, 415.30, 440.00, 466.16, 493.88])
        self.Octaves.append([523.25, 554.37, 587.33, 622.25, 659.26, 698.46, 739.99, 783.99, 830.61, 880.00, 932.33, 987.77])
        self.Octaves.append([1046.50, 1108.73, 1174.66, 1244.51, 1318.51, 1396.91, 1479.98, 1567.98, 1661.22, 1760.00, 1864.66, 1975.53])
        self.Octaves.append([2093.00, 2217.46, 2349.32, 2489.02, 2637.02, 2793.83, 2959.96, 3135.96, 3322.44, 3520.00, 3729.31, 3951.07])
        self.Octaves.append([4186.01, 4434.92, 4698.64, 4978.03, 5274.04, 5587.65, 5919.91, 6271.93, 6644.88, 7040.00, 7458.62, 7902.13])
        self.Octaves.append([8372.02, 8869.84, 9397.27, 9956.06, 10548.08, 11175.30, 11839.82, 12543.86, 13289.75, 14080.00, 14917.24, 15804.26])
        self.Octaves.append([16744.04, 17739.69, 18794.55, 19912.13, 21096.16, 22350.60, 23679.64, 25087.72, 26579.50, 28160.00, 29834.48, 31608.52])
        self.start_octave = 0
        self.start_index = 0
        self.end_octave = 0
        self.end_index = 0
        # Configure root grid
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        # Configure Top frame grid ---
        self.top_frame = ctk.CTkFrame(self, border_width=3, corner_radius=10)
        self.top_frame.grid_rowconfigure((0, 1, 2, 3, 4), weight=1, uniform="a")
        self.top_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        self.top_frame.grid(row=0, column=0, columnspan=3, sticky="nsew", padx=(10, 10), pady=(5, 5))
        # Configure Left frame grid ---
        self.left_frame = ctk.CTkFrame(self, border_width=3, corner_radius=10)
        self.left_frame.grid_rowconfigure((0, 1, 2, 3, 4, 5), weight=1, uniform="a")
        self.left_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        self.left_frame.grid(row=1, column=0, sticky="nsew", padx=(10, 5), pady=(5, 10))
        # Configure Right frame grid ---
        self.right_frame = ctk.CTkFrame(self, border_width=3, corner_radius=10)
        self.right_frame.grid_rowconfigure((0, 1, 2, 3, 4, 5, 6, 7, 8, 9), weight=1, uniform="a")
        self.right_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        self.right_frame.grid(row=1, column=1, sticky="nsew", padx=(5, 10), pady=(5, 10))
        # Configure start_stop_frame grid ---
        self.start_stop_frame = ctk.CTkFrame(self.top_frame, border_width=0, corner_radius=0)
        self.start_stop_frame.grid_rowconfigure((0), weight=1, uniform="a")
        self.start_stop_frame.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="a")
        self.start_stop_frame.grid(row=4, column=0, columnspan=3, sticky="nsew", padx=(10, 10), pady=(5, 5))
        # Create widgets for top frame
        self.device_lbl = ctk.CTkLabel(self.top_frame, text="Select Output Device",font=self.title_font, corner_radius=10)
        self.device_lbl.grid(row=0, column=0, sticky="new", padx=(10, 5), pady=(5, 0))
        self.audio_devices = ctk.CTkComboBox(self.top_frame, values=self.devices, font=self.slider_font, command=self.select_audio_device,
                                        dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.audio_devices.grid(row=1, column=0, sticky="new", padx=(20, 10), pady=(10, 0))
        self.audio_devices.set(self.active_device)
        self.channel_lbl = ctk.CTkLabel(self.top_frame, text="Select Output Channel",font=self.title_font, corner_radius=10)
        self.channel_lbl.grid(row=0, column=1, sticky="new", padx=(0, 5), pady=(5, 0))
        channel_choices = ["Left Channel", "Right Channel", "Left + Right Channels"]
        self.channels = ctk.CTkComboBox(self.top_frame, values=channel_choices, font=self.slider_font, command=self.on_select_channel, 
                                        dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.channels.grid(row=1, column=1, sticky="new", padx=(10, 10), pady=(10, 0))
        self.channels.set("Left + Right Channels")
        self.generator_lbl = ctk.CTkLabel(self.top_frame, text="Select Output Generator",font=self.title_font, corner_radius=10)
        self.generator_lbl.grid(row=0, column=2, sticky="new", padx=(0, 10), pady=(5, 0))
        generator_choices = ["Single Tone Generator", "Sweep Tone Generator"]
        self.generator = ctk.CTkComboBox(self.top_frame, values=generator_choices, font=self.slider_font, variable=self.Generator_Type, 
                                        dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.generator.grid(row=1, column=2, sticky="new", padx=(10, 20), pady=(10, 0))
        self.volume_lbl = ctk.CTkEntry(self.top_frame, fg_color="transparent", justify="center",state="disabled", border_width=0, 
                                         textvariable=self.Volume_Now_Txt, font=self.slider_font)
        self.volume_lbl.grid(row=2, column=0, columnspan=3, sticky="new", padx=(10, 10), pady=(40, 0))
        self.amp_slider = ctk.CTkSlider(master=self.top_frame, state="normal", variable=self.Volume_Level, from_=0, to=100, 
                                        height=25, button_color="#4cffff", number_of_steps=100, command=self.set_master_volume) 
        self.amp_slider.grid(row=3, column=0, columnspan=3, sticky="new", padx=(20, 20), pady=(0, 0))
        self.canvas = ctk.CTkCanvas(self.start_stop_frame, width=0, height=0, bg=self.frame_fg_colors(), highlightthickness=0)
        self.canvas.grid(row=0, column=0, columnspan=2, rowspan=1, sticky="nsew", padx=(20, 0), pady=(0, 5))
        self.start_btn = ctk.CTkButton(self.start_stop_frame, text="Start", border_width=2, corner_radius=10, font=self.title_font,
                        border_color="black", fg_color=("navy", "navy"), hover_color="#00ced1", text_color="#ffffff",
                        command=lambda:self.start_gen())  
        self.start_btn.grid(row=0, column=2, columnspan=1, sticky="nsew", padx=(30, 30), pady=(0, 5))
        self.stop_btn = ctk.CTkButton(self.start_stop_frame, text="Stop", border_width=2, corner_radius=10, font=self.title_font,
                        border_color="black", fg_color=("navy", "navy"), hover_color="#00ced1", text_color="#ffffff",
                        command=lambda:self.stop_gen())  
        self.stop_btn.grid(row=0, column=3, columnspan=1, sticky="nsew", padx=(60, 20), pady=(0, 5))
        # Create widgets for left frame
        self.single_lbl = ctk.CTkLabel(self.left_frame, text="Single Tone Generator",font=self.title_font, corner_radius=10)
        self.single_lbl.grid(row=0, column=0, columnspan=3, sticky="new", padx=(10, 10), pady=(5, 5))
        self.freq_txt = ctk.CTkLabel(self.left_frame, font=self.slider_font)
        self.freq_txt.grid(row=1, column=0, columnspan=3, sticky="new", padx=(10, 10), pady=(40, 0))
        self.freq_txt.configure(text = (f"Frequency = {self.Frequency.get()} Hertz"))
        self.freq_slider = ctk.CTkSlider(self.left_frame, variable=self.Frequency, button_hover_color="#4cffff", from_=20.00, to=22000.00, 
                                             button_color="#4cffff", height=25, number_of_steps=2198000, command=self.frequency_changed)
        self.freq_slider.grid(row=2, column=0, columnspan=3, sticky="new", padx=(20, 20), pady=(0, 30))
        self.set_freq_lbl = ctk.CTkLabel(self.left_frame, text="Set Frequency", font=self.slider_font, anchor="e")
        self.set_freq_lbl.grid(row=3, column=0, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.freq_entry = ctk.CTkEntry(self.left_frame, justify="center", border_width=1, fg_color="cyan",
                                         textvariable=self.Frequency_Entry, text_color="black", font=self.slider_font)
        self.freq_entry.grid(row=3, column=1, columnspan=1, sticky="ew", padx=(10, 10), pady=(0, 0))
        self.freq_units_lbl = ctk.CTkLabel(self.left_frame, text="Hertz", font=self.slider_font, anchor="w")
        self.freq_units_lbl.grid(row=3, column=2, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.Frequency_Entry.set("1000.00")
        self.freq_duration_lbl = ctk.CTkLabel(self.left_frame, font=self.slider_font)
        self.freq_duration_lbl.grid(row=4, column=0, columnspan=3, sticky="nsew", padx=(20, 20), pady=(40, 0))
        self.freq_duration_lbl.configure(text = (f"Frequency Duration = {self.Frequency_Duration.get()} Seconds"))
        self.freq_duration = ctk.CTkSlider(self.left_frame, variable=self.Frequency_Duration, button_hover_color="#4cffff", from_=1, to=120, 
                                             height=25, number_of_steps=119, command=self.freq_duration_changed)
        self.freq_duration.grid(row=5, column=0, columnspan=3, sticky="new", padx=(20, 20), pady=(0, 0))
        self.sweep_lbl = ctk.CTkLabel(self.right_frame, text="Sweep Tone Generator",font=self.title_font, corner_radius=10)
        self.sweep_lbl.grid(row=0, column=0, columnspan=3, sticky="new", padx=(10, 10), pady=(0, 0))
        self.from_freq_lbl = ctk.CTkLabel(self.right_frame, text="From: Frequency Hz", font=self.slider_font)
        self.from_freq_lbl.grid(row=1, column=0, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.from_entry = ctk.CTkEntry(self.right_frame, justify="center", border_width=1, fg_color="cyan",
                                         textvariable=self.From_Freq_Entry, text_color="black", font=self.slider_font)
        self.from_entry.grid(row=2, column=0, columnspan=1, sticky="new", padx=(20, 10), pady=(0, 0))
        self.from_note_lbl = ctk.CTkLabel(self.right_frame, text="From: Note", font=self.slider_font)
        self.from_note_lbl.grid(row=1, column=1, columnspan=1, sticky="nsew", padx=(10, 10), pady=(5, 5))
        self.from_note_cbo = ctk.CTkComboBox(self.right_frame, values=self.notes, font=self.slider_font, variable=self.From_Note, 
                                        command=self.from_note_to_freq, dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.from_note_cbo.grid(row=2, column=1, sticky="new", padx=(5, 10), pady=(0, 0))
        self.from_octave_lbl = ctk.CTkLabel(self.right_frame, text="From: Octave", font=self.slider_font)
        self.from_octave_lbl.grid(row=1, column=2, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.from_octave_cbo = ctk.CTkComboBox(self.right_frame, values=self.Octave_Numbers, font=self.slider_font, variable=self.From_Octave, 
                                        command=self.from_octave_to_freq, dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.from_octave_cbo.grid(row=2, column=2, sticky="new", padx=(5, 20), pady=(0, 0))
        self.to_freq_lbl = ctk.CTkLabel(self.right_frame, text="To: Frequency Hz", font=self.slider_font)
        self.to_freq_lbl.grid(row=3, column=0, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.to_entry = ctk.CTkEntry(self.right_frame, justify="center", border_width=1, fg_color="cyan",
                                         textvariable=self.To_Freq_Entry, text_color="black", font=self.slider_font)
        self.to_entry.grid(row=4, column=0, columnspan=1, sticky="new", padx=(20, 10), pady=(0, 0))
        self.to_note_lbl = ctk.CTkLabel(self.right_frame, text="To: Note", font=self.slider_font)
        self.to_note_lbl.grid(row=3, column=1, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.to_note_cbo = ctk.CTkComboBox(self.right_frame, values=self.notes, font=self.slider_font, variable=self.To_Note, 
                                        command=self.to_note_to_freq, dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.to_note_cbo.grid(row=4, column=1, sticky="new", padx=(5, 10), pady=(0, 0))
        self.to_octave_lbl = ctk.CTkLabel(self.right_frame, text="To: Octave", font=self.slider_font)
        self.to_octave_lbl.grid(row=3, column=2, columnspan=1, sticky="nsew", padx=(10, 10), pady=(0, 0))
        self.to_octave_cbo = ctk.CTkComboBox(self.right_frame, values=self.Octave_Numbers, font=self.slider_font, variable=self.To_Octave, 
                                        command=self.to_octave_to_freq, dropdown_font=self.slider_font, justify="center", border_width=0, button_color="#1e90ff", button_hover_color="#00ffff") 
        self.to_octave_cbo.grid(row=4, column=2, sticky="new", padx=(5, 20), pady=(0, 0))
        self.freq_chkbox = ctk.CTkCheckBox(self.right_frame, text="Use Frequency", font=self.slider_font, border_width=2,
                                command=self.select_frequency, variable=self.Var_Freq)
        self.freq_chkbox.grid(row=5, column=0, sticky="new", padx=(20, 20), pady=(20, 0))
        self.note_chkbox = ctk.CTkCheckBox(self.right_frame, text="Use Note", font=self.slider_font, border_width=2,
                                command=self.select_note, variable=self.Var_Note)
        self.note_chkbox.grid(row=5, column=1, sticky="new", padx=(40, 0), pady=(20, 0))
        self.freq_now_lbl = ctk.CTkLabel(self.right_frame, text="", font=self.slider_font)
        self.freq_now_lbl.grid(row=5, column=2, columnspan=1, sticky="nsew", padx=(0, 40), pady=(0, 0))
        self.sweep_duration_lbl = ctk.CTkLabel(self.right_frame, font=self.slider_font)
        self.sweep_duration_lbl.grid(row=6, column=0, columnspan=3, sticky="nsew", padx=(20, 20), pady=(20, 0))
        self.sweep_duration_lbl.configure(text = (f"Sweep Duration = {self.Sweep_Duration.get()} Seconds"))
        self.sweep_duration = ctk.CTkSlider(self.right_frame, variable=self.Sweep_Duration, button_hover_color="#4cffff", from_=1, to=60, 
                                             height=25, number_of_steps=59, command=self.sweep_duration_changed)
        self.sweep_duration.grid(row=7, column=0, columnspan=3, sticky="new", padx=(20, 20), pady=(10, 0))
        self.steps_lbl = ctk.CTkLabel(self.right_frame, font=self.slider_font)
        self.steps_lbl.grid(row=8, column=0, columnspan=3, sticky="nsew", padx=(20, 20), pady=(0, 0))
        self.steps_lbl.configure(text = (f"Number Of Frequency Steps = {self.Step.get()}"))
        self.steps = ctk.CTkSlider(self.right_frame, variable=self.Step, button_hover_color="#4cffff", from_=50, to=500, 
                                             height=25, number_of_steps=450, command=self.step_changed)
        self.steps.grid(row=9, column=0, columnspan=3, sticky="new", padx=(20, 20), pady=(0, 0))
        data = self.read_setup()
        if len(data) == 2:# Geometry Missing
            self.width = self.screen_width * 0.6
            self.height = self.screen_height * 0.7
            self.x = int((self.screen_width / 2) - (self.width / 2))
            self.y = int((self.screen_height / 2) - (self.height / 2))
            self.last_geometry = ('%dx%d+%d+%d' % (self.width, self.height, self.x, self.y))
        elif len(data) == 3:
            self.last_geometry = data["2"] 
        self.geometry(self.last_geometry)
        self.update()
        self.tg = Tone_Generator()
    def on_resize(self, event):
        if self._resize_after_id:# Debounce the Resize handler
            self.after_cancel(self._resize_after_id)
        self._resize_after_id = self.after(150, self.handle_resize)                    
    def handle_resize(self):
        try: 
            width = self.winfo_width()
            scale_w = width / self.width
            height = self.winfo_height()
            scale_h = height / self.height
            self.scale = min(scale_w, scale_h)  # Keep proportions
            new_sizes = []
            for f in range(len(self.base_font_sizes)):
                font_size = int(self.base_font_sizes[f] * self.scale)
                new_sizes.append(font_size)
            self.slider_font.configure(size=new_sizes[0])# Ratio Formulas
            self.title_font.configure(size=new_sizes[1])# Dialogs
        except Exception:
            return
    def read_setup(self):
        self.update_idletasks()
        try:
            with open('Config.json', 'r') as json_file:
                data = json.load(json_file)
                json_file.close()
            for key, value in data.items():
                global Language
                global Theme
                if key=="0":Theme = value
                elif key=="1":
                    global Default_DPI 
                    Default_DPI = value
                elif key=="2":self.last_geometry = value
            return data        
        except Exception as e:
            if Language=="English":
                title='Error Reading Config.json File'
                msg1=f'Error Reading {key}, {value} In Config.json:\n'
            else:
                title='Error al Leer el Archivo Config.json\n'
                msg1=f'Error al Leer {key}, {value} en Config.json:'
            msg2= repr(e)
            msg=msg1+msg2
            rwDialog(parent=app, style="msgbox", title=title, prompt=msg, icon="cancel.png")
            pass
    def write_setup(self):
        self.update_idletasks()
        temp_dict={}
        sc=json.load(open("Config.json", "r"))
        json.dump(sc,open("Config.json", "w"),indent=4)
        temp_dict[0]=Theme
        temp_dict[1]=Default_DPI
        temp_dict[2]=self.geometry()
        with open("Config.json", "w") as outfile:json.dump(temp_dict, outfile)
        outfile.close()
        temp_dict.clear()
    def sinewave_destroy(self):# X Icon Was Clicked
        try:
            self.write_setup()
            for widget in app.winfo_children():
                if isinstance(widget, ctk.CTkCanvas):widget.destroy()
                else:widget.destroy()
            os._exit(0)
        except:
            os._exit(0)
    def ctk_color_to_hex(self, color_name):
        hex_value = self.winfo_rgb(color_name)
        r = hex_value[0] // 256
        g = hex_value[1] // 256
        b = hex_value[2] // 256
        return f"#{r:02x}{g:02x}{b:02x}"
    def resolve_theme_color(self,color_pair):
        return self.ctk_color_to_hex(color_pair[0]), self.ctk_color_to_hex(color_pair[1])
    def frame_fg_colors(self):# Make Sine Wave Canvas fg_color Same As top_frame_fg_color 
        light, dark = ctk.ThemeManager.theme["CTkFrame"]["fg_color"]
        light_hex, dark_hex = self.resolve_theme_color([light, dark])
        if ctk.get_appearance_mode() == "Dark":
            self.sinewave_color = "#00ff88"
            self.sinewave_bg = dark_hex
            self.start_stop_frame.configure(fg_color=dark_hex)
            return dark_hex 
        else:
            self.sinewave_color = "#0000b3"
            self.sinewave_bg = light_hex
            self.start_stop_frame.configure(fg_color=light_hex)
            return light_hex 
    def init_audio(self):
        try:
            default_device = AudioUtilities.GetSpeakers()
            devices=self.get_audio_devices("out")
            result=list(filter(lambda x: default_device.FriendlyName in x, devices))
            self.active_device=result[0]
            if self.active_device=="":
                self.active_device="Default"
            self.initial_sound_device=self.active_device.split("(", 1)[0].replace(" ","")
            cmd=[self.soundvolumeview_path, "/SetDefault", self.initial_sound_device, "1", "/Unmute", 
                 self.initial_sound_device, "/SetVolume", self.initial_sound_device, str(self.Volume_Level.get())]
            result = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            devices=AudioUtilities.GetSpeakers()# Initialize Master Volumn Slider
            self.interface = devices.EndpointVolume
            self.Master_Volume=ctypes.cast(self.interface, ctypes.POINTER(IAudioEndpointVolume))
            self.Master_Volume.SetMasterVolumeLevelScalar(self.Volume_Level.get() / 100, None)
            db_level=self.Master_Volume.GetMasterVolumeLevel()
            self.Volume_Now_Txt.set(f"Level: {int(self.Volume_Level.get())} %  /  {np.round(db_level, decimals=2)} dB")
            self.muted=False
            self.paused=False
        except Exception as ex:
            title='<Interface Initialization>'
            msg1='Initialization Failed. Ending Program!\n'
            msg2=f"Error: '{ex}'"
            msg=msg1+msg2
            rwDialog(parent=self, style="msgbox", title=title, prompt=msg, icon="cancel.png")
            self.grab_release()
            self.destroy()
    def get_audio_devices(self, direction="in", State = DEVICE_STATE.ACTIVE.value):
        self.devices = []
        # for all use EDataFlow.eAll.value
        if direction == "in":
            Flow = EDataFlow.eCapture.value     # 1
        else:
            Flow = EDataFlow.eRender.value      # 0
        deviceEnumerator = comtypes.CoCreateInstance(
            CLSID_MMDeviceEnumerator,
            IMMDeviceEnumerator,
            comtypes.CLSCTX_INPROC_SERVER)
        if deviceEnumerator is None:
            return self.generator_lbldevices
        collection = deviceEnumerator.EnumAudioEndpoints(Flow, State)
        if collection is None:
            return self.devices
        count = collection.GetCount()
        for i in range(count):
            dev = collection.Item(i)
            if dev is not None:
                if not ": None" in str(AudioUtilities.CreateDevice(dev)):
                    self.output_devices.append(AudioUtilities.CreateDevice(dev).id)
                    self.devices.append(AudioUtilities.CreateDevice(dev).FriendlyName)
        return self.devices
    def select_audio_device(self, choice):
        try:
            self.devices=self.get_audio_devices("out")
            result=list(filter(lambda x: choice in x, self.devices))
            self.active_device=result[0]
            soundview_device=result[0].split("(", 1)[0].replace(" ","")
            cmd=[self.soundvolumeview_path, "/SetDefault", soundview_device, "1", "/Unmute", soundview_device, "/SetVolume", soundview_device, str(self.Volume_Level.get())]
            result = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            devices=AudioUtilities.GetSpeakers()# Initialize Master Volumn Slider
            self.interface = devices.EndpointVolume
            self.Master_Volume=ctypes.cast(self.interface, ctypes.POINTER(IAudioEndpointVolume))
            self.Master_Volume.SetMasterVolumeLevelScalar(self.Volume_Level.get()/ 100, None)
        except Exception as ex:
            title='<Audio Output Device>'
            msg1='Initialization Audio Device Failed. Ending Program!\n'
            msg2=f"Error: '{ex}'"
            msg3="Using Default Audio Device."
            msg=msg1+msg2+msg3
            rwDialog(parent=self, style="msgbox", title=title, prompt=msg, icon="cancel.png")
            pass
    def set_master_volume(self, value):
        if value > 50:
            self.amp_slider.configure(button_color="#ff033e")
            self.amp_slider.configure(button_hover_color="#ff033e")
        else:    
            self.amp_slider.configure(button_color="#4cffff")
            self.amp_slider.configure(button_hover_color="#4cffff")
        self.update_idletasks()    
        range=self.Master_Volume.GetVolumeRange()
        self.Master_Volume.SetMasterVolumeLevelScalar(self.Volume_Level.get() / 100, None)
        level=self.Master_Volume.GetMasterVolumeLevelScalar()# Volume Slider Level / 100
        db_level=self.Master_Volume.GetMasterVolumeLevel()
        if level==0:self.Master_Volume.SetMute(True, None)
        else:self.Master_Volume.SetMute(False, None)
        self.Volume_Now_Txt.set(f"Level: {int(value)} %  /  {np.round(db_level, decimals=2)} dB")
    def resource_path(self, relative):
        if getattr(sys, 'frozen', False):
            if hasattr(sys, "_MEIPASS"):
                return os.path.join(sys._MEIPASS, relative)
        else:
            return os.path.join(os.path.abspath("."), relative)
    def on_select_channel(self, choice):
        if choice == "Left Channel":
            self.Audio_Channel.set("l")
        elif choice == "Right Channel": 
            self.Audio_Channel.set("r")
        else:
            self.Audio_Channel.set("lr")
        self.channels.set(choice)
    def select_frequency(self):
        b = self.Var_Freq.get()
        if b:
            self.Var_Note.set(False)
        else:    
            self.Var_Note.set(True)
    def select_note(self):
        b = self.Var_Note.get()
        if b:
            self.Var_Freq.set(False)
        else:
            self.Var_Freq.set(True)
        self.from_octave_to_freq(self.From_Octave.get())
        self.to_octave_to_freq(self.To_Octave.get())
    def frequency_changed(self, value):
        self.freq_txt.configure(text=f"Frequency = {value:.2f} Hertz")
        self.Frequency_Entry.set(str(self.Frequency.get()))
    def on_from_freq_change(self,  *args):
        try:
            self.From_Freq.set(float(self.From_Freq_Entry.get()))
        except Exception as e:
            pass        
    def on_to_freq_change(self, *args):
        try:
            self.To_Freq.set(float(self.To_Freq_Entry.get()))
        except Exception as e:
            pass        
    def on_freq_change(self, *args):
        try:
            self.Frequency.set(float(self.Frequency_Entry.get()))
            self.freq_txt.configure(text=f"Frequency = {self.Frequency.get():.2f} Hertz")
        except Exception as e:
            pass
    def from_octave_to_freq(self, choice):
        self.start_octave = int(choice)
        values = self.from_note_cbo.cget("values")
        self.start_index = values.index(self.From_Note.get())
        self.From_Freq.set(self.Octaves[self.start_octave][self.start_index])
        self.From_Freq_Entry.set(self.From_Freq.get())
    def to_octave_to_freq(self, choice):
        self.end_octave = int(choice)
        values = self.to_note_cbo.cget("values")
        self.end_index = values.index(self.To_Note.get())
        self.To_Freq.set(self.Octaves[self.end_octave][self.end_index])
        self.To_Freq_Entry.set(self.To_Freq.get())
    def from_note_to_freq(self, choice):
        self.start_octave = self.From_Octave.get()
        values = self.from_note_cbo.cget("values")
        self.start_index = values.index(choice)
        self.From_Freq.set(self.Octaves[self.start_octave][self.start_index])
        self.From_Freq_Entry.set(self.From_Freq.get())
    def to_note_to_freq(self, choice):
        self.end_octave = self.To_Octave.get()
        values = self.to_note_cbo.cget("values")
        self.end_index = values.index(choice)
        self.To_Freq.set(self.Octaves[self.end_octave][self.end_index])
        self.To_Freq_Entry.set(self.To_Freq.get())
    def freq_duration_changed(self, event):
        self.freq_duration_lbl.configure(text = (f"Frequency Duration = {self.Frequency_Duration.get()} Seconds"))
    def sweep_duration_changed(self, event):
        self.sweep_duration_lbl.configure(text = (f"Sweep Duration = {self.Sweep_Duration.get()} Seconds"))
    def step_changed(self, event):
        self.steps_lbl.configure(text = (f"Number Of Frequency Steps = {self.Step.get()}"))
    def start_gen(self):
        if self.Generator_Type.get() == "Single Tone Generator":
            if float(self.Frequency_Entry.get()) < 16.35 or float(self.Frequency_Entry.get()) > 31608.52:
                title = "Frequency Bounds Out Of Limits"
                msg = "Please Enter A Value Between 16.35 To 31608.52 Hertz!"
                rwDialog(parent=app, style="msgbox", title=title, prompt=msg, icon="cancel.png")
                self.Frequency.set(1000.00)
                self.Frequency_Entry.set("1000.00")
                self.freq_txt.configure(text=f"Frequency = {1000.00:.2f} Hertz")
                self.freq_entry.focus_force()
            else:
                self.start_btn.configure(state="disabled", command=None)
                if not self.tg.sinewave_running:
                    self.tg.sinewave_running = True
                    self.loop.create_task(self.tg.run_single_frequency(freq_hz=self.Frequency.get(), channel =self.Audio_Channel.get(), duration=self.Frequency_Duration.get()))
        else: # "Sweep Tone Generator" 
            if float(self.From_Freq.get()) < 16.35 or float(self.From_Freq.get()) > 31608.52:
                title = "From Frequency Bounds Out Of Limits"
                msg1 = "Please Enter A Value Between 16.35 To 31608.52 Hertz\n"
                msg2 = "And Greater Then Or Less Then 'To Frequency' Value."
                msg=msg1+msg2
                rwDialog(parent=app, style="msgbox", title=title, prompt=msg, icon="cancel.png")
                self.From_Freq.set(20.00)
                self.From_Freq_Entry.set("20.00")
                self.from_entry.focus_force()
            elif float(self.To_Freq.get()) < 16.35 or float(self.To_Freq.get()) > 31608.52:
                title = "To Frequency Bounds Out Of Limits"
                msg1 = "Please Enter A Value Between 16.35 To 31608.52 Hertz\n"
                msg2 = "And Greater Then Or Less Then 'From Frequency' Value."
                msg=msg1+msg2
                rwDialog(parent=app, style="msgbox", title=title, prompt=msg, icon="cancel.png")
                self.To_Freq.set(20000.00)
                self.To_Freq_Entry.set("20000.00")
                self.to_entry.focus_force()
            else:# Sweep Frequencies 
                self.start_btn.configure(state="disabled", command=None)
                self.loop.create_task(self.tg.run_sweep_frequency(start_hz=self.From_Freq.get(), end_hz=self.To_Freq.get(), num_steps=self.Step.get(), channel =self.Audio_Channel.get(), duration=self.Sweep_Duration.get()))
    def stop_gen(self):
        try:
            self.tg.sinewave.stop()    
            self.loop.stop()
            self.tg.sinewave_running = False
            self.start_btn.configure(state="normal", command=lambda:app.start_gen())
            self.start_btn.configure(text = "Start")
            app.update_idletasks()
        except Exception as e:
            pass        
    def _close_main(self):
        self.loop.stop()
        self.destroy()
    def _run_main(self):# Run the mainloop and timer loop together
        self._run_asyncio_loop()
        self.mainloop()
    def _run_asyncio_loop(self):
        def poll():
            try:
                self.loop.call_soon(self.loop.stop)
                self.loop.run_forever()
            except RuntimeError:
                pass
            self.after(10, poll)
        poll()
if __name__ == "__main__":
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    ctk.DrawEngine.preferred_drawing_method = "circle_shapes"
    scale_factor = ctypes.windll.shcore.GetScaleFactorForDevice(0) / 100
    ctk.set_widget_scaling(1.0 / scale_factor)
    ctk.set_window_scaling(1.0 / scale_factor)
    ctk.set_default_color_theme("blue")
    global Theme
    if os.path.exists("Config.json"):# Get Color Theme
        with open('Config.json', 'r') as json_file:
            data = json.load(json_file)
            json_file.close()
        try:        
            if data["0"]:
                Theme = data.get("0")
                ctk.set_appearance_mode(Theme)  # Options: "System", "Dark", "Light"
        except:pass        
    else:# Create json File And Set Default Theme
        data = {}                
        data["0"] = "System"
        Theme = "System"
        with open("Config.json", "w") as outfile:json.dump(data, outfile)
        outfile.close()
        ctk.set_appearance_mode("System")
    app = App()
    app._run_main()# Run asyncio the mainloop and timer loop together
