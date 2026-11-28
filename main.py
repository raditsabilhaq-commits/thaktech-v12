from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line, Rectangle
from kivy.clock import Clock
from kivy.metrics import dp
import threading, time, random

BG_DARK = (0.06, 0.06, 0.07, 1)
CARD_DARK = (0.12, 0.12, 0.14, 1)
CARD_GOLD = (0.16, 0.14, 0.08, 1)
GOLD = (1, 0.84, 0, 1)
GOLD_DARK = (0.85, 0.65, 0.1, 1)
WHITE = (1, 1, 1, 1)
GREY = (0.65, 0.65, 0.68, 1)
RED = (1, 0.25, 0.25, 1)

class Card(BoxLayout):
    def __init__(self, bg=CARD_DARK, border=GOLD_DARK, **kwargs):
        super().__init__(**kwargs)
        self.padding = dp(14)
        self.spacing = dp(6)
        with self.canvas.before:
            Color(*bg)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
            Color(*border)
            self.line = Line(rounded_rectangle=(self.pos[0], self.pos[1], self.size[0], self.size[1], dp(18)), width=1.1)
        self.bind(pos=self.update, size=self.update)
    def update(self, *a):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.line.rounded_rectangle = (self.pos[0], self.pos[1], self.size[0], self.size[1], dp(18))

class GraphWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.series = []
        self.bind(pos=self.draw, size=self.draw)
    def set_series(self, series):
        self.series = series
        self.draw()
    def draw(self, *a):
        self.canvas.clear()
        if self.width < 10 or self.height < 10:
            return
        with self.canvas:
            Color(0.08, 0.08, 0.1, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(0.25, 0.25, 0.3, 1)
            for i in range(1, 4):
                y = self.y + self.height * i / 4
                Line(points=[self.x, y, self.x + self.width, y], width=0.7)
            for hist, color, maxv in self.series:
                if not hist or len(hist) < 2 or maxv == 0:
                    continue
                Color(*color)
                pts = []
                n = len(hist)
                for idx, v in enumerate(hist):
                    x = self.x + (self.width * idx / max(1, n - 1))
                    norm = max(0, min(1, v / maxv))
                    y = self.y + dp(6) + (self.height - dp(12)) * norm
                    pts.extend([x, y])
                if len(pts) >= 4:
                    Line(points=pts, width=1.8, joint='round', cap='round')

def decode_dtc(b1, b2):
    first = ["P","C","B","U"][(b1 >> 6) & 0x3]
    second = (b1 >> 4) & 0x3
    third = b1 & 0x0F
    return f"{first}{second}{third}{b2:02X}"

class ThakApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sock = None
        self.stream_in = None
        self.stream_out = None
        self.connected = False
        self.running = True
        self.lock = threading.Lock()
        self.loop_running = False  # FIX V3.3 - kunci biar thread ga dobel
        self.real_rpm = 0
        self.real_suhu = 0
        self.real_speed = 0
        self.real_volt = 0.0
        self.real_throttle = 0
        self.real_load = 0
        self.real_intake = 0
        self.real_timing = 0
        self.hist_rpm = []
        self.hist_suhu = []
        self.hist_volt = []
        self.hist_speed = []
        self.hist_throttle = []
        self.hist_load = []
        self.hist_intake = []
        self.hist_timing = []
        self.sim_mode = False

    def build(self):
        root = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with root.canvas.before:
            Color(*BG_DARK)
            self.bg_rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[0])
        root.bind(pos=lambda *a: setattr(self.bg_rect, 'pos', root.pos), size=lambda *a: setattr(self.bg_rect, 'size', root.size))

        top = BoxLayout(size_hint_y=None, height=dp(38), padding=[dp(10), dp(6)])
        with top.canvas.before:
            Color(0.15, 0.05, 0.05, 1)
            self.top_rect = RoundedRectangle(pos=top.pos, size=top.size, radius=[dp(12)])
        top.bind(pos=lambda *a: setattr(self.top_rect, 'pos', top.pos), size=lambda *a: setattr(self.top_rect, 'size', top.size))
        self.lbl_status = Label(text='● REAL MODE - Belum konek ELM327', font_size=dp(11), bold=True, color=RED, halign='left', valign='middle')
        self.lbl_status.bind(size=self.lbl_status.setter('text_size'))
        top.add_widget(self.lbl_status)
        root.add_widget(top)

        scroll = ScrollView(scroll_timeout=150, scroll_distance=dp(10))
        main = BoxLayout(orientation='vertical', spacing=dp(12), size_hint_y=None, padding=[dp(2), dp(2)])
        main.bind(minimum_height=main.setter('height'))
        self.scroll = scroll

        main.add_widget(Label(text='[b][color=FFD700]THAKTECH[/color] [color=FFFFFF]ULTIMATE[/color][/b]', markup=True, font_size=dp(30), size_hint_y=None, height=dp(36), halign='center'))
        main.add_widget(Label(text='SMART DIAGNOSTIC SYSTEM  •  REAL OBD', font_size=dp(11), bold=True, color=GREY, size_hint_y=None, height=dp(16), halign='center'))
        main.add_widget(Label(text='[b][color=00BFFF]◆ ARTIFICIAL PITSTOP - MODE REAL V3.3 ◆[/color][/b]', markup=True, font_size=dp(10), size_hint_y=None, height=dp(18), halign='center'))

        c = Card(bg=CARD_GOLD, border=GOLD, orientation='vertical', size_hint_y=None, height=dp(128))
        c.add_widget(Label(text='[b][color=FFD700]HASIL SCAN - HONDA[/color][/b]', markup=True, font_size=dp(16), size_hint_y=None, height=dp(24)))
        self.lbl_dtc = Label(text='Belum scan - Klik SCAN DTC setelah konek', font_size=dp(12), color=WHITE, size_hint_y=None, height=dp(42), halign='left', valign='top')
        self.lbl_dtc.bind(size=self.lbl_dtc.setter('text_size'))
        c.add_widget(self.lbl_dtc)
        c.add_widget(Label(text='Motor: Honda Beat / Vario  •  ELM327 Real', font_size=dp(10), color=GREY, size_hint_y=None, height=dp(16)))
        main.add_widget(c)

        k = Card(bg=CARD_DARK, border=(0.3,0.3,0.35,1), orientation='vertical', size_hint_y=None, height=dp(118))
        k.add_widget(Label(text='[b][color=FFFFFF]KESEHATAN MESIN (REAL)[/color][/b]', markup=True, font_size=dp(14), size_hint_y=None, height=dp(24)))
        self.lbl_mesin = Label(text='Mesin: - % (Tunggu konek)', font_size=dp(12), color=WHITE, size_hint_y=None, height=dp(22))
        self.lbl_baterai = Label(text='Baterai: - % (Tunggu konek)', font_size=dp(12), color=WHITE, size_hint_y=None, height=dp(22))
        self.lbl_listrik = Label(text='Kelistrikan: - % (Tunggu konek)', font_size=dp(12), color=WHITE, size_hint_y=None, height=dp(22))
        k.add_widget(self.lbl_mesin); k.add_widget(self.lbl_baterai); k.add_widget(self.lbl_listrik)
        main.add_widget(k)

        main.add_widget(Label(text='[b][color=FFD700]DATA UTAMA[/color][/b]', markup=True, font_size=dp(12), size_hint_y=None, height=dp(20)))
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(230))
        self.lbl_rpm = Label(text='[b][color=FFFFFF]RPM[/color][/b]\n[color=00BFFF][b]- -[/b][/color]\n[color=AAAAAA]min-1 • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        self.lbl_suhu = Label(text='[b][color=FFFFFF]SUHU[/color][/b]\n[color=FF8C00][b]- -[/b][/color]\n[color=AAAAAA]COOLANT • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        self.lbl_aki = Label(text='[b][color=FFFFFF]AKI[/color][/b]\n[color=32CD32][b]- -[/b][/color]\n[color=AAAAAA]VOLTASE • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        self.lbl_speed = Label(text='[b][color=FFFFFF]SPEED[/color][/b]\n[color=FFD700][b]- -[/b][/color]\n[color=AAAAAA]km/h • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        for lbl in [self.lbl_rpm, self.lbl_suhu, self.lbl_aki, self.lbl_speed]:
            box = Card(bg=CARD_DARK, border=(0.3,0.3,0.35,1), orientation='vertical', size_hint_y=None, height=dp(108))
            box.add_widget(lbl)
            grid.add_widget(box)
        main.add_widget(grid)

        main.add_widget(Label(text='[b][color=00BFFF]DATA LANJUTAN - SENSOR[/color][/b]', markup=True, font_size=dp(12), size_hint_y=None, height=dp(20)))
        grid2 = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(230))
        self.lbl_throttle = Label(text='[b][color=FFFFFF]THROTTLE[/color][/b]\n[color=FF00FF][b]- -[/b][/color]\n[color=AAAAAA]% Gas • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        self.lbl_load = Label(text='[b][color=FFFFFF]BEBAN MESIN[/color][/b]\n[color=FF4500][b]- -[/b][/color]\n[color=AAAAAA]% Load • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        self.lbl_intake = Label(text='[b][color=FFFFFF]SUHU UDARA[/color][/b]\n[color=00FFFF][b]- -[/b][/color]\n[color=AAAAAA]Intake • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        self.lbl_timing = Label(text='[b][color=FFFFFF]TIMING[/color][/b]\n[color=FFFF00][b]- -[/b][/color]\n[color=AAAAAA]Pengapian • Belum Konek[/color]', markup=True, font_size=dp(15), halign='center')
        for lbl in [self.lbl_throttle, self.lbl_load, self.lbl_intake, self.lbl_timing]:
            box = Card(bg=CARD_DARK, border=(0.2,0.5,0.9,1), orientation='vertical', size_hint_y=None, height=dp(108))
            box.add_widget(lbl)
            grid2.add_widget(box)
        main.add_widget(grid2)

        g1 = Card(bg=CARD_DARK, border=(1,0.84,0,1), orientation='vertical', size_hint_y=None, height=dp(210))
        g1.add_widget(Label(text='[b][color=FFD700]GRAFIK LIVE - DATA UTAMA[/color][/b]', markup=True, font_size=dp(12), size_hint_y=None, height=dp(20)))
        g1.add_widget(Label(text='[color=00BFFF]● RPM[/color]  [color=FF8C00]● SUHU[/color]  [color=32CD32]● AKI[/color]  [color=FFD700]● SPEED[/color]', markup=True, font_size=dp(11), size_hint_y=None, height=dp(18), halign='center'))
        self.graph1 = GraphWidget(size_hint_y=None, height=dp(130))
        g1.add_widget(self.graph1)
        self.lbl_g1 = Label(text='Belum ada data - Konek dulu', font_size=dp(11), color=WHITE, size_hint_y=None, height=dp(20), halign='center')
        g1.add_widget(self.lbl_g1)
        main.add_widget(g1)

        g2c = Card(bg=CARD_DARK, border=(0.2,0.6,0.9,1), orientation='vertical', size_hint_y=None, height=dp(210))
        g2c.add_widget(Label(text='[b][color=00BFFF]GRAFIK LIVE - SENSOR[/color][/b]', markup=True, font_size=dp(12), size_hint_y=None, height=dp(20)))
        g2c.add_widget(Label(text='[color=FF00FF]● THROTTLE[/color]  [color=FF4500]● BEBAN[/color]  [color=00FFFF]● UDARA[/color]  [color=FFFF00]● TIMING[/color]', markup=True, font_size=dp(11), size_hint_y=None, height=dp(18), halign='center'))
        self.graph2 = GraphWidget(size_hint_y=None, height=dp(130))
        g2c.add_widget(self.graph2)
        self.lbl_g2 = Label(text='Belum ada data - Konek dulu', font_size=dp(11), color=WHITE, size_hint_y=None, height=dp(20), halign='center')
        g2c.add_widget(self.lbl_g2)
        main.add_widget(g2c)

        btns = [('KONEK ELM327', self.konek, GOLD), ('LIVE DATA', self.live, (0.1,0.5,0.9,1)), ('SCAN DTC', self.scan, (0.1,0.5,0.9,1)),
                ('HAPUS DTC', self.hapus, (0.9,0.3,0.2,1)), ('SIMULASI', self.simulasi, (0.6,0.3,0.9,1)), ('PUTUS', self.putus, (0.35,0.35,0.38,1))]
        g2 = GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(112))
        for txt, fn, col in btns:
            b = Button(text=txt, font_size=dp(10), bold=True, color=(0,0,0,1) if txt=='KONEK ELM327' else WHITE, background_normal='', background_color=col, size_hint_y=None, height=dp(46))
            b.bind(on_release=fn)
            g2.add_widget(b)
        main.add_widget(g2)

        scroll.add_widget(main)
        root.add_widget(scroll)

        nav = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(6))
        for t, fn in [('Home', self.nav_home), ('Scan', self.scan), ('Grafik', self.nav_grafik), ('Remap', self.remap), ('Profil', self.dummy)]:
            is_home = t=='Home'
            b = Button(text=t, font_size=dp(12), bold=True, color=(0,0,0,1) if is_home else WHITE, background_normal='', background_color=GOLD if is_home else (0.18,0.18,0.2,1))
            b.bind(on_release=fn)
            nav.add_widget(b)
        root.add_widget(nav)
        Clock.schedule_interval(self.update_ui, 0.5)
        return root

    def send_cmd(self, cmd):
        if self.sim_mode:
            return "SIM"
        if not self.sock:
            return ""
        with self.lock:
            try:
                self.stream_out.write((cmd + "\r").encode())
                self.stream_out.flush()
                time.sleep(0.22)
                buf = b""
                start = time.time()
                while time.time() - start < 2.0:
                    try:
                        if self.stream_in.available() > 0:
                            b = self.stream_in.read()
                            if b == -1:
                                break
                            buf += bytes([b])
                            if b == ord('>'):
                                break
                        else:
                            time.sleep(0.05)
                    except:
                        break
                return buf.decode(errors='ignore')
            except Exception as e:
                return f"ERR {e}"

    def parse_obd(self, resp, pid):
        try:
            resp = resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip()
            parts = [p for p in resp.split() if len(p)==2]
            for i in range(len(parts)-1):
                if parts[i]=="41" and parts[i+1]==pid:
                    data = parts[i+2:]
                    if pid=="0C" and len(data)>=2:
                        return ((int(data[0],16)*256)+int(data[1],16))/4
                    if pid=="05" and len(data)>=1:
                        return int(data[0],16)-40
                    if pid=="0D" and len(data)>=1:
                        return int(data[0],16)
                    if pid=="42" and len(data)>=2:
                        return ((int(data[0],16)*256)+int(data[1],16))/1000
                    if pid=="11" and len(data)>=1:
                        return int(data[0],16)*100/255
                    if pid=="04" and len(data)>=1:
                        return int(data[0],16)*100/255
                    if pid=="0F" and len(data)>=1:
                        return int(data[0],16)-40
                    if pid=="0E" and len(data)>=1:
                        return int(data[0],16)/2 - 64
            return None
        except:
            return None

    def parse_dtc(self, resp):
        try:
            resp = resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip()
            parts = [p for p in resp.split() if len(p)==2]
            if "43" not in parts:
                return []
            idx = parts.index("43")
            data = parts[idx+1:]
            codes = []
            for i in range(0, len(data)-1, 2):
                b1 = int(data[i], 16)
                b2 = int(data[i+1], 16)
                if b1 == 0 and b2 == 0:
                    continue
                codes.append(decode_dtc(b1, b2))
            return codes
        except:
            return []

    # --- FIX V3.3: LOOP DIKUNCI, GA BISA DOBEL ---
    def obd_loop(self):
        if self.loop_running:
            return
        self.loop_running = True
        while self.running and (self.connected or self.sim_mode):
            try:
                if self.sim_mode:
                    self.real_rpm = random.randint(1200, 2800)
                    self.real_suhu = random.randint(72, 88)
                    self.real_speed = random.randint(0, 45)
                    self.real_volt = round(random.uniform(13.2, 14.1), 1)
                    self.real_throttle = random.randint(10, 65)
                    self.real_load = random.randint(25, 70)
                    self.real_intake = random.randint(30, 38)
                    self.real_timing = random.randint(8, 22)
                else:
                    for pid, attr in [("0C","rpm"),("05","suhu"),("0D","speed"),("42","volt"),("11","throttle"),("04","load"),("0F","intake"),("0E","timing")]:
                        if not self.connected or self.sim_mode:
                            break
                        r = self.send_cmd(f"01{pid}")
                        v = self.parse_obd(r, pid)
                        if v is None: continue
                        if attr=="rpm": self.real_rpm = int(v)
                        elif attr=="suhu": self.real_suhu = int(v)
                        elif attr=="speed": self.real_speed = int(v)
                        elif attr=="volt": self.real_volt = round(v, 1)
                        elif attr=="throttle": self.real_throttle = int(v)
                        elif attr=="load": self.real_load = int(v)
                        elif attr=="intake": self.real_intake = int(v)
                        elif attr=="timing": self.real_timing = int(v)
                self.hist_rpm.append(self.real_rpm)
                self.hist_suhu.append(self.real_suhu)
                self.hist_volt.append(self.real_volt)
                self.hist_speed.append(self.real_speed)
                self.hist_throttle.append(self.real_throttle)
                self.hist_load.append(self.real_load)
                self.hist_intake.append(self.real_intake)
                self.hist_timing.append(self.real_timing)
                for h in [self.hist_rpm, self.hist_suhu, self.hist_volt, self.hist_speed, self.hist_throttle, self.hist_load, self.hist_intake, self.hist_timing]:
                    if len(h) > 20: h.pop(0)
            except Exception as e:
                print("OBD loop err", e)
            time.sleep(0.6)
        self.loop_running = False

    def update_ui(self, dt):
        if not self.connected and not self.sim_mode:
            return
        mode = "SIM" if self.sim_mode else "REAL"
        self.lbl_rpm.text = f'[b][color=FFFFFF]RPM[/color][/b]\n[color=00BFFF][b]{self.real_rpm}[/b][/color]\n[color=AAAAAA]min-1 • {mode}[/color]'
        self.lbl_suhu.text = f'[b][color=FFFFFF]SUHU[/color][/b]\n[color=FF8C00][b]{self.real_suhu}°C[/b][/color]\n[color=AAAAAA]COOLANT • {mode}[/color]'
        self.lbl_aki.text = f'[b][color=FFFFFF]AKI[/color][/b]\n[color=32CD32][b]{self.real_volt}V[/b][/color]\n[color=AAAAAA]VOLTASE • {mode}[/color]'
        self.lbl_speed.text = f'[b][color=FFFFFF]SPEED[/color][/b]\n[color=FFD700][b]{self.real_speed}[/b][/color]\n[color=AAAAAA]km/h • {mode}[/color]'
        self.lbl_throttle.text = f'[b][color=FFFFFF]THROTTLE[/color][/b]\n[color=FF00FF][b]{self.real_throttle}%[/b][/color]\n[color=AAAAAA]Gas • {mode}[/color]'
        self.lbl_load.text = f'[b][color=FFFFFF]BEBAN MESIN[/color][/b]\n[color=FF4500][b]{self.real_load}%[/b][/color]\n[color=AAAAAA]Load • {mode}[/color]'
        self.lbl_intake.text = f'[b][color=FFFFFF]SUHU UDARA[/color][/b]\n[color=00FFFF][b]{self.real_intake}°C[/b][/color]\n[color=AAAAAA]Intake • {mode}[/color]'
        self.lbl_timing.text = f'[b][color=FFFFFF]TIMING[/color][/b]\n[color=FFFF00][b]{self.real_timing}°[/b][/color]\n[color=AAAAAA]Pengapian • {mode}[/color]'
        self.graph1.set_series([
            (self.hist_rpm, (0, 0.75, 1, 1), 4000),
            (self.hist_suhu, (1, 0.55, 0, 1), 120),
            (self.hist_volt, (0.2, 0.8, 0.2, 1), 16),
            (self.hist_speed, (1, 0.84, 0, 1), 120),
        ])
        self.graph2.set_series([
            (self.hist_throttle, (1, 0, 1, 1), 100),
            (self.hist_load, (1, 0.27, 0, 1), 100),
            (self.hist_intake, (0, 1, 1, 1), 80),
            (self.hist_timing, (1, 1, 0, 1), 40),
        ])
        self.lbl_g1.text = f'RPM {self.real_rpm} | SUHU {self.real_suhu}°C | AKI {self.real_volt}V | SPEED {self.real_speed}'
        self.lbl_g2.text = f'THR {self.real_throttle}% | BEBAN {self.real_load}% | UDARA {self.real_intake}°C | TIMING {self.real_timing}°'
        if self.real_rpm > 0:
            sehat = 92 if 70 <= self.real_suhu <= 95 else 75
            if self.real_load > 75:
                sehat -= 10
            self.lbl_mesin.text = f'Mesin: {sehat}% - RPM {self.real_rpm} - Load {self.real_load}%'
        if self.real_volt > 0:
            bat = 95 if 13.0 <= self.real_volt <= 14.5 else 60
            self.lbl_baterai.text = f'Baterai: {bat}% - {self.real_volt}V'
            self.lbl_listrik.text = f'Kelistrikan: {bat}% - {"Normal" if bat>80 else "Cek Aki!"}'

    def simulasi(self, x):
        if self.sim_mode:
            self.sim_mode = False
            self.lbl_status.text = '● SIMULASI OFF'
            return
        # FIX: Matikan REAL dulu, kasih jeda biar loop lama berhenti
        self.connected = False
        try:
            if self.sock: self.sock.close()
        except: pass
        self.sock = None
        time.sleep(0.3)
        self.sim_mode = True
        self.lbl_status.text = '● SIMULASI ON - Data palsu buat ngetes UI'
        threading.Thread(target=self.obd_loop, daemon=True).start()

    def konek(self, x):
        # FIX: Matikan SIM dulu
        self.sim_mode = False
        time.sleep(0.3)
        self.lbl_status.text = '● Mencari ELM327 yang sudah di-pairing...'
        threading.Thread(target=self._konek_thread, daemon=True).start()

    def _konek_thread(self):
        try:
            from jnius import autoclass
            BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
            UUID = autoclass('java.util.UUID')
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', '● HP ini tidak ada Bluetooth'))
                return
            if not adapter.isEnabled():
                adapter.enable()
                time.sleep(1.5)
            paired = adapter.getBondedDevices()
            target = None
            for d in paired.toArray():
                name = d.getName()
                if name and any(k in name.upper() for k in ['ELM', 'OBD', 'VLINK', 'OBDII']):
                    target = d
                    break
            if target is None:
                Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', '● ELM327 belum di-pairing! Pairing dulu di Setting > Bluetooth, PIN 1234'))
                return
            Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', f'● Nyambung ke {target.getName()}...'))
            uuid = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")
            self.sock = target.createRfcommSocketToServiceRecord(uuid)
            adapter.cancelDiscovery()
            self.sock.connect()
            self.stream_in = self.sock.getInputStream()
            self.stream_out = self.sock.getOutputStream()
            self.send_cmd("ATZ")
            time.sleep(1)
            self.send_cmd("ATE0")
            self.send_cmd("ATL0")
            self.send_cmd("ATS0")
            self.send_cmd("ATH0")
            self.send_cmd("ATSP0")
            self.connected = True
            Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', f'● TERHUBUNG REAL ke {target.getName()} - Data dari motor!'))
            threading.Thread(target=self.obd_loop, daemon=True).start()
        except Exception as e:
            Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', f'● Gagal konek - {e} - Coba pairing ulang'))

    def putus(self, x):
        self.connected = False
        self.sim_mode = False
        time.sleep(0.2)
        try:
            if self.sock: self.sock.close()
        except: pass
        self.sock = None
        self.lbl_status.text = '● Diputus - Mode REAL, belum konek'
        for h in [self.hist_rpm, self.hist_suhu, self.hist_volt, self.hist_speed, self.hist_throttle, self.hist_load, self.hist_intake, self.hist_timing]:
            h.clear()
        self.graph1.set_series([])
        self.graph2.set_series([])

    def live(self, x):
        if not self.connected and not self.sim_mode:
            self.lbl_status.text = '● Belum konek! Klik KONEK ELM327 dulu'
        else:
            self.lbl_status.text = '● LIVE DATA REAL Jalan - Data dari motor'

    def scan(self, x):
        if self.sim_mode:
            self.lbl_dtc.text = 'DTC SIM: P0122 - Throttle Position Sensor (Contoh)'
            self.lbl_status.text = '● SCAN SIM Selesai - P0122'
            return
        if not self.connected:
            self.lbl_status.text = '● Belum konek! Konek ELM327 dulu baru SCAN'
            return
        self.lbl_status.text = '● SCAN DTC - Nanya ke ECU...'
        threading.Thread(target=self._scan_thread, daemon=True).start()

    def _scan_thread(self):
        r = self.send_cmd("03")
        codes = self.parse_dtc(r)
        if codes:
            txt = ", ".join(codes)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc, 'text', f'DTC REAL: {txt}\nMentah: {r.strip()}'))
            Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', f'● SCAN Selesai - {txt}'))
        else:
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc, 'text', 'Tidak ada DTC / ECU tidak jawab (Mode 03)'))
            Clock.schedule_once(lambda dt: setattr(self.lbl_status, 'text', '● SCAN Selesai - Tidak ada DTC'))

    def hapus(self, x):
        if not self.connected and not self.sim_mode:
            self.lbl_status.text = '● Belum konek!'
            return
        if self.sim_mode:
            self.lbl_status.text = '● HAPUS DTC SIM - Pura-pura kehapus'
            self.lbl_dtc.text = 'Tidak ada DTC (SIM)'
            return
        threading.Thread(target=lambda: self.send_cmd("04"), daemon=True).start()
        self.lbl_status.text = '● HAPUS DTC - Perintah 04 dikirim ke ECU'

    def remap(self, x):
        self.lbl_status.text = '● REMAP - Belum aman di versi REAL, jangan dipake dulu'
    def nav_home(self, x):
        self.lbl_status.text = '● HOME'
        self.scroll.scroll_y = 1
    def nav_grafik(self, x):
        self.lbl_status.text = '● GRAFIK - Data REAL di bawah'
        self.scroll.scroll_y = 0.35
    def dummy(self, x):
        try: self.lbl_status.text = f'● {x.text} diklik - OK!'
        except: pass
    def on_stop(self):
        self.running = False
        self.connected = False
        self.sim_mode = False
        try:
            if self.sock: self.sock.close()
        except: pass

ThakApp().run()
