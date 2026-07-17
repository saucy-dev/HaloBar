import customtkinter as ctk
import os
import json
import threading
import keyboard
import pystray
import re
from PIL import Image, ImageDraw
import queue


# AI Provider — Gemini only (free tier)
from google import genai
from google.genai import types

# --- Constants ---
CONFIG_FILE = "config.json"
GEMINI_MODEL = "gemini-2.5-flash-lite"  # Free tier model
DEFAULT_CONFIG = {
    "gemini_api_key": "",
    "temperature": 0.7
}

class ConfigManager:
    """Manages loading and saving the configuration."""
    def __init__(self, config_file: str = CONFIG_FILE):
        self.config_file = config_file
        self.config = self.load_config()

    def load_config(self) -> dict:
        if not os.path.exists(self.config_file):
            self.save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()
        
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                for k, v in DEFAULT_CONFIG.items():
                    if k not in config:
                        config[k] = v
                return config
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")
            return DEFAULT_CONFIG.copy()

    def save_config(self, config: dict = None):
        if config is not None:
            self.config = config
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")

    def get(self, key: str, default=None):
        return self.config.get(key, default)

    def set(self, key: str, value):
        self.config[key] = value
        self.save_config()

class SettingsPanel(ctk.CTkFrame):
    """Settings panel — Gemini API key and temperature only."""
    def __init__(self, master, config_manager, close_callback):
        super().__init__(master, corner_radius=10, fg_color="#222222", border_width=1, border_color="#444444")
        self.config_manager = config_manager
        self.close_callback = close_callback
        
        self.title_lbl = ctk.CTkLabel(self, text="Settings", font=ctk.CTkFont(size=18, weight="bold"))
        self.title_lbl.pack(pady=(15, 10))
        
        # Model info (read-only)
        self.model_info = ctk.CTkLabel(self, text=f"Model: {GEMINI_MODEL} (Free Tier)", 
                                        font=ctk.CTkFont(size=12), text_color="#88CC88")
        self.model_info.pack(anchor="w", padx=20, pady=(0, 10))
        
        self.gemini_lbl = ctk.CTkLabel(self, text="Gemini API Key:")
        self.gemini_lbl.pack(anchor="w", padx=20)
        self.gemini_entry = ctk.CTkEntry(self, show="*")
        self.gemini_entry.pack(fill="x", padx=20, pady=(0, 5))
        
        self.key_hint = ctk.CTkLabel(self, text="Get a free key at aistudio.google.com/app/apikey",
                                      font=ctk.CTkFont(size=10), text_color="gray")
        self.key_hint.pack(anchor="w", padx=20, pady=(0, 10))
        
        self.temp_lbl = ctk.CTkLabel(self, text="Temperature: 0.7")
        self.temp_lbl.pack(anchor="w", padx=20)
        self.temp_slider = ctk.CTkSlider(self, from_=0.0, to=2.0, command=self.update_temp_lbl)
        self.temp_slider.pack(fill="x", padx=20, pady=(0, 20))
        
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.save_btn = ctk.CTkButton(self.btn_frame, text="Save", command=self.save_settings)
        self.save_btn.pack(side="left", expand=True, padx=(0, 5))
        
        self.cancel_btn = ctk.CTkButton(self.btn_frame, text="Cancel", fg_color="gray", hover_color="darkgray", command=self.close_callback)
        self.cancel_btn.pack(side="right", expand=True, padx=(5, 0))
        
        self.load_settings()
        
    def update_temp_lbl(self, val):
        self.temp_lbl.configure(text=f"Temperature: {val:.1f}")
        
    def load_settings(self):
        self.gemini_entry.insert(0, self.config_manager.get("gemini_api_key", ""))
        temp = self.config_manager.get("temperature", 0.7)
        self.temp_slider.set(temp)
        self.update_temp_lbl(temp)
        
    def save_settings(self):
        self.config_manager.set("gemini_api_key", self.gemini_entry.get())
        self.config_manager.set("temperature", float(self.temp_slider.get()))
        self.close_callback()

class ChatBubble(ctk.CTkFrame):
    """Represents a single message bubble in the chat UI."""
    def __init__(self, master, text, is_user=False, app=None):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.is_user = is_user
        self.full_text = text

        # Outer row frame for icon + bubble
        self.row = ctk.CTkFrame(self, fg_color="transparent")
        self.row.pack(fill="x", pady=4)

        if is_user:
            # --- User message: right-aligned, blue gradient ---
            bubble_color = "#1A73E8"
            self.bubble = ctk.CTkFrame(self.row, fg_color=bubble_color, corner_radius=16)
            self.bubble.pack(side="right", padx=(80, 5), anchor="e")

            self.label = ctk.CTkLabel(
                self.bubble, text=text, justify="left", anchor="w",
                wraplength=420, text_color="#FFFFFF",
                font=ctk.CTkFont(size=13)
            )
            self.label.pack(padx=14, pady=10)

        else:
            # --- AI message: left-aligned with avatar icon ---
            # Avatar circle
            self.avatar = ctk.CTkLabel(
                self.row, text="✦", width=32, height=32,
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color="#A78BFA", fg_color="#2D2040",
                corner_radius=16
            )
            self.avatar.pack(side="left", padx=(5, 8), anchor="n", pady=(2, 0))

            # Bubble container
            bubble_color = "#1E1E2E"
            self.bubble = ctk.CTkFrame(self.row, fg_color=bubble_color, corner_radius=16,
                                        border_width=1, border_color="#333344")
            self.bubble.pack(side="left", padx=(0, 80), anchor="w")

            self.label = ctk.CTkLabel(
                self.bubble, text=text if text else " ", justify="left", anchor="w",
                wraplength=420, text_color="#E0E0E0",
                font=ctk.CTkFont(size=13)
            )
            self.label.pack(padx=14, pady=(10, 4))

            # Copy button row
            self.action_frame = ctk.CTkFrame(self.bubble, fg_color="transparent", height=22)
            self.action_frame.pack(fill="x", padx=10, pady=(0, 6))
            self.copy_btn = ctk.CTkButton(
                self.action_frame, text="📋 Copy", width=60, height=22,
                font=ctk.CTkFont(size=11), fg_color="transparent",
                hover_color="#333355", text_color="#888899",
                corner_radius=6, command=self.copy_text
            )
            self.copy_btn.pack(side="right")

    def copy_text(self):
        """Copies the message content to the clipboard."""
        if self.app:
            self.app.clipboard_clear()
            self.app.clipboard_append(self.full_text)
            self.copy_btn.configure(text="✓ Copied!", text_color="#66BB6A")
            self.app.after(2000, lambda: self.copy_btn.configure(text="📋 Copy", text_color="#888899"))

    def append_text(self, new_text):
        """Append text (used during streaming)."""
        self.full_text += new_text
        self.label.configure(text=self.full_text)

class AIOverlayApp(ctk.CTk):
    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.config_manager = config_manager
        
        self.title("AI Overlay")
        self.geometry("800x600")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)
        self.current_alpha = 0.0
        self.target_alpha = 0.92
        self.is_visible = False
        
        self._offsetx = 0
        self._offsety = 0

        # State vars
        self.chat_history = []  # List of {"role": str, "content": str}
        self.token_queue = queue.Queue()
        self.is_generating = False
        self.current_ai_bubble = None

        self.setup_ui()
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        
        # Center the window on start
        self.center_window()
        
        # Apply Windows API overlay flags after window is created
        self.after(100, self._setup_window_flags)
        
        # Start the queue polling
        self.poll_queue()

    def setup_ui(self):
        self.main_container = ctk.CTkFrame(self, fg_color="#0F0F14", corner_radius=16)
        self.main_container.pack(fill="both", expand=True, padx=2, pady=2)
        
        # --- Title Bar ---
        self.title_bar = ctk.CTkFrame(self.main_container, height=44, corner_radius=0, fg_color="#16161E")
        self.title_bar.pack(fill="x", side="top")
        
        self.title_bar.bind("<Button-1>", self.click_window)
        self.title_bar.bind("<B1-Motion>", self.drag_window)
        
        # App icon + title
        self.icon_label = ctk.CTkLabel(self.title_bar, text="✦", font=ctk.CTkFont(size=16, weight="bold"),
                                        text_color="#A78BFA")
        self.icon_label.pack(side="left", padx=(12, 4), pady=8)
        self.icon_label.bind("<Button-1>", self.click_window)
        self.icon_label.bind("<B1-Motion>", self.drag_window)
        
        self.title_label = ctk.CTkLabel(self.title_bar, text="AI Overlay",
                                         font=ctk.CTkFont(size=14, weight="bold"), text_color="#C8C8D0")
        self.title_label.pack(side="left", padx=2, pady=8)
        self.title_label.bind("<Button-1>", self.click_window)
        self.title_label.bind("<B1-Motion>", self.drag_window)
        
        # Title bar buttons
        self.new_chat_btn = ctk.CTkButton(self.title_bar, text="+ New Chat", width=90, height=28,
                                           font=ctk.CTkFont(size=12), corner_radius=8,
                                           fg_color="#2A2A3A", hover_color="#3A3A4A",
                                           text_color="#B0B0C0", command=self.new_chat)
        self.new_chat_btn.pack(side="right", padx=(0, 10), pady=8)
        

        
        self.settings_btn = ctk.CTkButton(self.title_bar, text="⚙", width=32, height=28,
                                           font=ctk.CTkFont(size=16), corner_radius=8,
                                           fg_color="transparent", hover_color="#2A2A3A",
                                           text_color="#888899", command=self.toggle_settings)
        self.settings_btn.pack(side="right", padx=4, pady=8)

        # --- Chat Area ---
        self.chat_area = ctk.CTkScrollableFrame(self.main_container, fg_color="transparent",
                                                 scrollbar_button_color="#2A2A3A",
                                                 scrollbar_button_hover_color="#3A3A4A")
        self.chat_area.pack(fill="both", expand=True, padx=8, pady=(8, 4))
        
        # --- Watermark ---
        self.watermark = ctk.CTkLabel(self.main_container, text="saucy",
                                      font=ctk.CTkFont(size=10, slant="italic"),
                                      text_color="#444455")
        self.watermark.place(relx=1.0, rely=1.0, anchor="se", x=-14, y=-14)
        
        # --- Input Area ---
        self.input_frame = ctk.CTkFrame(self.main_container, fg_color="#16161E", corner_radius=12, height=56)
        self.input_frame.pack(fill="x", side="bottom", padx=10, pady=(4, 10))
        
        self.input_box = ctk.CTkTextbox(self.input_frame, height=40, wrap="word", corner_radius=8,
                                         fg_color="#1E1E2E", text_color="#E0E0E8",
                                         font=ctk.CTkFont(size=13))
        self.input_box.pack(side="left", fill="x", expand=True, padx=(8, 8), pady=8)
        
        self.send_btn = ctk.CTkButton(self.input_frame, text="➤", width=44, height=40,
                                       font=ctk.CTkFont(size=18), corner_radius=10,
                                       fg_color="#1A73E8", hover_color="#1557B0",
                                       command=self.send_message)
        self.send_btn.pack(side="right", padx=(0, 8), pady=8)
        
        self.input_box.bind("<Return>", self.handle_return)
        self.input_box.bind("<Shift-Return>", self.handle_shift_return)
        
        # Settings overlay
        self.settings_frame = SettingsPanel(self.main_container, self.config_manager, self.close_settings)
        


    def click_window(self, event):
        self._offsetx = event.x
        self._offsety = event.y

    def drag_window(self, event):
        x = self.winfo_pointerx() - self._offsetx
        y = self.winfo_pointery() - self._offsety
        self.geometry(f"+{x}+{y}")

    def on_enter(self, event):
        if self.is_visible and not self.settings_frame.winfo_ismapped():
            self.attributes("-alpha", 1.0)
            
    def on_leave(self, event):
        if self.is_visible:
            self.attributes("-alpha", self.target_alpha)

    def handle_return(self, event):
        self.after(1, self.send_message) 
        return "break"

    def handle_shift_return(self, event):
        return None

    def send_message(self):
        if self.is_generating:
            return
            
        text = self.input_box.get("1.0", "end-1c").strip()
        if not text:
            return
            
        self.chat_history.append({"role": "user", "content": text})
        self.add_message_bubble(text, is_user=True)
        self.input_box.delete("1.0", "end")
        
        # Create empty AI bubble
        self.is_generating = True
        self.current_ai_bubble = self.add_message_bubble("", is_user=False)
        
        # Start worker thread for API call
        config_snapshot = self.config_manager.config.copy()
        threading.Thread(target=self.generate_response_thread, args=(text, config_snapshot), daemon=True).start()

    def add_message_bubble(self, text: str, is_user: bool):
        bubble = ChatBubble(self.chat_area, text, is_user=is_user, app=self)
        bubble.pack(fill="x", pady=5)
        self.scroll_to_bottom()
        return bubble

    def scroll_to_bottom(self):
        self.update_idletasks()
        self.chat_area._parent_canvas.yview_moveto(1.0)

    def new_chat(self):
        if self.is_generating:
            return
        self.chat_history.clear()
        for widget in self.chat_area.winfo_children():
            widget.destroy()

    def toggle_settings(self):
        if self.settings_frame.winfo_ismapped():
            self.close_settings()
        else:
            self.settings_frame.place(relx=0.5, rely=0.5, anchor="center")
            self.attributes("-alpha", 1.0) # Full solid when settings open

    def close_settings(self):
        self.settings_frame.place_forget()
        self.attributes("-alpha", self.target_alpha)

    def _setup_window_flags(self):
        """Simple setup — just ensure topmost is applied after window creation."""
        self.attributes("-topmost", True)

    def _keep_on_top(self):
        """Gently re-assert topmost every 200ms while visible."""
        if self.is_visible:
            try:
                self.attributes("-topmost", True)
            except Exception:
                pass
            self.after(200, self._keep_on_top)

    def fade_in(self):
        if self.current_alpha < self.target_alpha:
            self.current_alpha += 0.08
            if self.current_alpha > self.target_alpha:
                self.current_alpha = self.target_alpha
            self.attributes("-alpha", self.current_alpha)
            self.after(10, self.fade_in)
        else:
            self.is_visible = True
            self._keep_on_top()

    def fade_out(self):
        if self.current_alpha > 0:
            self.current_alpha -= 0.08
            if self.current_alpha < 0:
                self.current_alpha = 0
            self.attributes("-alpha", self.current_alpha)
            self.after(10, self.fade_out)
        else:
            self.is_visible = False
            self.withdraw()

    def toggle_visibility(self):
        if self.is_visible:
            self.fade_out()
        else:
            self.deiconify()
            self.attributes("-topmost", True)
            self.lift()
            self.focus_force()
            self.input_box.focus_force()
            self.fade_in()

    def center_window(self):
        self.update_idletasks()
        width = 800
        height = 600
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def poll_queue(self):
        try:
            while True:
                msg_type, content = self.token_queue.get_nowait()
                if msg_type == "token":
                    if self.current_ai_bubble:
                        self.current_ai_bubble.append_text(content)
                        self.scroll_to_bottom()
                elif msg_type == "error":
                    if self.current_ai_bubble:
                        self.current_ai_bubble.append_text(f"\n[Error: {content}]")
                        self.scroll_to_bottom()
                    self.is_generating = False
                elif msg_type == "done":
                    if self.current_ai_bubble:
                        self.chat_history.append({"role": "assistant", "content": self.current_ai_bubble.full_text})
                    self.is_generating = False
        except queue.Empty:
            pass
        self.after(50, self.poll_queue)

    def generate_response_thread(self, prompt, config):
        """Worker thread: streams Gemini 2.5 Flash (free tier) responses."""
        try:
            api_key = config["gemini_api_key"]
            temp = config["temperature"]
            
            if not api_key:
                self.token_queue.put(("error", "Gemini API key is missing. Open Settings (⚙️) and paste your free key."))
                return
            
            client = genai.Client(api_key=api_key)
            
            # Build conversation history for context
            contents = []
            for msg in self.chat_history[:-1]:
                role = msg["role"]
                if role == "assistant": role = "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))
            
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))
            
            # Stream the response token-by-token
            response = client.models.generate_content_stream(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(temperature=temp)
            )
            
            for chunk in response:
                if chunk.text:
                    self.token_queue.put(("token", chunk.text))
            
            self.token_queue.put(("done", ""))
                
        except Exception as e:
            self.token_queue.put(("error", str(e)))

def run_system_tray(app: AIOverlayApp):
    def on_quit(icon, item):
        icon.stop()
        app.quit()
        
    def on_toggle(icon, item):
        app.after(0, app.toggle_visibility)

    image = Image.new('RGB', (64, 64), color=(30, 30, 30))
    d = ImageDraw.Draw(image)
    d.text((15, 25), "AI", fill=(255, 255, 255))
    
    menu = pystray.Menu(
        pystray.MenuItem("Toggle Overlay (Shift+F3)", on_toggle),
        pystray.MenuItem("Exit", on_quit)
    )
    
    icon = pystray.Icon("AI Overlay", image, "AI Overlay", menu)
    icon.run()

def register_hotkey(app: AIOverlayApp):
    keyboard.add_hotkey('shift+f3', lambda: app.after(0, app.toggle_visibility))

def main():
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    config_manager = ConfigManager()
    app = AIOverlayApp(config_manager)
    
    tray_thread = threading.Thread(target=run_system_tray, args=(app,), daemon=True)
    tray_thread.start()
    
    register_hotkey(app)
    app.mainloop()

if __name__ == "__main__":
    main()
