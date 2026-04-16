import serial
import serial.tools.list_ports
from datetime import datetime
import random
import threading
import os

from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.properties import StringProperty, BooleanProperty, NumericProperty
from kivy.storage.jsonstore import JsonStore
from kivy.metrics import dp
from kivy.uix.popup import Popup
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.core.audio import SoundLoader 

# -------------------------------------------------------------------------
# KV DESIGN LANGUAGE
# -------------------------------------------------------------------------
KV = """
#:import hex kivy.utils.get_color_from_hex

<MessageBubble>:
    orientation: 'vertical'
    size_hint: (0.8, None)
    height: self.minimum_height
    padding: [dp(12), dp(10)]
    spacing: dp(2)
    pos_hint: {'right': 0.98} if self.is_sender else {'x': 0.02}

    BoxLayout:
        orientation: 'vertical'
        size_hint_y: None
        height: self.minimum_height
        padding: [dp(10), dp(8)]
        canvas.before:
            Color:
                rgba: hex('#0047AB') if root.is_sender else (0.2, 0.2, 0.2, 1)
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

        Label:
            text: root.timestamp
            size_hint_y: None
            height: dp(15)
            font_size: '9sp'
            italic: True
            color: (0.8, 0.8, 0.8, 1)
            text_size: (self.width, None)
            halign: 'right'

    Label:
        text: "[!] OFFLINE - MESSAGE NOT SENT" if root.is_failed else ""
        size_hint_y: None
        height: dp(15) if root.is_failed else 0
        font_size: '10sp'
        bold: True
        color: (1, 0, 0, 1)
        text_size: (self.width, None)
        halign: 'right' if root.is_sender else 'left'
        opacity: 1 if root.is_failed else 0

<MainMenu>:
    canvas.before:
        Rectangle:
            pos: self.pos
            size: self.size
            source: '1.png'
    BoxLayout:
        orientation: 'vertical'
        padding: [dp(30), dp(60), dp(30), dp(40)]
        spacing: dp(40)
        Image:
            source: 'logo.png'
            fit_mode: "contain"
            size_hint_y: 0.65
        BoxLayout:
            orientation: 'vertical'
            spacing: dp(15)
            size_hint: (0.8, None)
            height: self.minimum_height
            pos_hint: {'center_x': 0.5}
            Button:
                text: "MESSAGES" + (f" ({app.unread_count} NEW)" if app.unread_count > 0 else "")
                size_hint_y: None
                height: dp(60)
                background_normal: '' 
                background_color: hex('#0047AB')
                bold: True
                on_release: 
                    app.unread_count = 0
                    app.root.current = 'messaging_page'
            Button:
                text: "ABOUT PROJECT"
                size_hint_y: None
                height: dp(60)
                background_normal: ''
                background_color: hex('#0047AB')
                bold: True
                on_release: app.root.current = 'about_page'
            Button:
                text: "EXIT SYSTEM"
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
            source: '1.png'
    BoxLayout:
        orientation: 'vertical'
        padding: [dp(20), dp(30), dp(20), dp(20)]
        spacing: dp(15)
        Image:
            source: 'logo.png'
            size_hint_y: 0.22
            fit_mode: "contain"
        ScrollView:
            BoxLayout:
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                padding: dp(10)
                spacing: dp(10)
                Label:
                    text: "[b]PROJECT TITLE[/b]"
                    markup: True
                    color: (0,0,0,1)
                    size_hint_y: None
                    height: self.texture_size[1]
                Label:
                    text: "AltCom 2.0: A LoRa-Based Alternative Emergency\\nCommunication System Supporting Resilient\\nInfrastructure and Disaster-Risk Reduction"
                    halign: 'center'
                    color: (0,0,0,1)
                    font_size: '14sp'
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: (self.width, None)
                Label:
                    text: "[b]RESEARCH PROMOTER[/b]"
                    markup: True
                    color: (0,0,0,1)
                    size_hint_y: None
                    height: self.texture_size[1]
                Label:
                    text: "Engr. Zenaida L. Agustin"
                    color: (0,0,0,1)
                    size_hint_y: None
                    height: self.texture_size[1]
                Label:
                    text: "[b]RESEARCH MEMBERS[/b]"
                    markup: True
                    color: (0,0,0,1)
                    size_hint_y: None
                    height: self.texture_size[1]
                Label:
                    text: "• Fredmar Andrada  • Justine Arizo\\n• Richard Berto    • June Calanoga\\n• Russel Cawayan   • James Ibarra\\n• Joshtein Mangaoang • Jairus Martes"
                    halign: 'center'
                    color: (0,0,0,1)
                    font_size: '13sp'
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: (self.width, None)
        Button:
            text: "BACK"
            size_hint: (None, None)
            size: (dp(160), dp(50))
            pos_hint: {'center_x': 0.5}
            background_normal: ''
            background_color: hex('#0047AB')
            bold: True
            on_release: app.root.current = 'main_menu'

<MessagingScreen>:
    canvas.before:
        Rectangle:
            pos: self.pos
            size: self.size
            source: '1.png'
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

            Button:
                text: "SAVE LOGS"
                size_hint: (None, None)
                size: (dp(85), dp(45))
                pos_hint: {'center_y': 0.5}
                background_normal: ''
                background_color: (0, 0.35, 0, 1)
                font_size: '11sp'
                bold: True
                on_release: root.save_logs_to_file()

            Image:
                source: 'logo.png'
                fit_mode: "contain"
            
            BoxLayout:
                orientation: 'horizontal'
                size_hint: (None, None)
                size: (dp(130), dp(65))
                pos_hint: {'center_y': 0.5}
                spacing: dp(8)
                padding: dp(5)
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
                BoxLayout:
                    orientation: 'vertical'
                    spacing: dp(2)
                    Label:
                        text: app.esp_status
                        font_size: '10sp'
                        bold: True
                        halign: 'left'
                        text_size: self.size
                    Button:
                        text: "RESCAN"
                        font_size: '9sp'
                        size_hint_y: None
                        height: dp(25)
                        on_release: app.rescan_hardware()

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
                width: dp(65)
                background_normal: ''
                background_color: (0.7, 0.1, 0.1, 1)
                bold: True
                on_release: root.show_clear_confirmation()
            TextInput:
                id: ti
                multiline: False
                hint_text: "Type message..."
                on_text_validate: root.send_message()
            Button:
                text: "SEND"
                size_hint_x: None
                width: dp(75)
                background_normal: ''
                background_color: hex('#0047AB')
                bold: True
                on_release: root.send_message()
"""

class MessageBubble(BoxLayout):
    sender_name = StringProperty()
    message_text = StringProperty()
    timestamp = StringProperty()
    is_sender = BooleanProperty(True)
    is_failed = BooleanProperty(False)

class MainMenu(Screen): pass
class AboutScreen(Screen): pass

class MessagingScreen(Screen):
    def on_enter(self):
        self.ids.msg_list.clear_widgets()
        self.load_history()
        Clock.schedule_once(lambda dt: setattr(self.ids.scroll_view, 'scroll_y', 0), 0.1)

    def load_history(self):
        app = App.get_running_app()
        try:
            for key in sorted(app.store.keys()):
                d = app.store.get(key)
                self.add_bubble_ui(d['user'], d['text'], d['is_me'], d['time'], d.get('failed', False))
        except: pass

    def add_bubble_ui(self, user, text, is_me, timestamp, failed=False):
        bubble = MessageBubble(sender_name=user, message_text=text, timestamp=timestamp, is_sender=is_me, is_failed=failed)
        self.ids.msg_list.add_widget(bubble)
        Clock.schedule_once(lambda dt: setattr(self.ids.scroll_view, 'scroll_y', 0), 0.1)

    def send_message(self):
        app = App.get_running_app()
        val = self.ids.ti.text.strip()
        if not val: return
        threading.Thread(target=self._threaded_send, args=(val,)).start()
        self.ids.ti.text = ""

    def _threaded_send(self, val):
        app = App.get_running_app()
        transmission_failed = not (app.ser and app.ser.is_open)
        if not transmission_failed:
            try:
                app.ser.write(f"CDRRMO|{val}\n".encode('utf-8'))
            except:
                transmission_failed = True
        Clock.schedule_once(lambda dt: app.process_incoming("CDRRMO", val, True, transmission_failed))

    def save_logs_to_file(self):
        app = App.get_running_app()
        if not app.store.count():
            self.show_status_popup("No History", "There is no message history to be saved.")
            return

        filename = f"AltCom_Logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            with open(filename, "w") as f:
                f.write(f"AltCom 2.0 Emergency Communication Logs\\n")
                f.write(f"Exported on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\\n")
                f.write("-" * 40 + "\\n")
                for key in sorted(app.store.keys()):
                    d = app.store.get(key)
                    status = "[FAILED]" if d.get('failed') else ""
                    f.write(f"[{d['time']}] {d['user']}: {d['text']} {status}\\n")
            
            self.show_status_popup("Logs Saved", f"History exported successfully to:\\n{filename}")
        except Exception as e:
            self.show_status_popup("Error", f"Failed to save file:\\n{str(e)}")

    def show_status_popup(self, title, message):
        """Standard popup with an OK button to dismiss."""
        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        content.add_widget(Label(text=message, halign='center', valign='middle', text_size=(dp(250), None)))
        
        ok_btn = Button(text="OK", size_hint=(None, None), size=(dp(100), dp(45)), pos_hint={'center_x': 0.5}, bold=True)
        content.add_widget(ok_btn)
        
        popup = Popup(title=title, content=content, size_hint=(0.8, 0.4))
        ok_btn.bind(on_release=popup.dismiss)
        popup.open()

    def show_clear_confirmation(self):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        content.add_widget(Label(text="Permanently delete all chat history?"))
        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        yes_btn = Button(text="YES, CLEAR", background_normal='', background_color=(0.8, 0.2, 0.2, 1), bold=True)
        no_btn = Button(text="CANCEL", bold=True)
        btns.add_widget(yes_btn)
        btns.add_widget(no_btn)
        content.add_widget(btns)
        popup = Popup(title="Confirm Delete", content=content, size_hint=(0.8, 0.35))
        yes_btn.bind(on_release=lambda x: self.confirm_clear(popup))
        no_btn.bind(on_release=popup.dismiss)
        popup.open()

    def confirm_clear(self, popup_instance):
        app = App.get_running_app()
        app.store.clear()
        self.ids.msg_list.clear_widgets()
        popup_instance.dismiss()

class MainApp(App):
    unread_count = NumericProperty(0)
    is_connected = BooleanProperty(False)
    esp_status = StringProperty("DISCONNECTED")
    store = JsonStore('chat_history.dat')
    ser = None

    def build(self):
        Builder.load_string(KV)
        self.rescan_hardware()
        Clock.schedule_interval(self.check_serial, 0.2)
        sm = ScreenManager()
        sm.add_widget(MainMenu(name='main_menu'))
        sm.add_widget(AboutScreen(name='about_page'))
        sm.add_widget(MessagingScreen(name='messaging_page'))
        return sm

    def play_notif_sound(self):
        sound = SoundLoader.load('notify.mp3')
        if sound: sound.play()

    def process_incoming(self, user, text, is_me, failed=False):
        dt_string = datetime.now().strftime("%b %d, %H:%M")
        store_key = f"{datetime.now().timestamp()}_{random.randint(0,1000)}"
        self.store.put(store_key, user=user, text=text, is_me=is_me, time=dt_string, failed=failed)

        if self.root.current == 'messaging_page':
            self.root.get_screen('messaging_page').add_bubble_ui(user, text, is_me, dt_string, failed)
        elif not is_me:
            self.unread_count += 1
            self.play_notif_sound()

    def check_serial(self, dt):
        if self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if "|" in line:
                        s, m = line.split("|", 1)
                        self.process_incoming(s, m, False)
                        self.play_notif_sound()
            except:
                self.is_connected = False
                self.esp_status = "DISCONNECTED"

    def rescan_hardware(self):
        ports = serial.tools.list_ports.comports()
        for p in ports:
            if any(x in p.description.upper() for x in ["CP210", "CH340", "USB", "UART"]):
                try:
                    self.ser = serial.Serial(p.device, 9600, timeout=0.1)
                    self.esp_status = "AC2 CONNECTED"
                    self.is_connected = True 
                    return
                except: pass
        self.is_connected = False 
        self.esp_status = "DISCONNECTED"

if __name__ == '__main__':
    MainApp().run()