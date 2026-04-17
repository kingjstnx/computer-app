import serial
import serial.tools.list_ports
from datetime import datetime
import threading
import os
import sys

from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.properties import StringProperty, BooleanProperty
from kivy.metrics import dp
from kivy.uix.button import Button

DELIVERY_ACK_TEXTS = {"message received", "delivered", "message delivered"}
MESSAGE_PREFIX = "MSG|"

BAGUIO_BARANGAYS = [
    "A. Bonifacio-Caguioa-Rimando (ABCR)",
    "Abanao-Zandueta-Kayong-Chugum-Otek (AZKCO)",
    "Alfonso Tabora",
    "Ambiong",
    "Andres Bonifacio (Lower Bokawkan)",
    "Apugan-Loakan",
    "Asin Road",
    "Atok Trail",
    "Aurora Hill Proper (Malvar-Sgt. Floresca)",
    "Aurora Hill, North Central",
    "Aurora Hill, South Central",
    "Bakakeng Central",
    "Bakakeng North",
    "Bal-Marcoville (Marcoville)",
    "Balsigan",
    "Bayan Park East",
    "Bayan Park Village",
    "Bayan Park West (Bayan Park, Leonila Hill)",
    "BGH Compound",
    "Brookside",
    "Brookspoint",
    "Cabinet Hill-Teacher's Camp",
    "Camdas Subdivision",
    "Camp 7",
    "Camp 8",
    "Camp Allen",
    "Campo Filipino",
    "City Camp Central",
    "City Camp Proper",
    "Country Club Village",
    "Cresencia Village",
    "Dagsian, Lower",
    "Dagsian, Upper",
    "Dizon Subdivision",
    "Dominican Hill-Mirador",
    "Dontogan",
    "DPS Compound",
    "Engineers' Hill",
    "Fairview Village",
    "Ferdinand (Happy Homes-Campo Sioco)",
    "Fort del Pilar",
    "Gabriela Silang",
    "General Emilio F. Aguinaldo (Quirino-Magsaysay, Lower)",
    "General Luna, Lower",
    "General Luna, Upper",
    "Gibraltar",
    "Greenwater Village",
    "Guisad Central",
    "Guisad Sorong",
    "Happy Hollow",
    "Happy Homes (Happy Homes-Lucban)",
    "Harrison-Claudio Carantes",
    "Hillside",
    "Holy Ghost Extension",
    "Holy Ghost Proper",
    "Honeymoon (Honeymoon-Holy Ghost)",
    "Imelda R. Marcos (La Salle)",
    "Imelda Village",
    "Irisan",
    "Kabayanihan",
    "Kagitingan",
    "Kayang Extension",
    "Kayang-Hilltop",
    "Kias",
    "Legarda-Burnham-Kisad",
    "Liwanag-Loakan",
    "Loakan Proper",
    "Lopez Jaena",
    "Lourdes Subdivision Extension",
    "Lourdes Subdivision, Lower",
    "Lourdes Subdivision, Proper",
    "Lualhati",
    "Lucnab",
    "Magsaysay Private Road",
    "Magsaysay, Lower",
    "Magsaysay, Upper",
    "Malcolm Square-Perfecto (Jose Abad Santos)",
    "Manuel A. Roxas",
    "Market Subdivision, Upper",
    "Middle Quezon Hill Subdivision (Quezon Hill Middle)",
    "Military Cut-off",
    "Mines View Park",
    "Modern Site, East",
    "Modern Site, West",
    "MRR-Queen of Peace",
    "New Lucban",
    "Outlook Drive",
    "Pacdal",
    "Padre Burgos",
    "Padre Zamora",
    "Palma-Urbano (Carino-Palma)",
    "Phil-Am",
    "Pinget",
    "Pinsao Pilot Project",
    "Pinsao Proper",
    "Poliwes",
    "Pucsusan",
    "Quezon Hill Proper",
    "Quezon Hill, Upper",
    "Quirino Hill, East",
    "Quirino Hill, Lower",
    "Quirino Hill, Middle",
    "Quirino Hill, West",
    "Quirino-Magsaysay, Upper (Upper QM)",
    "Rizal Monument Area",
    "Rock Quarry, Lower",
    "Rock Quarry, Middle",
    "Rock Quarry, Upper",
    "Saint Joseph Village",
    "Salud Mitra",
    "San Antonio Village",
    "San Luis Village",
    "San Roque Village",
    "San Vicente",
    "Sanitary Camp, North",
    "Sanitary Camp, South",
    "Santa Escolastica",
    "Santo Rosario",
    "Santo Tomas Proper",
    "Santo Tomas School Area",
    "Scout Barrio",
    "Session Road Area",
    "Slaughter House Area (Santo Nino Slaughter)",
    "SLU-SVP Housing Village",
    "South Drive",
    "Teodora Alonzo",
    "Trancoville",
    "Victoria Village",
]


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path).replace("\\", "/")


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.abspath(".")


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
        padding: [dp(18), dp(20), dp(18), dp(24)]
        spacing: dp(14)
        ScrollView:
            do_scroll_x: False
            bar_width: dp(4)
            AnchorLayout:
                anchor_x: 'center'
                anchor_y: 'top'
                size_hint_y: None
                height: about_card.height + dp(20)
                BoxLayout:
                    id: about_card
                    orientation: 'vertical'
                    size_hint: (None, None)
                    width: root.width - dp(36)
                    height: self.minimum_height
                    padding: [dp(18), dp(24), dp(18), dp(24)]
                    spacing: dp(12)
                    canvas.before:
                        Color:
                            rgba: (1, 1, 1, 0.82)
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(18)]
                    Image:
                        source: app.get_asset('logo.png')
                        size_hint_y: None
                        height: dp(90)
                        fit_mode: "contain"
                    Label:
                        text: "PROJECT TITLE"
                        font_size: '17sp'
                        bold: True
                        color: (0, 0, 0, 1)
                        size_hint_y: None
                        height: self.texture_size[1]
                        text_size: (self.width, None)
                        halign: 'center'
                    Label:
                        text: "AltCom 2.0: A LoRa-Based Alternative Emergency\\nCommunication System Supporting Resilient\\nInfrastructure and Disaster-Risk Reduction"
                        font_size: '14sp'
                        color: (0, 0, 0, 1)
                        size_hint_y: None
                        height: self.texture_size[1]
                        text_size: (self.width, None)
                        halign: 'center'
                    Label:
                        text: "RESEARCH PROMOTER"
                        font_size: '17sp'
                        bold: True
                        color: (0, 0, 0, 1)
                        size_hint_y: None
                        height: self.texture_size[1]
                        text_size: (self.width, None)
                        halign: 'center'
                    Label:
                        text: "Engr. Zenaida L. Agustin"
                        font_size: '15sp'
                        color: (0, 0, 0, 1)
                        size_hint_y: None
                        height: self.texture_size[1]
                        text_size: (self.width, None)
                        halign: 'center'
                    Label:
                        text: "RESEARCH MEMBERS"
                        font_size: '17sp'
                        bold: True
                        color: (0, 0, 0, 1)
                        size_hint_y: None
                        height: self.texture_size[1]
                        text_size: (self.width, None)
                        halign: 'center'
                    Label:
                        text: "Fredmar Andrada  |  Justine Arizo\\nRichard Berto  |  June Calanoga\\nRussel Cawayan  |  James Ibarra\\nJoshtein Mangaoang  |  Jairus Martes"
                        font_size: '14sp'
                        color: (0, 0, 0, 1)
                        size_hint_y: None
                        height: self.texture_size[1]
                        text_size: (self.width, None)
                        halign: 'center'
        Button:
            text: "BACK"
            size_hint_y: None
            height: dp(54)
            background_normal: ''
            background_color: hex('#0047AB')
            bold: True
            on_release: app.root.current = 'main_menu'

<MessagingScreen>:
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
                size_hint_x: None
                width: dp(55)
                allow_stretch: True
                keep_ratio: True
                pos_hint: {'center_y': 0.5}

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
    ALL_BARANGAYS = ["CDRRMO MAIN OFFICE", *BAGUIO_BARANGAYS]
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


class MainMenu(Screen):
    pass


class AboutScreen(Screen):
    pass


class MessagingScreen(Screen):
    def clear_messages(self):
        self.ids.msg_list.clear_widgets()

    def export_logs(self):
        base = get_base_dir()
        folder = os.path.join(base, "logs")
        if not os.path.exists(folder):
            os.makedirs(folder)

        timestamp_str = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = os.path.join(folder, f"LOG_{timestamp_str}.txt")

        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"Station: {App.get_running_app().barangay_name}\n\n")
                messages = reversed(self.ids.msg_list.children)
                for bubble in messages:
                    if isinstance(bubble, MessageBubble):
                        f.write(f"[{bubble.timestamp}] {bubble.sender_name}: {bubble.message_text}\n")

            self.ids.save_logs_btn.text = "SAVED"
            Clock.schedule_once(lambda dt: setattr(self.ids.save_logs_btn, 'text', 'EXPORT'), 2)
        except Exception as e:
            print(f"Export failed: {e}")

    def mark_message_delivered(self, msg_id=None):
        for bubble in self.ids.msg_list.children:
            if not isinstance(bubble, MessageBubble):
                continue
            if not bubble.is_sender or bubble.is_failed:
                continue
            if bubble.delivery_status == "Delivered":
                continue
            if msg_id and bubble.msg_id != msg_id:
                continue
            bubble.delivery_status = "Delivered"
            return True
        return False

    def add_bubble_ui(self, user, text, is_me, timestamp, msg_id, failed=False, error_type="NONE"):
        bubble = MessageBubble(
            sender_name=user,
            message_text=text,
            timestamp=timestamp,
            msg_id=msg_id,
            is_sender=is_me,
            is_failed=failed,
            error_type=error_type
        )
        self.ids.msg_list.add_widget(bubble)
        Clock.schedule_once(lambda dt: setattr(self.ids.scroll_view, 'scroll_y', 0), 0.1)

    def send_message(self):
        app = App.get_running_app()
        val = self.ids.ti.text.strip()
        if not val:
            return
        msg_id = str(int(datetime.now().timestamp()))

        if not (app.ser and app.ser.is_open):
            app.process_incoming(app.barangay_name, val, True, msg_id, True, "OFFLINE")
        else:
            threading.Thread(target=self._threaded_send, args=(val, msg_id), daemon=True).start()
        self.ids.ti.text = ""

    def _threaded_send(self, val, msg_id):
        app = App.get_running_app()
        try:
            payload = app.build_outgoing_payload(val)
            app.ser.write(f"{payload}\n".encode('utf-8'))
            Clock.schedule_once(lambda dt: app.process_incoming(app.barangay_name, val, True, msg_id))
        except Exception:
            Clock.schedule_once(lambda dt: app.process_incoming(app.barangay_name, val, True, msg_id, True, "HW_ERR"))


class MainApp(App):
    is_connected = BooleanProperty(False)
    esp_status = StringProperty("AC2 SCANNING...")
    barangay_name = StringProperty("CDRRMO MAIN OFFICE")
    ser = None
    serial_port_name = ""
    notification_sound = None

    def build(self):
        Builder.load_string(KV)
        self.notification_sound = SoundLoader.load(self.get_asset("notify.mp3"))
        self.auto_scan()
        Clock.schedule_interval(self.check_serial_and_status, 0.05)
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login_page'))
        sm.add_widget(MainMenu(name='main_menu'))
        sm.add_widget(AboutScreen(name='about_page'))
        sm.add_widget(MessagingScreen(name='messaging_page'))
        return sm

    def get_asset(self, name):
        return resource_path(name)

    def build_outgoing_payload(self, text):
        safe_sender = self.barangay_name.replace("|", "/").strip() or "DEVICE"
        safe_text = text.replace("\n", " ").strip()
        return f"{MESSAGE_PREFIX}{safe_sender}|{safe_text}"

    def play_receive_notification(self):
        if self.notification_sound is None:
            return
        try:
            self.notification_sound.stop()
        except Exception:
            pass
        try:
            self.notification_sound.play()
        except Exception as exc:
            print(f"Notification sound failed: {exc}")

    def serial_port_is_available(self):
        if not self.serial_port_name:
            return False
        try:
            return any(p.device == self.serial_port_name for p in serial.tools.list_ports.comports())
        except Exception as exc:
            print(f"Port availability check failed: {exc}")
            return False

    def is_delivery_ack(self, user, text):
        normalized = text.strip().lower()
        if text.startswith("ACK|"):
            return True
        if normalized not in DELIVERY_ACK_TEXTS:
            return False

        normalized_user = user.strip().upper()
        return (
            normalized_user in {"DEVICE", "REMOTE", "SYSTEM"}
            or normalized_user.isdigit()
        )

    def parse_serial_line(self, line):
        clean_line = line.strip()
        if not clean_line:
            return None
        if clean_line == "AC2":
            return ("SYSTEM", "AC2")

        nested_msg_marker = f"|{MESSAGE_PREFIX}"
        if not clean_line.startswith(MESSAGE_PREFIX) and nested_msg_marker in clean_line:
            clean_line = clean_line.split(nested_msg_marker, 1)[1]
            clean_line = f"{MESSAGE_PREFIX}{clean_line}"

        nested_ack_marker = "|ACK|"
        if not clean_line.startswith("ACK|") and nested_ack_marker in clean_line:
            clean_line = clean_line.split(nested_ack_marker, 1)[1]
            clean_line = f"ACK|{clean_line}"

        if clean_line.startswith("ACK|"):
            return ("SYSTEM", clean_line)
        if clean_line.startswith(MESSAGE_PREFIX):
            parts = clean_line.split("|", 2)
            if len(parts) == 3:
                _, sender, message = parts
                return (sender.strip() or "DEVICE", message)
        if "|" in clean_line:
            sender, message = clean_line.split("|", 1)
            return (sender.strip() or "DEVICE", message)
        return ("DEVICE", clean_line)

    def process_incoming(self, user, text, is_me, msg_id, failed=False, error_type="NONE"):
        dt = datetime.now().strftime("%H:%M:%S")

        if text.strip() == "AC2":
            self.is_connected = True
            if self.ser and self.ser.is_open:
                self.esp_status = f"CONNECTED ({self.ser.port})"
            else:
                self.esp_status = "CONNECTED TO AC2"
            return

        if self.is_delivery_ack(user, text):
            ack_payload = text.split("|", 1)[1].strip() if "|" in text else ""
            ack_msg_id = ack_payload if ack_payload.isdigit() else None
            self.root.get_screen('messaging_page').mark_message_delivered(ack_msg_id)
            return

        if not is_me and text.strip():
            self.play_receive_notification()

        if self.root.current == 'messaging_page':
            self.root.get_screen('messaging_page').add_bubble_ui(
                user, text, is_me, dt, msg_id, failed, error_type
            )

    def check_serial_and_status(self, dt):
        if self.ser and self.ser.is_open:
            try:
                if not self.serial_port_is_available():
                    try:
                        self.ser.close()
                    except Exception:
                        pass
                    self.ser = None
                    self.serial_port_name = ""
                    self.is_connected = False
                    self.esp_status = "PLUG IN DEVICE"
                    return
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if not line:
                        return

                    parsed = self.parse_serial_line(line)
                    if not parsed:
                        return

                    sender, msg = parsed
                    self.process_incoming(sender, msg, False, "0")
            except Exception as e:
                print(f"DEBUG SERIAL ERROR: {e}")
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None
                self.serial_port_name = ""
                self.is_connected = False
                self.esp_status = "PLUG IN DEVICE"
        else:
            self.auto_scan()

    def auto_scan(self):
        for p in serial.tools.list_ports.comports():
            if any(x in p.description.upper() for x in ["USB", "UART", "CP210", "CH340"]):
                try:
                    self.ser = serial.Serial(p.device, 115200, timeout=0.1)
                    self.serial_port_name = p.device
                    self.is_connected = True
                    self.esp_status = f"CONNECTED ({p.device})"
                    return
                except Exception:
                    pass
        self.serial_port_name = ""
        self.is_connected = False
        self.esp_status = "PLUG IN DEVICE"


if __name__ == '__main__':
    MainApp().run()
