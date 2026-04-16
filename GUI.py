import serial
import serial.tools.list_ports
from datetime import datetime
import threading
import os
import sys
import json

from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.properties import StringProperty, BooleanProperty
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path).replace("\\", "/")

# --- KV UI DESIGN ---
KV = """
#:import hex kivy.utils.get_color_from_hex

<MessageBubble>:
    orientation: 'vertical'
    size_hint: (0.8, None)
    height: self.minimum_height
    padding: [dp(10), dp(5)]
    spacing: dp(4)
    pos_hint: {'right': 0.98} if self.is_sender else {'x': 0.02}

    BoxLayout:
        orientation: 'vertical'
        size_hint_y: None
        height: self.minimum_height
        padding: [dp(12), dp(10)]
        spacing: dp(2)
        canvas.before:
            Color:
                rgba: (0.8, 0.2, 0.2, 1) if root.is_failed else (hex('#0047AB') if root.is_sender else (0.2, 0.2, 0.2, 1))
            RoundedRectangle:
                size: self.size
                pos: self.pos
                radius: [dp(15), dp(15), 0, dp(15)] if root.is_sender else [dp(15), dp(15), dp(15), 0]
        
        Label:
            text: root.sender_name
            size_hint_y: None
            height: self.texture_size[1]
            font_size: '11sp'
            bold: True
            color: (1, 0.84, 0, 1)
            text_size: (self.width, None)
            halign: 'left'

        Label:
            text: root.message_text
            markup: True
            size_hint_y: None
            height: self.texture_size[1]
            font_size: '15sp'
            color: (1, 1, 1, 1)
            text_size: (self.width, None)
            halign: 'left'

        BoxLayout:
            size_hint_y: None
            height: dp(15)
            orientation: 'horizontal'
            
            Label:
                text: "⚠ " + root.error_type if root.is_failed else (root.delivery_status if (root.is_sender and root.sender_name != "CDRRMO MAIN OFFICE") else "")
                font_size: '9sp'
                bold: True
                color: (1, 1, 1, 0.8)
                halign: 'left'
                text_size: (self.width, None)

            Label:
                text: root.timestamp
                font_size: '9sp'
                italic: True
                color: (0.8, 0.8, 0.8, 1)
                text_size: (self.width, None)
                halign: 'right'

<LoginScreen>:
    canvas.before:
        Rectangle:
            pos: self.pos
            size: self.size
            source: app.get_asset('1.png')
    BoxLayout:
        orientation: 'vertical'
        padding: [dp(30), dp(40)]
        spacing: dp(15)
        
        Image:
            source: app.get_asset('logo.png')
            size_hint_y: 0.2
            fit_mode: "contain"

        Label:
            text: "SYSTEM SETUP"
            font_size: '24sp'
            bold: True
            color: (0, 0, 0, 1)
            size_hint_y: None
            height: dp(40)

        TextInput:
            id: search_input
            hint_text: "Search Barangay..."
            multiline: False
            size_hint_y: None
            height: dp(50)
            on_text: root.filter_barangays(self.text)

        ScrollView:
            canvas.before:
                Color:
                    rgba: (1, 1, 1, 0.3)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(10)]
            BoxLayout:
                id: barangay_list
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                padding: dp(10)
                spacing: dp(5)

        Button:
            id: proceed_btn
            text: "SELECT A BARANGAY"
            disabled: True
            size_hint_y: None
            height: dp(60)
            background_normal: ''
            background_color: (0, 0.6, 0, 1) if not self.disabled else (0.5, 0.5, 0.5, 1)
            bold: True
            on_release: root.confirm_selection()

<MainMenu>:
    canvas.before:
        Rectangle:
            pos: self.pos
            size: self.size
            source: app.get_asset('1.png')
    BoxLayout:
        orientation: 'vertical'
        padding: [dp(30), dp(60), dp(30), dp(40)]
        spacing: dp(20)
        Image:
            source: app.get_asset('logo.png')
            fit_mode: "contain"
            size_hint_y: 0.5
        
        Label:
            text: "Station: [b]" + app.barangay_name + "[/b]"
            markup: True
            color: (0, 0, 0, 1)
            size_hint_y: None
            height: dp(30)
            font_size: '16sp'

        BoxLayout:
            orientation: 'vertical'
            spacing: dp(15)
            size_hint: (0.8, None)
            height: self.minimum_height
            pos_hint: {'center_x': 0.5}
            Button:
                text: "MESSAGES"
                size_hint_y: None
                height: dp(60)
                background_normal: ''
                background_color: hex('#0047AB')
                bold: True
                on_release: app.root.current = 'messaging_page'
            Button:
                text: "ABOUT"
                size_hint_y: None
                height: dp(60)
                background_normal: ''
                background_color: hex('#0047AB')
                bold: True
                on_release: app.root.current = 'about_page'
            Button:
                text: "EXIT"
                size_hint_y: None
                height: dp(60)
                background_normal: ''
                background_color: (0.7, 0.1, 0.1, 1)
                bold: True
                on_release: app.stop()

<AboutScreen>:
    canvas.before:
        Rectangle:
            pos: self.pos
            size: self.size
            source: app.get_asset('1.png')
    BoxLayout:
        orientation: 'vertical'
        padding: [dp(20), dp(30), dp(20), dp(30)]
        spacing: dp(15)
        Label:
            text: "ABOUT AltCom 2.0"
            font_size: '22sp'
            color: (0,0,0,1)
            bold: True
            size_hint_y: None
            height: dp(50)
        
        Label:
            text: "Alternative Communication System\\nDesigned for Disaster Response\\n\\nDeveloped for: Baguio CDRRMO"
            color: (0,0,0,1)
            halign: 'center'
            font_size: '14sp'

        Widget: # Spacer
        
        Button:
            text: "BACK"
            size_hint: (None, None)
            size: (dp(200), dp(55))
            pos_hint: {'center_x': 0.5}
            background_color: hex('#0047AB')
            background_normal: ''
            on_release: app.root.current = 'main_menu'

<MessagingScreen>:
    on_enter: root.load_chat_history()
    canvas.before:
        Rectangle:
            pos: self.pos
            size: self.size
            source: app.get_asset('1.png')
    BoxLayout:
        orientation: 'vertical'
        BoxLayout:
            size_hint_y: None
            height: dp(95)
            padding: [dp(10), dp(5)]
            spacing: dp(8)
            canvas.before:
                Color:
                    rgba: hex('#0047AB')
                Rectangle:
                    pos: self.pos
                    size: self.size
            Button:
                text: "MENU"
                size_hint: (None, None)
                size: (dp(70), dp(45))
                pos_hint: {'center_y': 0.5}
                background_normal: ''
                background_color: hex('#003580')
                bold: True
                on_release: app.root.current = 'main_menu'
            Image:
                source: app.get_asset('logo.png')
                fit_mode: "contain"
            
            BoxLayout:
                orientation: 'horizontal'
                size_hint_x: None
                width: dp(160)
                spacing: dp(8)
                Widget:
                    size_hint: (None, None)
                    size: (dp(12), dp(12))
                    pos_hint: {'center_y': 0.5}
                    canvas:
                        Color:
                            rgba: (0, 1, 0, 1) if app.is_connected else (1, 0, 0, 1)
                        Ellipse:
                            pos: self.pos
                            size: self.size
                Label:
                    text: app.esp_status
                    color: (1, 1, 1, 1)
                    font_size: '11sp'
                    bold: True
                    halign: 'left'
                    valign: 'middle'
                    text_size: self.size

        ScrollView:
            id: scroll_view
            BoxLayout:
                id: msg_list
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                padding: dp(12)
                spacing: dp(15)

        BoxLayout:
            size_hint_y: None
            height: dp(65)
            padding: dp(8)
            spacing: dp(8)
            canvas.before:
                Color:
                    rgba: 1, 1, 1, 1
                Rectangle:
                    pos: self.pos
                    size: self.size
            
            Button:
                text: "CLEAR"
                size_hint_x: None
                width: dp(75)
                background_normal: ''
                background_color: (0.7, 0.1, 0.1, 1)
                bold: True
                on_release: root.clear_messages()

            Button:
                id: save_logs_btn
                text: "EXPORT"
                size_hint_x: None
                width: dp(80) if app.barangay_name == "CDRRMO MAIN OFFICE" else 0
                opacity: 1 if app.barangay_name == "CDRRMO MAIN OFFICE" else 0
                disabled: False if app.barangay_name == "CDRRMO MAIN OFFICE" else True
                background_normal: ''
                background_color: (0, 0.5, 0, 1)
                bold: True
                on_release: root.export_logs()

            TextInput:
                id: ti
                multiline: False
                hint_text: "Type message..."
                on_text_validate: root.send_message()

            Button:
                text: "SEND"
                size_hint_x: None
                width: dp(85)
                background_normal: ''
                background_color: hex('#0047AB')
                bold: True
                on_release: root.send_message()
"""

class MessageBubble(BoxLayout):
    msg_id = StringProperty()
    sender_name = StringProperty()
    message_text = StringProperty()
    timestamp = StringProperty()
    delivery_status = StringProperty("Sent")
    is_sender = BooleanProperty(True)
    is_failed = BooleanProperty(False)
    error_type = StringProperty("NONE")

class LoginScreen(Screen):
    ALL_BARANGAYS = sorted(["Irisan", "Pacdal", "Camp 7", "CDRRMO MAIN OFFICE", "Bakakeng", "Loakan"])
    selected_name = ""

    def filter_barangays(self, query):
        self.ids.barangay_list.clear_widgets()
        matches = [b for b in self.ALL_BARANGAYS if query.lower() in b.lower()]
        for name in matches:
            btn = Button(text=name, size_hint_y=None, height=dp(50))
            btn.bind(on_release=lambda x, n=name: self.select_barangay(n))
            self.ids.barangay_list.add_widget(btn)

    def select_barangay(self, name):
        self.selected_name = name
        self.ids.proceed_btn.text = f"PROCEED AS {name.upper()}"
        self.ids.proceed_btn.disabled = False

    def confirm_selection(self):
        app = App.get_running_app()
        app.barangay_name = self.selected_name
        app.root.current = 'main_menu'

class MainMenu(Screen): pass
class AboutScreen(Screen): pass

class MessagingScreen(Screen):
    def get_history_file(self):
        folder = "chat_history"
        if not os.path.exists(folder): os.makedirs(folder)
        return os.path.join(folder, f"{App.get_running_app().barangay_name}.json")

    def load_chat_history(self):
        self.ids.msg_list.clear_widgets()
        path = self.get_history_file()
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    history = json.load(f)
                    for m in history:
                        self.add_bubble_ui(
                            m['user'], m['text'], m['is_me'], m['time'], 
                            m['id'], m['failed'], m['err'], save=False
                        )
            except: pass

    def save_message_to_history(self, user, text, is_me, timestamp, msg_id, failed, error_type):
        path = self.get_history_file()
        history = []
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f: history = json.load(f)
            except: history = []
        
        history.append({
            'user': user, 'text': text, 'is_me': is_me, 
            'time': timestamp, 'id': msg_id, 'failed': failed, 'err': error_type
        })
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=4)

    def clear_messages(self):
        self.ids.msg_list.clear_widgets()
        path = self.get_history_file()
        if os.path.exists(path): os.remove(path)

    def export_logs(self):
        folder = "logs"
        if not os.path.exists(folder): os.makedirs(folder)
        timestamp_str = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = f"{folder}/CDRRMO_LOG_{timestamp_str}.txt"
        
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"==========================================\n")
                f.write(f"   CDRRMO OFFICIAL CHAT LOG EXPORT\n")
                f.write(f"   Station: {App.get_running_app().barangay_name}\n")
                f.write(f"   Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"==========================================\n\n")
                
                messages = reversed(self.ids.msg_list.children)
                for bubble in messages:
                    if isinstance(bubble, MessageBubble):
                        f.write(f"[{bubble.timestamp}] {bubble.sender_name}:\n")
                        f.write(f"   > {bubble.message_text}\n")
                        f.write(f"{'-' * 40}\n")
                        
            self.ids.save_logs_btn.text = "SAVED"
            Clock.schedule_once(lambda dt: setattr(self.ids.save_logs_btn, 'text', 'EXPORT'), 2)
        except: pass

    def add_bubble_ui(self, user, text, is_me, timestamp, msg_id, failed=False, error_type="NONE", save=True):
        bubble = MessageBubble(sender_name=user, message_text=text, timestamp=timestamp,
                               msg_id=msg_id, is_sender=is_me, is_failed=failed, error_type=error_type)
        self.ids.msg_list.add_widget(bubble)
        if save:
            self.save_message_to_history(user, text, is_me, timestamp, msg_id, failed, error_type)
        Clock.schedule_once(lambda dt: setattr(self.ids.scroll_view, 'scroll_y', 0), 0.1)

    def update_delivery_status(self, msg_id):
        # Update UI bubble
        for child in self.ids.msg_list.children:
            if isinstance(child, MessageBubble) and child.msg_id == msg_id:
                child.delivery_status = "✔ Delivered"
        
        # Update saved JSON history
        path = self.get_history_file()
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f: history = json.load(f)
                for item in history:
                    if item['id'] == msg_id:
                        item['failed'] = False
                        item['err'] = "NONE"
                with open(path, 'w', encoding='utf-8') as f: json.dump(history, f, indent=4)
            except: pass

    def send_message(self):
        app = App.get_running_app()
        val = self.ids.ti.text.strip()
        if not val: return
        msg_id = str(int(datetime.now().timestamp()))
        
        if not (app.ser and app.ser.is_open):
            app.process_incoming(app.barangay_name, val, True, msg_id, True, "OFFLINE")
        else:
            threading.Thread(target=self._threaded_send, args=(val, msg_id)).start()
        self.ids.ti.text = ""

    def _threaded_send(self, val, msg_id):
        app = App.get_running_app()
        payload = f"{app.barangay_name}|{msg_id}|{val}\n"
        try:
            app.ser.write(payload.encode('utf-8'))
            Clock.schedule_once(lambda dt: app.process_incoming(app.barangay_name, val, True, msg_id))
        except:
            Clock.schedule_once(lambda dt: app.process_incoming(app.barangay_name, val, True, msg_id, True, "HARDWARE_ERR"))

class MainApp(App):
    is_connected = BooleanProperty(False)
    esp_status = StringProperty("AC2 DISCONNECTED")
    barangay_name = StringProperty("CDRRMO MAIN OFFICE")
    ser = None

    def build(self):
        Builder.load_string(KV)
        self.auto_scan()
        Clock.schedule_interval(self.check_serial_and_status, 1.0)
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login_page'))
        sm.add_widget(MainMenu(name='main_menu'))
        sm.add_widget(AboutScreen(name='about_page'))
        sm.add_widget(MessagingScreen(name='messaging_page'))
        return sm

    def get_asset(self, name): return resource_path(name)

    def process_incoming(self, user, text, is_me, msg_id, failed=False, error_type="NONE"):
        # Handle Acknowledgements
        if text.startswith("ACK|"):
            try:
                ack_id = text.split("|")[1]
                if self.root.current == 'messaging_page':
                    self.root.get_screen('messaging_page').update_delivery_status(ack_id)
            except: pass
            return
            
        now = datetime.now().strftime("%H:%M:%S")
        if self.root.current == 'messaging_page':
            self.root.get_screen('messaging_page').add_bubble_ui(user, text, is_me, now, msg_id, failed, error_type)

    def check_serial_and_status(self, dt):
        if self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line and "|" in line:
                        parts = line.split("|")
                        if parts[0] == "ACK":
                            self.process_incoming("SYSTEM", line, False, "0")
                        else:
                            sender = parts[0]
                            # Handle different payload lengths
                            msg = parts[2] if len(parts) > 2 else parts[1]
                            self.process_incoming(sender, msg, False, "0")
            except:
                self.ser = None
                self.is_connected = False
        else: self.auto_scan()

    def auto_scan(self):
        for p in serial.tools.list_ports.comports():
            if any(x in p.description.upper() for x in ["USB", "UART", "CP210", "CH340"]):
                try:
                    self.ser = serial.Serial(p.device, 9600, timeout=0.1)
                    self.is_connected = True
                    self.esp_status = f"AC2 CONNECTED ({p.device})"
                    return
                except: pass
        self.is_connected = False
        self.esp_status = "AC2 DISCONNECTED"

if __name__ == '__main__':
    MainApp().run()