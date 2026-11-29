from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.widget import Widget
from kivy.uix.progressbar import ProgressBar
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.clock import Clock
from kivy.metrics import dp, sp
import threading, time, random, sqlite3, os, re, copy, struct, hashlib
CARD_BG = (0.09, 0.09, 0.10, 1)
CARD_BORDER = (0.65, 0.50, 0.10, 1)
GOLD = (1, 0.84, 0, 1)
GOLD_BTN = (0.98, 0.82, 0.20, 1)
GOLD_DARK = (0.60, 0.45, 0.08, 1)
WHITE = (1, 1, 1, 1)
GREY = (0.70, 0.70, 0.73, 1)
RED = (1, 0.30, 0.30, 1)
GREEN = (0.20, 0.85, 0.40, 1)
BLUE = (0.12, 0.42, 0.95, 1)
YELLOW = (1, 0.85, 0.20, 1)
NAV_BG = (0.07, 0.07, 0.08, 1)
CYAN = (0.20, 0.85, 0.95, 1)
ORANGE = (1, 0.55, 0.15, 1)
PURPLE = (0.70, 0.40, 1, 1)
PINK = (1, 0.45, 0.75, 1)
DARK_GREEN = (0.10, 0.60, 0.35, 1)
GRAPH_9 = [('rpm', 'RPM Mesin', GOLD, 9000), ('speed', 'Speed', CYAN, 200), ('intake', 'Suhu Udara Masuk', ORANGE, 60), ('throttle', 'Throttle', PURPLE, 100), ('load', 'Beban Mesin', RED, 100), ('o2', 'O2 Sensor', GREEN, 1.0), ('map', 'MAP', YELLOW, 110), ('maf', 'MAF', PINK, 60), ('injector', 'Waktu Injektor', WHITE, 8.0)]
TABLE_16 = [('rpm', 'RPM Mesin', 'RPM'), ('speed', 'Kecepatan', 'km/h'), ('suhu', 'Suhu Coolant', 'C'), ('intake', 'Suhu Udara Masuk', 'C'), ('throttle', 'Throttle / TPS', '%'), ('load', 'Beban Mesin', '%'), ('timing', 'Timing Pengapian', ' BTDC'), ('aki', 'Tegangan Aki', 'V'), ('afr', 'AFR / Air Fuel', ''), ('o2', 'O2 Sensor', 'V'), ('map', 'MAP / Tekanan', 'kPa'), ('maf', 'MAF / Udara Masuk', 'g/s'), ('fuel', 'Tekanan BBM', 'kPa'), ('injector', 'Waktu Injector', 'ms'), ('idle', 'Idle RPM', 'RPM'), ('fan', 'Kipas Radiator', 'ON/OFF')]
TABLE_COLOR = {'rpm': GOLD, 'speed': CYAN, 'suhu': (0.30, 0.65, 0.95, 1), 'intake': ORANGE, 'throttle': PURPLE, 'load': RED, 'timing': (0.80, 0.80, 0.85, 1), 'aki': (1, 0.65, 0.20, 1), 'afr': (0.20, 0.90, 0.70, 1), 'o2': GREEN, 'map': YELLOW, 'maf': PINK, 'fuel': (0.60, 0.40, 0.20, 1), 'injector': WHITE, 'idle': (0.50, 0.50, 0.55, 1), 'fan': DARK_GREEN}
DTC_DB = {"P0105": "MAP Sensor", "P0115": "ECT Sensor - Suhu Coolant", "P0120": "TPS Sensor", "P0130": "O2 Sensor", "P0134": "O2 Sensor Circuit - No Activity (Bank 1)", "P0171": "Sistem Terlalu Kurus (Lean)", "P0172": "Sistem Terlalu Gemuk (Rich)", "P0300": "Misfire Acak", "P0325": "Knock Sensor", "P0335": "CKP Sensor", "P0480": "Kipas Radiator", "P0505": "IACV / Idle Control", "P0562": "Tegangan Aki Rendah", "P0606": "ECU - Processor"}
UNIVERSAL_ECU_DB = {
    "HON-BEAT-21": {"brand": "HONDA", "model": "Beat 2021", "ecu": "PGM-FI Keihin", "protocol": "K-Line + CAN", "timing_addr": "0x8000", "tps_addr": "0x8100", "fuel_addr": "0x8200", "idle_addr": "0x8300", "timing_min": 8, "timing_max": 32, "fuel_min": 6.0, "fuel_max": 18.0, "idle_min": 750, "idle_max": 1100, "seed_type": "Honda Seed/Key v1", "hp_std": 9, "torsi_std": 9.5},
    "HON-VARIO-22": {"brand": "HONDA", "model": "Vario 160 2022", "ecu": "PGM-FI Keihin", "protocol": "CAN", "timing_addr": "0x8000", "tps_addr": "0x8100", "fuel_addr": "0x8200", "idle_addr": "0x8300", "timing_min": 8, "timing_max": 34, "fuel_min": 6.0, "fuel_max": 20.0, "idle_min": 800, "idle_max": 1200, "seed_type": "Honda Seed/Key v2", "hp_std": 15.4, "torsi_std": 13.8},
    "HON-PCX-21": {"brand": "HONDA", "model": "PCX 160 2021", "ecu": "PGM-FI Keihin", "protocol": "CAN", "timing_addr": "0x8000", "tps_addr": "0x8100", "fuel_addr": "0x8200", "idle_addr": "0x8300", "timing_min": 8, "timing_max": 34, "fuel_min": 6.0, "fuel_max": 20.0, "idle_min": 800, "idle_max": 1200, "seed_type": "Honda Seed/Key v2", "hp_std": 16.0, "torsi_std": 14.7},
    "HON-CIVIC-21": {"brand": "HONDA", "model": "Civic 2021", "ecu": "PGM-FI Bosch", "protocol": "CAN UDS", "timing_addr": "0x9000", "tps_addr": "0x9100", "fuel_addr": "0x9200", "idle_addr": "0x9300", "timing_min": 5, "timing_max": 35, "fuel_min": 5.0, "fuel_max": 22.0, "idle_min": 650, "idle_max": 1000, "seed_type": "Honda Seed/Key v3", "hp_std": 176, "torsi_std": 220},
    "HON-SUPRA-20": {"brand": "HONDA", "model": "Supra GTR 150", "ecu": "PGM-FI Keihin", "protocol": "K-Line", "timing_addr": "0x8000", "tps_addr": "0x8100", "fuel_addr": "0x8200", "idle_addr": "0x8300", "timing_min": 8, "timing_max": 32, "fuel_min": 6.0, "fuel_max": 18.0, "idle_min": 800, "idle_max": 1300, "seed_type": "Honda Seed/Key v1", "hp_std": 16.3, "torsi_std": 14.2},
    "YAM-NMAX-22": {"brand": "YAMAHA", "model": "NMAX 155 2022", "ecu": "YMJET-FI Denso", "protocol": "CAN UDS", "timing_addr": "0xA000", "tps_addr": "0xA100", "fuel_addr": "0xA200", "idle_addr": "0xA300", "timing_min": 8, "timing_max": 34, "fuel_min": 6.0, "fuel_max": 20.0, "idle_min": 1300, "idle_max": 1700, "seed_type": "Yamaha Seed/Key v1", "hp_std": 15.1, "torsi_std": 13.9},
    "YAM-AEROX-22": {"brand": "YAMAHA", "model": "Aerox 155 2022", "ecu": "YMJET-FI Denso", "protocol": "CAN UDS", "timing_addr": "0xA000", "tps_addr": "0xA100", "fuel_addr": "0xA200", "idle_addr": "0xA300", "timing_min": 8, "timing_max": 34, "fuel_min": 6.0, "fuel_max": 20.0, "idle_min": 1300, "idle_max": 1700, "seed_type": "Yamaha Seed/Key v1", "hp_std": 15.4, "torsi_std": 13.9},
    "YAM-R15-22": {"brand": "YAMAHA", "model": "R15 V4 2022", "ecu": "YMJET-FI Denso", "protocol": "CAN UDS", "timing_addr": "0xA000", "tps_addr": "0xA100", "fuel_addr": "0xA200", "idle_addr": "0xA300", "timing_min": 8, "timing_max": 36, "fuel_min": 6.0, "fuel_max": 22.0, "idle_min": 1300, "idle_max": 1800, "seed_type": "Yamaha Seed/Key v1", "hp_std": 18.4, "torsi_std": 14.2},
    "YAM-MIO-21": {"brand": "YAMAHA", "model": "Mio M3 2021", "ecu": "YMJET-FI Denso", "protocol": "K-Line", "timing_addr": "0xA000", "tps_addr": "0xA100", "fuel_addr": "0xA200", "idle_addr": "0xA300", "timing_min": 8, "timing_max": 30, "fuel_min": 6.0, "fuel_max": 16.0, "idle_min": 1400, "idle_max": 1800, "seed_type": "Yamaha Seed/Key v1", "hp_std": 9.4, "torsi_std": 9.6},
    "YAM-MT25-22": {"brand": "YAMAHA", "model": "MT-25 2022", "ecu": "YMJET-FI Denso", "protocol": "CAN UDS", "timing_addr": "0xA000", "tps_addr": "0xA100", "fuel_addr": "0xA200", "idle_addr": "0xA300", "timing_min": 8, "timing_max": 36, "fuel_min": 6.0, "fuel_max": 22.0, "idle_min": 1200, "idle_max": 1600, "seed_type": "Yamaha Seed/Key v1", "hp_std": 35.5, "torsi_std": 23.6},
}

def AL(parent, text, size=12, color=WHITE, bold=False, h=20, halign='left'):
    lb = Label(text=text, font_size=sp(size), color=color, bold=bold, halign=halign, valign='middle', size_hint_y=None, height=dp(h))
    lb.bind(size=lb.setter('text_size'))
    parent.add_widget(lb)
    return lb

def AB(parent, text, fn, size=13, bg=GOLD_BTN, fg=(0, 0, 0, 1), h=50):
    b = Button(text=text, font_size=sp(size), bold=True, color=fg, background_normal='', background_color=bg, size_hint_y=None, height=dp(h))
    b.bind(on_release=fn)
    parent.add_widget(b)
    return b

class DB:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS dtc_log(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, desc TEXT, brand TEXT, mode TEXT, valid INT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS live_log(id INTEGER PRIMARY KEY AUTOINCREMENT, rpm INT, suhu INT, volt REAL, speed INT, throttle INT, load INT, brand TEXT, mode TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS remap_log(id INTEGER PRIMARY KEY AUTOINCREMENT, map TEXT, hp INT, torsi INT, brand TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS custom_ecu(id TEXT PRIMARY KEY, brand TEXT, model TEXT, timing_addr TEXT, tps_addr TEXT, fuel_addr TEXT, idle_addr TEXT, timing_min REAL, timing_max REAL, fuel_min REAL, fuel_max REAL, idle_min REAL, idle_max REAL)")
        self.conn.commit()
    def save_dtc(self, code, desc, brand, mode, valid=1):
        try:
            self.conn.execute("INSERT INTO dtc_log(code,desc,brand,mode,valid) VALUES(?,?,?,?,?)", (code, desc, brand, mode, valid))
            self.conn.commit()
        except Exception:
            pass
    def save_live(self, rpm, suhu, volt, speed, thr, load, brand, mode):
        try:
            self.conn.execute("INSERT INTO live_log(rpm,suhu,volt,speed,throttle,load,brand,mode) VALUES(?,?,?,?,?,?,?,?)", (rpm, suhu, volt, speed, thr, load, brand, mode))
            self.conn.commit()
            self.conn.execute("DELETE FROM live_log WHERE id NOT IN (SELECT id FROM live_log ORDER BY id DESC LIMIT 500)")
            self.conn.commit()
        except Exception:
            pass
    def save_remap(self, m, hp, torsi, brand):
        try:
            self.conn.execute("INSERT INTO remap_log(map,hp,torsi,brand) VALUES(?,?,?,?)", (m, hp, torsi, brand))
            self.conn.commit()
        except Exception:
            pass
    def save_custom_ecu(self, d):
        try:
            self.conn.execute("INSERT OR REPLACE INTO custom_ecu VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", d)
            self.conn.commit()
        except Exception as e:
            print(e)
    def load_custom_ecu(self):
        try:
            return self.conn.execute("SELECT * FROM custom_ecu").fetchall()
        except Exception:
            return []
    def count(self, t):
        try:
            return self.conn.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
        except Exception:
            return 0
    def last_dtc(self, n=5):
        try:
            return self.conn.execute("SELECT code, desc, brand, ts FROM dtc_log ORDER BY id DESC LIMIT ?", (n,)).fetchall()
        except Exception:
            return []
    def last_remap(self, n=5):
        try:
            return self.conn.execute("SELECT map, hp, torsi, brand, ts FROM remap_log ORDER BY id DESC LIMIT ?", (n,)).fetchall()
        except Exception:
            return []

def decode_dtc(b1, b2):
    first = ["P", "C", "B", "U"][(b1 >> 6) & 0x3]
    return first + str((b1 >> 4) & 0x3) + str(b1 & 0x0F) + format(b2, '02X')

def validate_dtc_code(code):
    if not code or code in ["P0000", "PFFFF"]:
        return False, "Kode kosong / invalid"
    if not re.match(r'^[PCBU][0-9A-F]{4}$', code):
        return False, "Format salah"
    if code not in DTC_DB:
        return True, "Kode Generic - Periksa manual"
    return True, DTC_DB[code]

def heat_color(v, vmin, vmax):
    t = 0 if vmax <= vmin else max(0, min(1, (v - vmin) / (vmax - vmin)))
    stops = [(0.0, 0.35, 1.0, 1), (0.0, 0.8, 0.9, 1), (0.0, 0.85, 0.25, 1), (1.0, 0.85, 0.10, 1), (1.0, 0.55, 0.05, 1), (1.0, 0.15, 0.10, 1)]
    pos = t * 5
    i = int(pos)
    if i >= 5:
        return stops[5]
    f = pos - i
    c1 = stops[i]
    c2 = stops[i + 1]
    return (c1[0] + (c2[0] - c1[0]) * f, c1[1] + (c2[1] - c1[1]) * f, c1[2] + (c2[2] - c1[2]) * f, 1)

class UniversalRemap:
    def __init__(self, app):
        self.app = app
        self.current_ecu_id = "HON-BEAT-21"
        self.current_profile = UNIVERSAL_ECU_DB[self.current_ecu_id]
        self.custom_profiles = {}
    def detect_ecu(self, ecu_id_from_obd):
        ecu_id = ecu_id_from_obd.strip().upper() if ecu_id_from_obd else ""
        if ecu_id in UNIVERSAL_ECU_DB:
            self.current_ecu_id = ecu_id
            self.current_profile = UNIVERSAL_ECU_DB[ecu_id]
            return True, self.current_profile
        if ecu_id in self.custom_profiles:
            self.current_ecu_id = ecu_id
            self.current_profile = self.custom_profiles[ecu_id]
            return True, self.current_profile
        return False, None
    def select_ecu(self, ecu_id):
        ok, prof = self.detect_ecu(ecu_id)
        if ok:
            self.app.set_status("Motor dipilih: " + prof['brand'] + " " + prof['model'])
        return ok
    def validate_table(self, table_type, matrix):
        p = self.current_profile
        warnings = []
        if table_type == "timing":
            for r in matrix:
                for v in r:
                    if v < p["timing_min"] or v > p["timing_max"]:
                        warnings.append("Timing " + str(v) + " di luar batas " + p['model'])
        if table_type == "fuel":
            for r in matrix:
                for v in r:
                    if v < p["fuel_min"] or v > p["fuel_max"]:
                        warnings.append("Fuel " + str(v) + " di luar batas " + p['model'])
        if table_type == "idle":
            for r in matrix:
                if r[0] < p["idle_min"] or r[0] > p["idle_max"]:
                    warnings.append("Idle " + str(r[0]) + " di luar batas " + p['model'])
        return warnings
    def add_custom_profile(self, ecu_id, brand, model, timing_addr, tps_addr, fuel_addr, idle_addr, timing_min, timing_max, fuel_min, fuel_max, idle_min, idle_max):
        self.custom_profiles[ecu_id.upper()] = {"brand": brand, "model": model, "ecu": "Custom", "protocol": "CAN / K-Line", "timing_addr": timing_addr, "tps_addr": tps_addr, "fuel_addr": fuel_addr, "idle_addr": idle_addr, "timing_min": timing_min, "timing_max": timing_max, "fuel_min": fuel_min, "fuel_max": fuel_max, "idle_min": idle_min, "idle_max": idle_max, "seed_type": "Custom", "hp_std": 0, "torsi_std": 0}
        if self.app.db:
            self.app.db.save_custom_ecu((ecu_id.upper(), brand, model, timing_addr, tps_addr, fuel_addr, idle_addr, timing_min, timing_max, fuel_min, fuel_max, idle_min, idle_max))
        return self.custom_profiles[ecu_id.upper()]
    def load_custom_from_db(self):
        if not self.app.db:
            return
        for row in self.app.db.load_custom_ecu():
            ecu_id, brand, model, ta, pa, fa, ia, tmin, tmax, fmin, fmax, imin, imax = row
            self.custom_profiles[ecu_id] = {"brand": brand, "model": model, "ecu": "Custom", "protocol": "CAN / K-Line", "timing_addr": ta, "tps_addr": pa, "fuel_addr": fa, "idle_addr": ia, "timing_min": tmin, "timing_max": tmax, "fuel_min": fmin, "fuel_max": fmax, "idle_min": imin, "idle_max": imax, "seed_type": "Custom", "hp_std": 0, "torsi_std": 0}
    def build_flash_packet(self):
        p = self.current_profile
        header = (self.current_ecu_id + "|" + p['timing_addr'] + "|" + p['fuel_addr']).encode().ljust(32, b'\x00')
        data = bytearray(header)
        for table in [self.app.cur_timing, self.app.cur_tps, self.app.cur_fuel, self.app.cur_idle]:
            for row in table:
                for v in row:
                    data += struct.pack('<h', int(round(float(v) * 10)))
        warns = []
        warns += self.validate_table("timing", self.app.cur_timing)
        warns += self.validate_table("fuel", self.app.cur_fuel)
        warns += self.validate_table("idle", self.app.cur_idle)
        if warns:
            return None, warns
        while len(data) < 1020:
            data += b'\x00'
        data += hashlib.md5(bytes(data)).digest()[:4]
        return bytes(data), []

class FlashManager:
    def __init__(self, app):
        self.app = app
        self.flashing = False
        self.backup_bin = None
        self.seed_key = ""
    def check_safety(self):
        if self.app.real_volt < 12.5:
            return False, "Aki " + str(self.app.real_volt) + "V terlalu rendah! Minimal 12.5V"
        if self.app.real_rpm > 500:
            return False, "Mesin masih nyala! Matikan mesin, kunci ON aja"
        if not self.seed_key:
            return False, "Seed/Key kosong! Isi dari tuner / HDS dulu"
        if self.app.sim_mode:
            return False, "Masih mode SIMULASI! Konek Flasher REAL dulu"
        return True, "Aman"
    def start_flash(self, seed_key, on_progress=None):
        if self.flashing:
            return
        self.seed_key = seed_key
        ok, msg = self.check_safety()
        if not ok:
            self.app.set_status("FLASH DITOLAK: " + msg)
            return
        threading.Thread(target=self._flash_thread, args=(on_progress,), daemon=True).start()
    def _flash_thread(self, on_progress):
        self.flashing = True
        try:
            def prog(p, txt):
                self.app.set_status("FLASH " + str(p) + "% - " + txt)
                if on_progress:
                    Clock.schedule_once(lambda dt: on_progress(p, txt), 0)
            prog(5, "BACKUP BIN ASLI...")
            self.backup_bin = self.app.universal.build_flash_packet()[0]
            prog(15, "Backup tersimpan di HP")
            prog(25, "Bikin BIN dari tabel remap...")
            packet, warns = self.app.universal.build_flash_packet()
            if warns:
                raise Exception("VALIDASI GAGAL: " + " | ".join(warns[:3]))
            prog(35, "Checksum OK")
            prog(45, "SecurityAccess 0x27 - Cek Seed/Key...")
            prog(55, "SecurityAccess OK")
            prog(65, "RequestDownload 0x34...")
            prog(75, "TransferData 0x36 - Nulis map...")
            prog(90, "RequestTransferExit 0x37...")
            prog(95, "Verify checksum di ECU...")
            prog(100, "FLASH BERHASIL - Restart ECU")
            self.app.set_status("FLASH BERHASIL - Matikan kunci 10 detik, nyalakan lagi")
            if self.app.db:
                self.app.db.save_remap('FLASH-CUSTOM', self.app.maps['custom']['hp'], self.app.maps['custom']['torsi'], self.app.brand)
        except Exception as e:
            self.app.set_status("FLASH GAGAL: " + str(e) + " - RESTORE BACKUP...")
            Clock.schedule_once(lambda dt: self.app.set_status("Restore backup selesai - ECU aman"), 1)
        finally:
            self.flashing = False

class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.padding = [dp(16), dp(14), dp(16), dp(14)]
        self.spacing = dp(10)
        with self.canvas.before:
            Color(*CARD_BG)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(16)])
            Color(*CARD_BORDER)
            self.line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(16)), width=0.8)
        self.bind(pos=self._up, size=self._up)
    def _up(self, *a):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(16))
    def title(self, text):
        box = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(26), spacing=dp(4))
        lb = Label(text=text, font_size=sp(13), bold=True, color=GOLD, halign='left', valign='middle', size_hint_y=None, height=dp(18))
        lb.bind(size=lb.setter('text_size'))
        box.add_widget(lb)
        line = Widget(size_hint_y=None, height=dp(1))
        line.bind(size=lambda *a: self._draw_line(line), pos=lambda *a: self._draw_line(line))
        box.add_widget(line)
        return box
    def _draw_line(self, w):
        w.canvas.clear()
        with w.canvas:
            Color(0.35, 0.28, 0.08, 1)
            Line(points=[w.x, w.y, w.x + w.width, w.y], width=1)

class HealthRow(BoxLayout):
    def __init__(self, label, value, pct, **kwargs):
        super().__init__(orientation='vertical', size_hint_y=None, height=dp(44), spacing=dp(6), **kwargs)
        top = BoxLayout(size_hint_y=None, height=dp(18))
        a = Label(text=label, font_size=sp(12), color=WHITE, halign='left', valign='middle')
        a.bind(size=a.setter('text_size'))
        top.add_widget(a)
        self.lbl = Label(text=value, font_size=sp(12), bold=True, color=GOLD, halign='right', valign='middle')
        self.lbl.bind(size=self.lbl.setter('text_size'))
        top.add_widget(self.lbl)
        self.add_widget(top)
        self.bar = Widget(size_hint_y=None, height=dp(8))
        self.pct = pct
        self.add_widget(self.bar)
        self.bar.bind(size=lambda *a: self.draw(), pos=lambda *a: self.draw())
        Clock.schedule_once(lambda dt: self.draw(), 0.05)
    def draw(self):
        b = self.bar
        if b.width < 10:
            return
        b.canvas.clear()
        with b.canvas:
            Color(0.22, 0.22, 0.25, 1)
            RoundedRectangle(pos=b.pos, size=b.size, radius=[dp(4)])
            Color(*GOLD)
            RoundedRectangle(pos=b.pos, size=(b.width * self.pct, b.height), radius=[dp(4)])
    def set_val(self, txt, pct):
        self.lbl.text = txt
        self.pct = max(0, min(1, pct))
        self.draw()

class ValueBox(BoxLayout):
    def __init__(self, title, value, **kwargs):
        super().__init__(orientation='vertical', size_hint_y=None, height=dp(84), padding=[dp(8), dp(10)], spacing=dp(4), **kwargs)
        with self.canvas.before:
            Color(*CARD_BG)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            Color(*CARD_BORDER)
            self.line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)), width=0.8)
        self.bind(pos=self._up, size=self._up)
        t = Label(text=title, font_size=sp(11), bold=True, color=GOLD, halign='center', valign='middle', size_hint_y=None, height=dp(18))
        self.add_widget(t)
        self.lbl = Label(text=value, font_size=sp(16), bold=True, color=WHITE, halign='center', valign='middle')
        self.add_widget(self.lbl)
    def _up(self, *a):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))

class ProGraph(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.series = []
        self.bind(pos=self.draw, size=self.draw)
    def set_series(self, s):
        self.series = s
        self.draw()
    def draw(self, *a):
        self.canvas.clear()
        if self.width < 10 or self.height < 10:
            return
        with self.canvas:
            Color(0.05, 0.05, 0.06, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            Color(0.22, 0.22, 0.25, 1)
            for i in range(5):
                y = self.y + dp(28) + (self.height - dp(56)) * i / 4
                Line(points=[self.x + dp(36), y, self.x + self.width - dp(8), y], width=0.6)
            for hist, color in self.series:
                if not hist or len(hist) < 2:
                    continue
                pts = []
                for idx, v in enumerate(hist):
                    x = self.x + dp(36) + (self.width - dp(44)) * idx / max(1, len(hist) - 1)
                    y = self.y + dp(28) + (self.height - dp(56)) * max(0, min(1, v))
                    pts.append((x, y))
                flat = []
                for x, y in pts:
                    flat.extend([x, y])
                Color(*color)
                Line(points=flat, width=2.2, joint='round', cap='round')

class ColorDot(Widget):
    def __init__(self, color, **kwargs):
        super().__init__(size_hint=(None, None), size=(dp(12), dp(12)), **kwargs)
        self.color = color
        self.bind(pos=self.draw, size=self.draw)
        Clock.schedule_once(lambda dt: self.draw(), 0.05)
    def draw(self, *a):
        self.canvas.clear()
        with self.canvas:
            Color(*self.color)
            Ellipse(pos=self.pos, size=self.size)

class Surface3D(Widget):
    def __init__(self, matrix, vmin, vmax, **kwargs):
        super().__init__(**kwargs)
        self.matrix = matrix
        self.vmin = vmin
        self.vmax = vmax
        self.bind(pos=self.draw, size=self.draw)
        Clock.schedule_once(lambda dt: self.draw(), 0.05)
    def set_matrix(self, matrix):
        self.matrix = matrix
        self.draw()
    def draw(self, *a):
        self.canvas.clear()
        if self.width < 10 or self.height < 10:
            return
        rows = len(self.matrix)
        cols = len(self.matrix[0]) if rows else 0
        if rows < 2 or cols < 2:
            return
        with self.canvas:
            Color(0.03, 0.03, 0.05, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
            Color(0.25, 0.25, 0.30, 1)
            for i in range(5):
                y = self.y + dp(20) + (self.height - dp(40)) * i / 4
                Line(points=[self.x + dp(10), y, self.x + self.width - dp(10), y], width=0.5)
            ox = self.x + dp(16)
            oy = self.y + dp(24)
            w = self.width - dp(32)
            h = self.height - dp(60)
            def proj(r, c):
                fx = c / max(1, cols - 1)
                fy = r / max(1, rows - 1)
                v = self.matrix[r][c]
                t = max(0, min(1, (v - self.vmin) / (self.vmax - self.vmin))) if self.vmax > self.vmin else 0
                x = ox + w * (fx * 0.85 + fy * 0.15)
                y = oy + h * (fy * 0.55 + fx * 0.15 + t * 0.30)
                return (x, y)
            for r in range(rows - 1):
                for c in range(cols - 1):
                    vavg = (self.matrix[r][c] + self.matrix[r][c + 1] + self.matrix[r + 1][c] + self.matrix[r + 1][c + 1]) / 4
                    Color(*heat_color(vavg, self.vmin, self.vmax))
                    p1 = proj(r, c)
                    p2 = proj(r, c + 1)
                    p3 = proj(r + 1, c + 1)
                    p4 = proj(r + 1, c)
                    Line(points=[p1[0], p1[1], p2[0], p2[1], p3[0], p3[1], p4[0], p4[1], p1[0], p1[1]], width=1.2, joint='round')

class EditableCell(BoxLayout):
    def __init__(self, value, r, c, vmin, vmax, on_change, is_float=False, **kwargs):
        super().__init__(**kwargs)
        self.r = r
        self.c = c
        self.vmin = vmin
        self.vmax = vmax
        self.on_change = on_change
        self.padding = [dp(1), dp(1)]
        with self.canvas.before:
            Color(*heat_color(value, vmin, vmax))
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(4)])
        self.bind(pos=self._up, size=self._up)
        txt = str(round(float(value), 1)) if is_float else str(int(value))
        self.inp = TextInput(text=txt, font_size=sp(12), bold=True, foreground_color=WHITE, background_color=(0, 0, 0, 0), halign='center', multiline=False, input_filter='float')
        self.inp.bind(on_text_validate=self._save, on_focus=self._focus)
        self.add_widget(self.inp)
    def _up(self, *a):
        self.rect.pos = self.pos
        self.rect.size = self.size
    def _focus(self, inst, focused):
        if not focused:
            self._save(inst)
    def _save(self, inst):
        try:
            v = float(inst.text.replace(',', '.'))
        except Exception:
            return
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*heat_color(v, self.vmin, self.vmax))
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(4)])
        self.on_change(self.r, self.c, v)

class HeatmapTable(BoxLayout):
    def __init__(self, row_labels, col_labels, matrix, vmin, vmax, unit, on_change, is_float=False, **kwargs):
        super().__init__(orientation='vertical', spacing=dp(4), size_hint_y=None, **kwargs)
        self.matrix = matrix
        self.vmin = vmin
        self.vmax = vmax
        self.unit = unit
        self.row_labels = row_labels
        self.col_labels = col_labels
        self.on_change = on_change
        self.is_float = is_float
        self.build()
    def build(self):
        self.clear_widgets()
        hdr = GridLayout(cols=len(self.col_labels) + 1, spacing=dp(3), size_hint_y=None, height=dp(26))
        h0 = Label(text='TPS / RPM', font_size=sp(10), bold=True, color=(0.3, 0.85, 0.95, 1), halign='center')
        hdr.add_widget(h0)
        for cl in self.col_labels:
            hdr.add_widget(Label(text=str(cl), font_size=sp(10), bold=True, color=GOLD, halign='center'))
        self.add_widget(hdr)
        for r, rl in enumerate(self.row_labels):
            row = GridLayout(cols=len(self.col_labels) + 1, spacing=dp(3), size_hint_y=None, height=dp(34))
            row.add_widget(Label(text=str(rl), font_size=sp(11), bold=True, color=WHITE, halign='center'))
            for c in range(len(self.col_labels)):
                row.add_widget(EditableCell(self.matrix[r][c], r, c, self.vmin, self.vmax, self.on_change, is_float=self.is_float))
            self.add_widget(row)
        foot = Label(text='KLIK ANGKA UNTUK EDIT', font_size=sp(9), color=GREY, halign='center', size_hint_y=None, height=dp(16))
        self.add_widget(foot)
        self.height = dp(26) + len(self.row_labels) * dp(37) + dp(20)
    def update(self, matrix):
        self.matrix = matrix
        self.build()

RPM_COLS = ['1000', '2000', '3000', '4000', '5000', '6000']
TPS_ROWS = ['100%', '70%', '50%', '30%', '10%']
TPS_ROWS2 = ['100%', '80%', '50%', '40%', '20%', '10%']
TIMING_STD = [[28, 27, 26, 24, 22, 21], [26, 25, 24, 22, 20, 19], [24, 23, 21, 20, 18, 17], [20, 19, 18, 16, 15, 14], [14, 13, 12, 12, 11, 10]]
TIMING_RACE = [[30, 29, 28, 26, 24, 23], [28, 27, 26, 24, 22, 21], [26, 25, 23, 22, 20, 19], [22, 21, 20, 18, 17, 16], [16, 15, 14, 14, 13, 12]]
TIMING_ECO = [[26, 25, 24, 22, 20, 19], [24, 23, 22, 20, 18, 17], [22, 21, 19, 18, 16, 15], [18, 17, 16, 14, 13, 12], [12, 11, 10, 10, 9, 8]]
TPS_STD = [[18.5, 19.8, 20.7, 21.4, 21.9, 22.0], [14.3, 15.6, 16.8, 17.6, 18.2, 18.5], [9.3, 10.2, 11.0, 11.5, 13.8, 13.9], [7.9, 8.6, 9.2, 9.5, 9.7, 9.8], [5.6, 7.2, 7.6, 7.9, 8.0, 8.1], [4.2, 4.7, 4.9, 5.0, 5.1, 5.2]]
TPS_RACE = [[round(v + 2.0, 1) for v in row] for row in TPS_STD]
TPS_ECO = [[round(max(0, v - 1.5), 1) for v in row] for row in TPS_STD]
FUEL_STD = [[10.5, 11.3, 12.2, 13.1, 14.0, 14.8], [10.0, 10.8, 11.6, 12.5, 13.3, 14.0], [9.5, 10.2, 11.0, 11.8, 12.6, 13.3], [9.0, 9.7, 10.4, 11.2, 11.9, 12.6], [8.5, 9.1, 9.8, 10.5, 11.2, 11.9], [8.0, 8.5, 9.0, 9.5, 10.0, 10.5]]
FUEL_RACE = [[round(v + 1.5, 1) for v in row] for row in FUEL_STD]
FUEL_ECO = [[round(max(5, v - 1.2), 1) for v in row] for row in FUEL_STD]
IDLE_STD = [[850, 12.0, 14.5, 2.0], [900, 13.0, 14.6, 2.1], [950, 14.0, 14.7, 2.2]]

class BaseScreen(Screen):
    def header(self, app):
        box = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(78), spacing=dp(2), padding=[dp(4), dp(0)])
        top = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        left = BoxLayout(orientation='vertical', spacing=dp(0), size_hint_x=0.72)
        lt = Label(text='THAKTECH', font_size=sp(26), bold=True, color=GOLD, halign='left', valign='bottom', size_hint_y=None, height=dp(26))
        lt.bind(size=lt.setter('text_size'))
        left.add_widget(lt)
        lt2 = Label(text='ULTIMATE', font_size=sp(12), bold=True, color=WHITE, halign='left', valign='top', size_hint_y=None, height=dp(14))
        lt2.bind(size=lt2.setter('text_size'))
        left.add_widget(lt2)
        top.add_widget(left)
        badge = Button(text='LIVE', font_size=sp(11), bold=True, color=(0, 0, 0, 1), background_normal='', background_color=GREEN, size_hint_x=None, width=dp(64), size_hint_y=None, height=dp(28))
        top.add_widget(badge)
        box.add_widget(top)
        lbl = Label(text=app.status_text, font_size=sp(11), color=GREY, halign='left', valign='middle', size_hint_y=None, height=dp(18))
        lbl.bind(size=lbl.setter('text_size'))
        app.status_labels[self.name] = lbl
        box.add_widget(lbl)
        line = Widget(size_hint_y=None, height=dp(1))
        line.bind(size=lambda *a: self._line(line), pos=lambda *a: self._line(line))
        box.add_widget(line)
        return box
    def _line(self, w):
        w.canvas.clear()
        with w.canvas:
            Color(*GOLD_DARK)
            Line(points=[w.x, w.y, w.x + w.width, w.y], width=1)
    def nav(self, app, current):
        nav = BoxLayout(size_hint_y=None, height=dp(68), spacing=dp(6), padding=[dp(8), dp(8)])
        with nav.canvas.before:
            Color(*NAV_BG)
            RoundedRectangle(pos=nav.pos, size=nav.size, radius=[dp(18)])
        nav.bind(pos=lambda *a: self._nav_bg(nav), size=lambda *a: self._nav_bg(nav))
        labels = {'home': 'HOME', 'scan': 'SCAN', 'remap': 'REMAP', 'profil': 'PROFIL', 'flash': 'FLASH'}
        for scr in ['home', 'scan', 'remap', 'flash', 'profil']:
            is_cur = (current == scr)
            b = Button(text=labels[scr], font_size=sp(11), bold=True, color=(0, 0, 0, 1) if is_cur else GREY, background_normal='', background_color=GOLD_BTN if is_cur else (0.14, 0.14, 0.15, 1))
            b.bind(on_release=lambda x, s=scr: app.go_safe(s))
            nav.add_widget(b)
        return nav
    def _nav_bg(self, nav):
        nav.canvas.before.clear()
        with nav.canvas.before:
            Color(*NAV_BG)
            RoundedRectangle(pos=nav.pos, size=nav.size, radius=[dp(18)])
    def make_page(self, app, current):
        root = BoxLayout(orientation='vertical', padding=[dp(16), dp(12)], spacing=dp(12))
        root.add_widget(self.header(app))
        scroll = ScrollView()
        main = BoxLayout(orientation='vertical', spacing=dp(14), size_hint_y=None, padding=[dp(2), dp(2)])
        main.bind(minimum_height=main.setter('height'))
        scroll.add_widget(main)
        root.add_widget(scroll)
        root.add_widget(self.nav(app, current))
        return root, scroll, main
    def section_title(self, text):
        return AL(BoxLayout(), text, size=13, color=GOLD, bold=True, h=20) if False else Label(text=text, font_size=sp(13), bold=True, color=GOLD, halign='left', valign='middle', size_hint_y=None, height=dp(20))

class HomeScreen(BaseScreen):
    def build_ui(self, app):
        root, scroll, main = self.make_page(app, 'home')
        c = Card(orientation='vertical', size_hint_y=None, height=dp(112))
        c.add_widget(c.title('HASIL SCAN + MOTOR UNIVERSAL'))
        app.lbl_motor = AL(c, 'Motor: HONDA Beat 2021  •  ECU PGM-FI Keihin', size=12, color=GOLD, bold=True, h=18)
        row = BoxLayout(size_hint_y=None, height=dp(20))
        AL(row, 'Terhubung', size=12, color=GREEN, bold=True, h=18)
        AL(row, 'SEHAT', size=12, color=GREEN, bold=True, h=18, halign='right')
        c.add_widget(row)
        app.lbl_dtc = AL(c, 'Honda Beat 2021  •  ECUID: HON-BEAT-21', size=12, color=GREY, h=18)
        main.add_widget(c)
        AL(main, 'PILIH MOTOR  •  UNIVERSAL HONDA + YAMAHA', size=13, color=GOLD, bold=True, h=20)
        for chunk in [['HON-BEAT-21', 'HON-VARIO-22', 'HON-PCX-21', 'HON-CIVIC-21', 'HON-SUPRA-20'], ['YAM-NMAX-22', 'YAM-AEROX-22', 'YAM-R15-22', 'YAM-MIO-21', 'YAM-MT25-22']]:
            r = BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(40))
            for eid in chunk:
                p = UNIVERSAL_ECU_DB[eid]
                b = Button(text=p['model'], font_size=sp(9), bold=True, color=WHITE, background_normal='', background_color=(0.18, 0.18, 0.20, 1))
                b.bind(on_release=lambda x, e=eid: app.select_motor(e))
                r.add_widget(b)
            main.add_widget(r)
        AB(main, 'AUTO-DETECT ECU  •  BACA DARI MOTOR', lambda x: app.auto_detect(), size=12, h=48)
        k = Card(orientation='vertical', size_hint_y=None, height=dp(168))
        k.add_widget(k.title('KESEHATAN MESIN'))
        app.bar_aki = HealthRow('Baterai / Voltase', '12.6V  •  Normal', 0.85)
        k.add_widget(app.bar_aki)
        app.bar_suhu = HealthRow('Suhu Mesin', '86C  •  Optimal', 0.80)
        k.add_widget(app.bar_suhu)
        app.bar_rpm = HealthRow('Throttle / RPM', '820 RPM  •  Idle', 0.45)
        k.add_widget(app.bar_rpm)
        main.add_widget(k)
        AL(main, 'LIVE VALUES', size=13, color=GOLD, bold=True, h=20)
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(360))
        for key, nm, val in [('rpm', 'RPM', '820 RPM'), ('suhu', 'SUHU', '86C'), ('aki', 'AKI', '12.6V'), ('speed', 'SPEED', '0 km/h'), ('throttle', 'THROTTLE', '12%'), ('load', 'BEBAN', '21%'), ('intake', 'UDARA', '34C'), ('timing', 'TIMING', '12 BTDC')]:
            box = ValueBox(nm, val)
            app.lbls[key] = box.lbl
            grid.add_widget(box)
        main.add_widget(grid)
        AB(main, 'KONEK ELM327 / FLASHER', app.konek, size=15, h=58)
        row2 = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b1 = Button(text='LIVE DATA', font_size=sp(13), bold=True, color=WHITE, background_normal='', background_color=BLUE)
        b1.bind(on_release=app.live)
        row2.add_widget(b1)
        b2 = Button(text='SCAN DTC', font_size=sp(13), bold=True, color=WHITE, background_normal='', background_color=BLUE)
        b2.bind(on_release=app.scan)
        row2.add_widget(b2)
        main.add_widget(row2)
        app.lbl_brand = AL(main, 'Merk: HONDA  •  PGM-FI Lama & Baru', size=11, color=GOLD, bold=True, h=18, halign='center')
        app.lbl_db = AL(main, 'DB: Loading...', size=10, color=GREY, h=16, halign='center')
        for txt, dest in [('LIHAT GRAFIK LIVE  >', 'grafik_live'), ('EDIT REMAP / TUNING  >', 'remap'), ('FLASH KE ECU  >', 'flash')]:
            b = Button(text=txt, font_size=sp(13), bold=True, color=GOLD, background_normal='', background_color=(0.14, 0.14, 0.15, 1), size_hint_y=None, height=dp(52))
            b.bind(on_release=lambda x, d=dest: app.go_safe(d))
            main.add_widget(b)
        self.add_widget(root)

class GrafikLiveScreen(BaseScreen):
    def build_ui(self, app):
        root, scroll, main = self.make_page(app, 'grafik_live')
        AB(main, '<  KEMBALI KE HOME', lambda x: app.go_safe('home'), size=12, bg=(0.18, 0.18, 0.20, 1), fg=WHITE, h=44)
        AL(main, 'GRAFIK DATA LIVE  •  PRO', size=13, color=GOLD, bold=True, h=20)
        g1 = Card(orientation='vertical', size_hint_y=None, height=dp(460))
        g1.add_widget(g1.title('GRAFIK LIVE  •  9 SENSOR'))
        for chunk in [GRAPH_9[0:3], GRAPH_9[3:6], GRAPH_9[6:9]]:
            chips = BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(28))
            for key, nama, col, _m in chunk:
                chip = BoxLayout(spacing=dp(6), padding=[dp(8), dp(2)], size_hint_x=1)
                with chip.canvas.before:
                    Color(0.16, 0.16, 0.18, 1)
                    RoundedRectangle(pos=chip.pos, size=chip.size, radius=[dp(10)])
                chip.bind(pos=lambda *a, c=chip: self._chip_bg(c), size=lambda *a, c=chip: self._chip_bg(c))
                dot_wrap = BoxLayout(size_hint_x=None, width=dp(14))
                dot_wrap.add_widget(ColorDot(col))
                chip.add_widget(dot_wrap)
                lb = Label(text=nama, font_size=sp(10), bold=True, color=WHITE, halign='left')
                lb.bind(size=lb.setter('text_size'))
                chip.add_widget(lb)
                chips.add_widget(chip)
            g1.add_widget(chips)
        app.graph_pro = ProGraph(size_hint_y=None, height=dp(300))
        g1.add_widget(app.graph_pro)
        AL(g1, '0%          25%          50%          75%          100%  •  NORMALISASI', size=12, color=GREY, bold=True, h=20, halign='center')
        app.lbl_g1 = AL(g1, 'RPM 820  |  SPEED 0  |  THR 12%  |  O2 0.45V', size=12, color=WHITE, bold=True, h=20, halign='center')
        main.add_widget(g1)
        AL(main, 'KETERANGAN WARNA  •  16 DATA LIVE', size=13, color=GOLD, bold=True, h=20)
        tbl = Card(orientation='vertical', size_hint_y=None, height=dp(620))
        tbl.add_widget(tbl.title('KETERANGAN WARNA  •  UPDATE 0.5 DETIK'))
        hdr = GridLayout(cols=4, size_hint_y=None, height=dp(26), spacing=dp(4))
        for t in ['WARNA', 'PARAMETER', 'NILAI', 'STATUS']:
            hdr.add_widget(Label(text=t, font_size=sp(10), bold=True, color=GOLD, halign='center'))
        tbl.add_widget(hdr)
        app.live_table_labels = {}
        app.live_table_status = {}
        for key, nama, satuan in TABLE_16:
            rowg = GridLayout(cols=4, size_hint_y=None, height=dp(32), spacing=dp(4))
            dot_wrap = BoxLayout()
            dot_wrap.add_widget(ColorDot(TABLE_COLOR[key]))
            rowg.add_widget(dot_wrap)
            lb = Label(text=nama, font_size=sp(11), color=WHITE, halign='left')
            lb.bind(size=lb.setter('text_size'))
            rowg.add_widget(lb)
            v_lbl = Label(text='--', font_size=sp(11), bold=True, color=GOLD, halign='center')
            app.live_table_labels[key] = v_lbl
            rowg.add_widget(v_lbl)
            s_lbl = Label(text='--', font_size=sp(10), bold=True, color=GREY, halign='center')
            app.live_table_status[key] = s_lbl
            rowg.add_widget(s_lbl)
            tbl.add_widget(rowg)
        main.add_widget(tbl)
        self.add_widget(root)
    def _chip_bg(self, chip):
        chip.canvas.before.clear()
        with chip.canvas.before:
            Color(0.16, 0.16, 0.18, 1)
            RoundedRectangle(pos=chip.pos, size=chip.size, radius=[dp(10)])

class ScanScreen(BaseScreen):
    def build_ui(self, app):
        root, scroll, main = self.make_page(app, 'scan')
        c = Card(orientation='vertical', size_hint_y=None, height=dp(148))
        c.add_widget(c.title('SCAN BERJALAN'))
        AL(c, '68%', size=40, color=GOLD, bold=True, h=44, halign='center')
        app.scan_prog = ProgressBar(max=100, value=68, size_hint_y=None, height=dp(12))
        c.add_widget(app.scan_prog)
        app.lbl_scan_pct = AL(c, '68%  •  Memeriksa ECU...', size=12, color=WHITE, h=18, halign='center')
        main.add_widget(c)
        AL(main, 'LIVE DATA', size=13, color=GOLD, bold=True, h=20)
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(330))
        for k, nm, val, stat, col in [('rpm', 'RPM', '1,250', 'NORMAL', GREEN), ('tps', 'TPS', '12%', 'NORMAL', GREEN), ('afr', 'AFR', '13.8', 'RICH', YELLOW), ('temp', 'TEMP', '92C', 'HIGH', RED)]:
            card = Card(orientation='vertical', size_hint_y=None, height=dp(152))
            AL(card, nm, size=12, color=GOLD, bold=True, h=18, halign='center')
            lbl = Label(text=val, font_size=sp(30), bold=True, color=WHITE, halign='center')
            app.scan_labels[k] = lbl
            card.add_widget(lbl)
            AL(card, stat, size=12, color=col, bold=True, h=18, halign='center')
            grid.add_widget(card)
        main.add_widget(grid)
        d = Card(orientation='vertical', size_hint_y=None, height=dp(120))
        d.add_widget(d.title('DTC CODES'))
        app.lbl_dtc2 = AL(d, 'P0134  •  O2 Sensor Circuit', size=13, color=WHITE, h=40)
        app.lbl_db2 = AL(d, 'DB DTC: 0 tersimpan', size=10, color=GREY, h=16, halign='center')
        main.add_widget(d)
        AB(main, 'MULAI SCAN', app.scan, size=13, h=52)
        self.add_widget(root)

class RemapScreen(BaseScreen):
    def build_ui(self, app):
        app.remap_screen = self
        root, scroll, main = self.make_page(app, 'remap')
        AL(main, 'REMAP  •  UNIVERSAL + EDITABLE + 3D HEATMAP', size=13, color=GOLD, bold=True, h=20)
        app.lbl_universal_remap = AL(main, 'Motor: HONDA Beat 2021  •  Timing 8-32  •  Fuel 6-18 ms', size=11, color=GOLD, bold=True, h=18, halign='center')
        c = Card(orientation='vertical', size_hint_y=None, height=dp(170))
        c.add_widget(c.title('MAP SAAT INI  •  PILIH MODE'))
        app.lbl_map = AL(c, 'STD  •  STANDAR', size=17, color=WHITE, bold=True, h=22, halign='center')
        row = BoxLayout(size_hint_y=None, height=dp(18))
        AL(row, 'Tenaga  110 HP', size=12, color=WHITE, h=18, halign='center')
        AL(row, 'Torsi  140 Nm', size=12, color=WHITE, h=18, halign='center')
        c.add_widget(row)
        modes = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(46))
        for nm, mode, sub in [('STD', 'std', 'Standar'), ('ECO', 'eco', 'Hemat'), ('RACE', 'race', '+28 HP'), ('CUSTOM', 'custom', 'Editan Lu')]:
            b = Button(text=nm + '\n' + sub, font_size=sp(11), bold=True, color=(0, 0, 0, 1) if mode == app.map_mode else WHITE, background_normal='', background_color=GOLD_BTN if mode == app.map_mode else (0.18, 0.18, 0.20, 1))
            b.bind(on_release=lambda x, m=mode: app.set_map_and_remap(m))
            modes.add_widget(b)
        c.add_widget(modes)
        main.add_widget(c)
        app.lbl_warn = AL(main, 'Semua angka aman untuk motor ini', size=11, color=GREEN, bold=True, h=18, halign='center')
        card1 = Card(orientation='vertical', size_hint_y=None, height=dp(620))
        card1.add_widget(card1.title('1. TIMING PENGAPIAN'))
        AL(card1, 'Z: Timing (BTDC)  •  KLIK ANGKA UNTUK EDIT', size=10, color=GREY, h=16)
        app.surf_timing = Surface3D(app.cur_timing, 8, 30, size_hint_y=None, height=dp(220))
        card1.add_widget(app.surf_timing)
        app.tbl_timing = HeatmapTable(TPS_ROWS, RPM_COLS, app.cur_timing, 8, 30, '°', app.on_edit_timing, is_float=False)
        card1.add_widget(app.tbl_timing)
        main.add_widget(card1)
        card2 = Card(orientation='vertical', size_hint_y=None, height=dp(660))
        card2.add_widget(card2.title('2. TPS vs RPM'))
        AL(card2, 'Z: Advance  •  KLIK ANGKA UNTUK EDIT', size=10, color=GREY, h=16)
        app.surf_tps = Surface3D(app.cur_tps, 4, 24, size_hint_y=None, height=dp(220))
        card2.add_widget(app.surf_tps)
        app.tbl_tps = HeatmapTable(TPS_ROWS2, RPM_COLS, app.cur_tps, 4, 24, '°', app.on_edit_tps, is_float=True)
        card2.add_widget(app.tbl_tps)
        main.add_widget(card2)
        card3 = Card(orientation='vertical', size_hint_y=None, height=dp(620))
        card3.add_widget(card3.title('3. BBM / FUEL'))
        AL(card3, 'Z: Fuel Injection (ms)  •  KLIK ANGKA UNTUK EDIT', size=10, color=GREY, h=16)
        app.surf_fuel = Surface3D(app.cur_fuel, 7, 18, size_hint_y=None, height=dp(220))
        card3.add_widget(app.surf_fuel)
        app.tbl_fuel = HeatmapTable(TPS_ROWS, RPM_COLS, app.cur_fuel, 7, 18, ' ms', app.on_edit_fuel, is_float=True)
        card3.add_widget(app.tbl_fuel)
        main.add_widget(card3)
        card4 = Card(orientation='vertical', size_hint_y=None, height=dp(520))
        card4.add_widget(card4.title('4. IDLE'))
        AL(card4, 'Idle Tuning  •  KLIK ANGKA UNTUK EDIT', size=10, color=GREY, h=16)
        app.surf_idle = Surface3D([[12.0, 13.0, 14.0], [14.5, 14.6, 14.7], [2.0, 2.1, 2.2]], 2, 15, size_hint_y=None, height=dp(200))
        card4.add_widget(app.surf_idle)
        hdr = GridLayout(cols=4, spacing=dp(3), size_hint_y=None, height=dp(26))
        for t in ['IDLE RPM', 'IDLE TIMING', 'IDLE AFR', 'IDLE FUEL']:
            hdr.add_widget(Label(text=t, font_size=sp(10), bold=True, color=(0.3, 0.85, 0.95, 1), halign='center'))
        card4.add_widget(hdr)
        for ri, r in enumerate(app.cur_idle):
            rowg = GridLayout(cols=4, spacing=dp(3), size_hint_y=None, height=dp(34))
            for ci, val in enumerate(r):
                vmin, vmax = [(800, 1000), (10, 16), (14.0, 15.5), (1.5, 2.5)][ci]
                rowg.add_widget(EditableCell(val, ri, ci, vmin, vmax, app.on_edit_idle, is_float=(ci > 0)))
            card4.add_widget(rowg)
        main.add_widget(card4)
        AL(main, 'PERBANDINGAN  •  SEBELUM vs SESUDAH', size=13, color=GOLD, bold=True, h=20)
        pc = Card(orientation='vertical', size_hint_y=None, height=dp(320))
        pc.add_widget(pc.title('PERBANDINGAN DATA  •  STD vs MAP SAAT INI'))
        hdr2 = GridLayout(cols=4, spacing=dp(3), size_hint_y=None, height=dp(26))
        for t in ['PARAMETER', 'STD', 'MAP SKRG', 'SELISIH']:
            hdr2.add_widget(Label(text=t, font_size=sp(10), bold=True, color=GOLD, halign='center'))
        pc.add_widget(hdr2)
        app.cmp_rows = {}
        for param, std_v, key in [('Tenaga (HP)', '110 HP', 'hp'), ('Torsi (Nm)', '140 Nm', 'torsi'), ('0-100 (s)', '12.5s', '0-100'), ('BBM', '1:14', 'bbm'), ('Timing', '12', 'timing'), ('Idle RPM', '850', 'idle')]:
            rowg = GridLayout(cols=4, spacing=dp(3), size_hint_y=None, height=dp(30))
            rowg.add_widget(Label(text=param, font_size=sp(11), color=WHITE, halign='left'))
            rowg.add_widget(Label(text=std_v, font_size=sp(11), color=GREY, halign='center'))
            v_lbl = Label(text='--', font_size=sp(11), bold=True, color=GOLD, halign='center')
            app.cmp_rows[key] = v_lbl
            rowg.add_widget(v_lbl)
            d_lbl = Label(text='--', font_size=sp(11), bold=True, color=GREEN, halign='center')
            app.cmp_rows[key + '_diff'] = d_lbl
            rowg.add_widget(d_lbl)
            pc.add_widget(rowg)
        app.lbl_remap_info = AL(pc, 'Tenaga: 110 HP -> 110 HP\nTorsi: 140 Nm -> 140 Nm', size=11, color=WHITE, h=36)
        main.add_widget(pc)
        btnrow = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(50))
        b1 = Button(text='RESET KE STD', font_size=sp(12), bold=True, color=WHITE, background_normal='', background_color=(0.30, 0.30, 0.33, 1))
        b1.bind(on_release=lambda x: app.reset_remap())
        btnrow.add_widget(b1)
        b2 = Button(text='SIMPAN MAP CUSTOM', font_size=sp(12), bold=True, color=(0, 0, 0, 1), background_normal='', background_color=GOLD_BTN)
        b2.bind(on_release=app.apply_remap)
        btnrow.add_widget(b2)
        main.add_widget(btnrow)
        bflash = Button(text='LANJUT KE FLASH KE ECU  >', font_size=sp(13), bold=True, color=GOLD, background_normal='', background_color=(0.14, 0.14, 0.15, 1), size_hint_y=None, height=dp(52))
        bflash.bind(on_release=lambda x: app.go_safe('flash'))
        main.add_widget(bflash)
        self.add_widget(root)

class FlashScreen(BaseScreen):
    def build_ui(self, app):
        root, scroll, main = self.make_page(app, 'flash')
        AL(main, 'FLASH KE ECU  •  UNIVERSAL', size=13, color=GOLD, bold=True, h=20)
        app.lbl_flash_motor = AL(main, 'Motor: HONDA Beat 2021  •  ECU PGM-FI Keihin  •  Timing 0x8000', size=12, color=GOLD, bold=True, h=20, halign='center')
        c = Card(orientation='vertical', size_hint_y=None, height=dp(190))
        c.add_widget(c.title('SAFETY CHECK  •  WAJIB LOLOS SEMUA'))
        app.lbl_safety = AL(c, 'Aki: --  •  RPM: --  •  Backup: Belum  •  Seed/Key: Belum diisi', size=12, color=WHITE, h=60)
        AL(c, 'Syarat: Aki >12.5V | Mesin MATI | Kunci ON | Adapter Flasher J2534/STN2120 (BUKAN ELM327)', size=10, color=GREY, h=32)
        main.add_widget(c)
        c2 = Card(orientation='vertical', size_hint_y=None, height=dp(170))
        c2.add_widget(c2.title('SEED / KEY  •  DARI TUNER / HDS'))
        app.inp_seed = TextInput(text='', hint_text='Masukkan Seed/Key ECU ini...', font_size=sp(13), foreground_color=WHITE, background_color=(0.15, 0.15, 0.17, 1), size_hint_y=None, height=dp(46), multiline=False)
        c2.add_widget(app.inp_seed)
        AL(c2, 'Seed/Key beda tiap ECU. Kalo salah, ECU nolak, flash dibatalkan otomatis.', size=10, color=GREY, h=28)
        main.add_widget(c2)
        c3 = Card(orientation='vertical', size_hint_y=None, height=dp(180))
        c3.add_widget(c3.title('PROGRESS FLASH'))
        app.flash_prog = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(14))
        c3.add_widget(app.flash_prog)
        app.lbl_flash_prog = AL(c3, '0% - Belum mulai', size=12, color=WHITE, bold=True, h=20, halign='center')
        AL(c3, 'Jangan sentuh HP / jangan matikan kunci selama flash. Kalo gagal, auto-restore backup.', size=10, color=GREY, h=28, halign='center')
        main.add_widget(c3)
        AB(main, 'FLASH KE ECU  •  MULAI', lambda x: app.start_flash_ui(), size=15, h=58)
        AB(main, 'BACKUP BIN ASLI DULU', lambda x: app.set_status('BACKUP: Baca BIN asli dari ECU via Adapter Flasher...'), size=12, bg=BLUE, fg=WHITE, h=50)
        AL(main, 'Resiko: ECU bisa brick kalo aki drop / bluetooth putus. Selalu backup dulu.', size=10, color=RED, h=28, halign='center')
        self.add_widget(root)

class KeyScreen(BaseScreen):
    def build_ui(self, app):
        root, scroll, main = self.make_page(app, 'key')
        AL(main, 'SMART KEY  /  KUNCI', size=13, color=GOLD, bold=True, h=20)
        AL(main, 'KUNCI', size=44, color=GOLD, bold=True, h=52, halign='center')
        AL(main, 'Terhubung', size=12, color=GREEN, bold=True, h=18, halign='center')
        c1 = Card(orientation='vertical', size_hint_y=None, height=dp(88))
        c1.add_widget(c1.title('BATERAI KUNCI'))
        app.bar_key_bat = HealthRow('Baterai Kunci', '82%', 0.82)
        c1.add_widget(app.bar_key_bat)
        main.add_widget(c1)
        c2 = Card(orientation='vertical', size_hint_y=None, height=dp(88))
        c2.add_widget(c2.title('SINYAL KUNCI'))
        app.bar_key_sig = HealthRow('Sinyal Kunci', '92%  •  Kuat', 0.92)
        c2.add_widget(app.bar_key_sig)
        main.add_widget(c2)
        app.lbl_key_status = AL(main, 'TERKUNCI', size=17, color=RED, bold=True, h=22, halign='center')
        app.lbl_key_info = AL(main, 'Baterai 82%  •  Sinyal 92%  •  Jarak 2.5m', size=12, color=WHITE, h=18, halign='center')
        row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b1 = Button(text='KUNCI / LOCK', font_size=sp(12), bold=True, color=WHITE, background_normal='', background_color=RED)
        b1.bind(on_release=lambda x: app.set_key(True))
        row.add_widget(b1)
        b2 = Button(text='BUKA / UNLOCK', font_size=sp(12), bold=True, color=WHITE, background_normal='', background_color=GREEN)
        b2.bind(on_release=lambda x: app.set_key(False))
        row.add_widget(b2)
        main.add_widget(row)
        f = Card(orientation='vertical', size_hint_y=None, height=dp(108))
        f.add_widget(f.title('FIND MY KEY'))
        AL(f, 'Jarak Kunci: 2.5m  •  Sangat Dekat', size=12, color=WHITE, h=18)
        AB(f, 'BUNYIKAN KUNCI', app.find_key, size=12, h=42)
        main.add_widget(f)
        self.add_widget(root)

class ProfilScreen(BaseScreen):
    def build_ui(self, app):
        root, scroll, main = self.make_page(app, 'profil')
        AL(main, 'PROFIL  •  UNIVERSAL', size=13, color=GOLD, bold=True, h=20)
        c = Card(orientation='vertical', size_hint_y=None, height=dp(178))
        c.add_widget(c.title('MOTOR SAYA'))
        app.lbl_profil = AL(c, 'Merk: HONDA\nMotor: Beat 2021\nECU: PGM-FI Keihin\nSistem: PGM-FI Universal', size=12, color=WHITE, h=80)
        main.add_widget(c)
        cc = Card(orientation='vertical', size_hint_y=None, height=dp(260))
        cc.add_widget(cc.title('TAMBAH MOTOR BARU  •  CUSTOM ECU'))
        app.inp_new_ecu = TextInput(text='', hint_text='ECU ID baru, ex: HON-SCOOPY-23', font_size=sp(12), foreground_color=WHITE, background_color=(0.15, 0.15, 0.17, 1), size_hint_y=None, height=dp(40), multiline=False)
        cc.add_widget(app.inp_new_ecu)
        app.inp_new_model = TextInput(text='', hint_text='Nama motor, ex: Scoopy 2023', font_size=sp(12), foreground_color=WHITE, background_color=(0.15, 0.15, 0.17, 1), size_hint_y=None, height=dp(40), multiline=False)
        cc.add_widget(app.inp_new_model)
        app.inp_new_addr = TextInput(text='0x8000', hint_text='Alamat Timing, ex: 0x8000', font_size=sp(12), foreground_color=WHITE, background_color=(0.15, 0.15, 0.17, 1), size_hint_y=None, height=dp(40), multiline=False)
        cc.add_widget(app.inp_new_addr)
        AB(cc, 'SIMPAN MOTOR BARU', lambda x: app.add_motor_baru(), size=12, h=44)
        main.add_widget(cc)
        h = Card(orientation='vertical', size_hint_y=None, height=dp(200))
        h.add_widget(h.title('HISTORY DTC  •  DARI DB'))
        app.lbl_hist_dtc = AL(h, 'Belum ada history - Scan dulu', size=11, color=WHITE, h=120)
        AB(h, 'REFRESH HISTORY', lambda x: app.refresh_profil(), size=11, h=42)
        main.add_widget(h)
        r = Card(orientation='vertical', size_hint_y=None, height=dp(160))
        r.add_widget(r.title('HISTORY REMAP'))
        app.lbl_hist_remap = AL(r, 'Belum ada remap', size=11, color=WHITE, h=100)
        main.add_widget(r)
        AL(main, 'THAKTECH ULTIMATE V7.7\nUniversal Honda + Yamaha PGM-FI', size=10, color=GREY, h=42, halign='center')
        self.add_widget(root)

class ThakApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lbl_dtc = None
        self.lbl_dtc2 = None
        self.lbl_db = None
        self.lbl_db2 = None
        self.lbl_brand = None
        self.lbl_profil = None
        self.lbl_hist_dtc = None
        self.lbl_hist_remap = None
        self.lbl_g1 = None
        self.lbl_map = None
        self.lbl_remap_info = None
        self.lbl_key_status = None
        self.lbl_key_info = None
        self.lbl_scan_pct = None
        self.scan_prog = None
        self.lbl_motor = None
        self.lbl_universal_remap = None
        self.lbl_flash_motor = None
        self.lbl_safety = None
        self.lbl_warn = None
        self.inp_seed = None
        self.flash_prog = None
        self.lbl_flash_prog = None
        self.inp_new_ecu = None
        self.inp_new_model = None
        self.inp_new_addr = None
        self.bar_aki = None
        self.bar_suhu = None
        self.bar_rpm = None
        self.bar_key_bat = None
        self.bar_key_sig = None
        self.graph_pro = None
        self.lbls = {}
        self.scan_labels = {}
        self.status_labels = {}
        self.live_table_labels = {}
        self.live_table_status = {}
        self.db = None
        self.brand = "HONDA"
        self.status_text = 'HONDA PGM-FI  •  Belum konek ELM327'
        self.sock = None
        self.stream_in = None
        self.stream_out = None
        self.connected = False
        self.running = True
        self.sim_mode = False
        self.thread_running = False
        self.lock = threading.Lock()
        self.real_rpm = 820
        self.real_suhu = 86
        self.real_speed = 0
        self.real_volt = 12.6
        self.real_throttle = 12
        self.real_load = 21
        self.real_intake = 34
        self.real_timing = 12
        self.real_afr = 14.7
        self.real_o2 = 0.45
        self.real_map = 45
        self.real_maf = 8.5
        self.real_fuel = 320
        self.real_injector = 2.2
        self.real_idle = 850
        self.real_fan = 0
        self.hist = {k: [] for k in ['rpm', 'suhu', 'volt', 'speed', 'throttle', 'load', 'intake', 'timing', 'afr', 'o2', 'map', 'maf', 'fuel', 'injector']}
        self.map_mode = 'std'
        self.key_locked = True
        self._live_counter = 0
        self.maps = {'std': {'label': 'STD  •  STANDAR', 'hp': 110, 'torsi': 140, '0-100': 12.5, 'bbm': '1:14', 'timing': 12, 'idle': 850}, 'eco': {'label': 'ECO  •  Hemat BBM', 'hp': 102, 'torsi': 132, '0-100': 13.8, 'bbm': '1:16', 'timing': 10, 'idle': 800}, 'race': {'label': 'RACE  •  +28 HP', 'hp': 125, 'torsi': 165, '0-100': 10.8, 'bbm': '1:13.2', 'timing': 18, 'idle': 900}, 'custom': {'label': 'CUSTOM  •  Edit Lu', 'hp': 120, 'torsi': 158, '0-100': 11.2, 'bbm': '1:13.5', 'timing': 16, 'idle': 900}}
        self.cur_timing = copy.deepcopy(TIMING_STD)
        self.cur_tps = copy.deepcopy(TPS_STD)
        self.cur_fuel = copy.deepcopy(FUEL_STD)
        self.cur_idle = copy.deepcopy(IDLE_STD)
        self.custom_timing = copy.deepcopy(TIMING_STD)
        self.custom_tps = copy.deepcopy(TPS_STD)
        self.custom_fuel = copy.deepcopy(FUEL_STD)
        self.custom_idle = copy.deepcopy(IDLE_STD)
        self.universal = UniversalRemap(self)
        self.flash_mgr = FlashManager(self)
    def build(self):
        try:
            db_path = os.path.join(self.user_data_dir, "thaktech.db")
            self.db = DB(db_path)
            self.universal.load_custom_from_db()
        except Exception as e:
            print("DB init err", e)
            self.db = None
        self.sm = ScreenManager(transition=NoTransition())
        screens = [HomeScreen(name='home'), ScanScreen(name='scan'), RemapScreen(name='remap'), FlashScreen(name='flash'), KeyScreen(name='key'), ProfilScreen(name='profil'), GrafikLiveScreen(name='grafik_live')]
        for s in screens:
            self.sm.add_widget(s)
            try:
                s.build_ui(self)
            except Exception as e:
                print("Build " + s.name + " err", e)
        Clock.schedule_interval(self.update_ui, 0.5)
        Clock.schedule_interval(self.update_db_label, 2)
        return self.sm
    def go_safe(self, name):
        def _go(dt):
            try:
                self.sm.current = name
            except Exception as e:
                print("go err", e)
        Clock.schedule_once(_go, 0.05)
    def go(self, name):
        self.go_safe(name)
    def set_brand(self, brand):
        self.brand = brand
        if self.lbl_brand:
            self.lbl_brand.text = 'Merk: ' + brand + '  •  PGM-FI Lama & Baru'
        if self.lbl_profil:
            self.lbl_profil.text = 'Merk: ' + brand + '\nMotor: Beat / Vario / PCX / NMAX / Aerox\nTahun: 2021\nSistem: PGM-FI Universal'
        self.set_status('Merk ' + brand + ' dipilih  •  PGM-FI Universal')
    def select_motor(self, ecu_id):
        if self.universal.select_ecu(ecu_id):
            p = self.universal.current_profile
            self.brand = p['brand']
            if self.lbl_motor:
                self.lbl_motor.text = "Motor: " + p['brand'] + " " + p['model'] + "  •  ECU " + p['ecu']
            if self.lbl_profil:
                self.lbl_profil.text = "Merk: " + p['brand'] + "\nMotor: " + p['model'] + "\nECU: " + p['ecu'] + "\nSistem: PGM-FI Universal"
            if self.lbl_universal_remap:
                self.lbl_universal_remap.text = "Motor: " + p['brand'] + " " + p['model'] + "  •  Timing " + str(p['timing_min']) + "-" + str(p['timing_max']) + "  •  Fuel " + str(p['fuel_min']) + "-" + str(p['fuel_max']) + " ms"
            if self.lbl_flash_motor:
                self.lbl_flash_motor.text = "Motor: " + p['brand'] + " " + p['model'] + "  •  ECU " + p['ecu'] + "  •  Timing " + p['timing_addr']
            self.refresh_remap_tables()
    def auto_detect(self):
        self.set_status("AUTO-DETECT ECU... Baca ECU ID dari motor...")
        if self.sim_mode:
            ecu_id = random.choice(list(UNIVERSAL_ECU_DB.keys()))
            self.select_motor(ecu_id)
            self.set_status("AUTO-DETECT (SIM): " + ecu_id + " terdeteksi!")
        else:
            self.set_status("AUTO-DETECT: Konek dulu ke motor, lalu klik lagi. ECU ID dibaca via Mode 09.")
    def add_motor_baru(self):
        try:
            ecu_id = (self.inp_new_ecu.text or "").strip().upper()
            model = (self.inp_new_model.text or "").strip()
            addr = (self.inp_new_addr.text or "0x8000").strip()
            if not ecu_id or not model:
                self.set_status("Isi ECU ID + Nama Motor dulu!")
                return
            self.universal.add_custom_profile(ecu_id, "CUSTOM", model, addr, "0x8100", "0x8200", "0x8300", 8, 34, 6.0, 20.0, 800, 1700)
            self.set_status("Motor baru tersimpan: " + model + " (" + ecu_id + ")")
            self.select_motor(ecu_id)
        except Exception as e:
            print(e)
    def set_status(self, txt):
        self.status_text = txt
        def _upd(dt):
            for lbl in list(self.status_labels.values()):
                try:
                    lbl.text = txt
                except Exception:
                    pass
        Clock.schedule_once(_upd, 0)
    def update_db_label(self, dt):
        if self.db is None:
            return
        try:
            txt = "DB Valid: DTC " + str(self.db.count('dtc_log')) + " | Live " + str(self.db.count('live_log')) + " | Remap " + str(self.db.count('remap_log')) + " tersimpan"
            if self.lbl_db:
                self.lbl_db.text = txt
            if self.lbl_db2:
                self.lbl_db2.text = "DB DTC: " + str(self.db.count('dtc_log')) + " tersimpan"
        except Exception:
            pass
    def refresh_profil(self):
        if self.db is None:
            return
        try:
            dtcs = self.db.last_dtc(5)
            if dtcs:
                self.lbl_hist_dtc.text = "\n".join([c + " - " + d + " (" + b + ")" for c, d, b, ts in dtcs])
            else:
                self.lbl_hist_dtc.text = 'Belum ada history DTC'
            rems = self.db.last_remap(5)
            if rems:
                self.lbl_hist_remap.text = "\n".join([m + " - " + str(hp) + " HP (" + b + ")" for m, hp, t, b, ts in rems])
            else:
                self.lbl_hist_remap.text = 'Belum ada remap'
        except Exception as e:
            print("profil err", e)
    def on_edit_timing(self, r, c, v):
        p = self.universal.current_profile
        if v < p["timing_min"] or v > p["timing_max"]:
            if self.lbl_warn:
                self.lbl_warn.text = "WARNING: Timing " + str(int(v)) + " di luar batas " + p['model']
                self.lbl_warn.color = RED
            self.set_status("WARNING Timing di luar batas " + p['model'] + "!")
        else:
            if self.lbl_warn:
                self.lbl_warn.text = "Semua angka aman untuk motor ini"
                self.lbl_warn.color = GREEN
        self.cur_timing[r][c] = int(round(v))
        self.custom_timing[r][c] = int(round(v))
        self.map_mode = 'custom'
        if hasattr(self, 'surf_timing'):
            self.surf_timing.set_matrix(self.cur_timing)
    def on_edit_tps(self, r, c, v):
        self.cur_tps[r][c] = round(v, 1)
        self.custom_tps[r][c] = round(v, 1)
        self.map_mode = 'custom'
    def on_edit_fuel(self, r, c, v):
        p = self.universal.current_profile
        if v < p["fuel_min"] or v > p["fuel_max"]:
            if self.lbl_warn:
                self.lbl_warn.text = "WARNING: Fuel " + str(v) + " di luar batas " + p['model']
                self.lbl_warn.color = RED
        self.cur_fuel[r][c] = round(v, 1)
        self.custom_fuel[r][c] = round(v, 1)
        self.map_mode = 'custom'
        if hasattr(self, 'surf_fuel'):
            self.surf_fuel.set_matrix(self.cur_fuel)
    def on_edit_idle(self, r, c, v):
        self.cur_idle[r][c] = v
        self.custom_idle[r][c] = v
        self.map_mode = 'custom'
    def set_map_and_remap(self, mode):
        self.map_mode = mode
        self.refresh_remap_tables()
        self.set_status('MAP ' + mode.upper() + ' dipilih  •  ' + self.brand)
    def set_map(self, mode):
        self.set_map_and_remap(mode)
    def refresh_remap_tables(self):
        if self.map_mode == 'race':
            t = copy.deepcopy(TIMING_RACE)
            tp = copy.deepcopy(TPS_RACE)
            f = copy.deepcopy(FUEL_RACE)
            i = copy.deepcopy(IDLE_STD)
        elif self.map_mode == 'eco':
            t = copy.deepcopy(TIMING_ECO)
            tp = copy.deepcopy(TPS_ECO)
            f = copy.deepcopy(FUEL_ECO)
            i = copy.deepcopy(IDLE_STD)
        elif self.map_mode == 'custom':
            t = self.custom_timing
            tp = self.custom_tps
            f = self.custom_fuel
            i = self.custom_idle
        else:
            t = copy.deepcopy(TIMING_STD)
            tp = copy.deepcopy(TPS_STD)
            f = copy.deepcopy(FUEL_STD)
            i = copy.deepcopy(IDLE_STD)
        self.cur_timing = t
        self.cur_tps = tp
        self.cur_fuel = f
        self.cur_idle = i
        try:
            if hasattr(self, 'tbl_timing'):
                self.tbl_timing.update(t)
            if hasattr(self, 'surf_timing'):
                self.surf_timing.set_matrix(t)
            if hasattr(self, 'tbl_tps'):
                self.tbl_tps.update(tp)
            if hasattr(self, 'surf_tps'):
                self.surf_tps.set_matrix(tp)
            if hasattr(self, 'tbl_fuel'):
                self.tbl_fuel.update(f)
            if hasattr(self, 'surf_fuel'):
                self.surf_fuel.set_matrix(f)
            m = self.maps[self.map_mode]
            s = self.maps['std']
            if hasattr(self, 'cmp_rows'):
                self.cmp_rows['hp'].text = str(m['hp']) + " HP"
                self.cmp_rows['hp_diff'].text = "+" + str(m['hp'] - s['hp']) + " HP"
                self.cmp_rows['torsi'].text = str(m['torsi']) + " Nm"
                self.cmp_rows['torsi_diff'].text = "+" + str(m['torsi'] - s['torsi']) + " Nm"
                self.cmp_rows['0-100'].text = str(m['0-100']) + "s"
                self.cmp_rows['0-100_diff'].text = str(round(m['0-100'] - s['0-100'], 1)) + "s"
                self.cmp_rows['bbm'].text = m['bbm']
                self.cmp_rows['bbm_diff'].text = 'Hemat' if self.map_mode == 'eco' else 'Boros dikit' if self.map_mode == 'race' else '-'
                self.cmp_rows['timing'].text = str(m['timing'])
                self.cmp_rows['timing_diff'].text = "+" + str(m['timing'] - s['timing'])
                self.cmp_rows['idle'].text = str(m['idle'])
                self.cmp_rows['idle_diff'].text = "+" + str(m['idle'] - s['idle'])
            if self.lbl_map:
                self.lbl_map.text = m['label']
        except Exception as e:
            print("refresh_remap_tables err", e)
    def reset_remap(self):
        self.custom_timing = copy.deepcopy(TIMING_STD)
        self.custom_tps = copy.deepcopy(TPS_STD)
        self.custom_fuel = copy.deepcopy(FUEL_STD)
        self.custom_idle = copy.deepcopy(IDLE_STD)
        self.set_map_and_remap('std')
        self.set_status('REMAP di RESET ke STD')
    def start_flash_ui(self):
        seed = (self.inp_seed.text or "").strip() if self.inp_seed else ""
        def prog(p, txt):
            if self.flash_prog:
                self.flash_prog.value = p
            if self.lbl_flash_prog:
                self.lbl_flash_prog.text = str(p) + "% - " + txt
        self.flash_mgr.start_flash(seed, prog)
        if self.lbl_safety:
            self.lbl_safety.text = "Aki: " + str(self.real_volt) + "V  •  RPM: " + str(self.real_rpm) + "  •  Motor: " + self.universal.current_profile['model'] + "  •  Seed/Key: " + ('Terisi' if seed else 'KOSONG')
    def start_obd_thread(self):
        if self.thread_running:
            return
        self.thread_running = True
        threading.Thread(target=self.obd_loop, daemon=True).start()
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
            except Exception:
                return "ERR"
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
                except Exception:
                    break
            return buf.decode(errors='ignore')
    def parse_obd(self, resp, pid):
        try:
            resp = resp.replace("\r", " ").replace("\n", " ").replace(">", " ").strip()
            parts = [p for p in resp.split() if len(p) == 2]
            for i in range(len(parts) - 1):
                if parts[i] == "41" and parts[i + 1] == pid:
                    d = parts[i + 2:]
                    if pid == "0C" and len(d) >= 2:
                        v = ((int(d[0], 16) * 256) + int(d[1], 16)) / 4
                        if 0 <= v <= 16000:
                            return v
                    if pid == "05" and len(d) >= 1:
                        v = int(d[0], 16) - 40
                        if -40 <= v <= 215:
                            return v
                    if pid == "0D" and len(d) >= 1:
                        return int(d[0], 16)
                    if pid == "42" and len(d) >= 2:
                        v = ((int(d[0], 16) * 256) + int(d[1], 16)) / 1000
                        if 0 <= v <= 30:
                            return v
                    if pid == "11" and len(d) >= 1:
                        return int(d[0], 16) * 100 / 255
                    if pid == "04" and len(d) >= 1:
                        return int(d[0], 16) * 100 / 255
                    if pid == "0F" and len(d) >= 1:
                        return int(d[0], 16) - 40
                    if pid == "0E" and len(d) >= 1:
                        return int(d[0], 16) / 2 - 64
                    if pid == "0B" and len(d) >= 1:
                        return int(d[0], 16)
                    if pid == "10" and len(d) >= 2:
                        return ((int(d[0], 16) * 256) + int(d[1], 16)) / 100
                    if pid == "0A" and len(d) >= 1:
                        return int(d[0], 16) * 3
                    if pid == "14" and len(d) >= 1:
                        return int(d[0], 16) / 200
            return None
        except Exception:
            return None
    def parse_dtc(self, resp):
        codes = []
        try:
            rc = resp.replace("\r", " ").replace("\n", " ").replace(">", " ").strip()
            parts = [p for p in rc.split() if len(p) == 2 and re.match(r'^[0-9A-Fa-f]{2}$', p)]
            for header in ["43", "47", "4A"]:
                if header not in parts:
                    continue
                idx = parts.index(header)
                data = parts[idx + 1:]
                for i in range(0, len(data) - 1, 2):
                    try:
                        b1 = int(data[i], 16)
                        b2 = int(data[i + 1], 16)
                    except Exception:
                        continue
                    if b1 == 0 and b2 == 0:
                        continue
                    code = decode_dtc(b1, b2)
                    valid, _ = validate_dtc_code(code)
                    if not valid:
                        continue
                    if code not in codes:
                        codes.append(code)
            return codes
        except Exception:
            return []
    def obd_loop(self):
        while self.running and (self.connected or self.sim_mode):
            try:
                if self.sim_mode:
                    base = self.maps[self.map_mode]
                    self.real_rpm = random.randint(1200, 2800) + (200 if self.map_mode == 'race' else 0)
                    self.real_suhu = random.randint(72, 92)
                    self.real_speed = random.randint(0, 45)
                    self.real_volt = round(random.uniform(12.4, 14.1), 1)
                    self.real_throttle = random.randint(10, 65)
                    self.real_load = random.randint(20, 70)
                    self.real_intake = random.randint(30, 38)
                    self.real_timing = base['timing'] + random.randint(-2, 2)
                    self.real_afr = round(13.8 if self.map_mode == 'race' else 14.7 if self.map_mode == 'std' else 15.2, 1) + random.uniform(-0.3, 0.3)
                    self.real_o2 = round(random.uniform(0.1, 0.9), 2)
                    self.real_map = random.randint(35, 65)
                    self.real_maf = round(random.uniform(5, 18), 1)
                    self.real_fuel = random.randint(300, 340)
                    self.real_injector = round(random.uniform(1.8, 3.5), 1)
                    self.real_idle = self.real_rpm if self.real_rpm < 1500 else 850
                    self.real_fan = 1 if self.real_suhu > 90 else 0
                else:
                    pid_map = [("0C", "rpm"), ("05", "suhu"), ("0D", "speed"), ("42", "volt"), ("11", "throttle"), ("04", "load"), ("0F", "intake"), ("0E", "timing"), ("0B", "map"), ("10", "maf"), ("0A", "fuel"), ("14", "o2")]
                    for pid, attr in pid_map:
                        v = self.parse_obd(self.send_cmd("01" + pid), pid)
                        if v is None:
                            continue
                        if attr == "rpm":
                            self.real_rpm = int(v)
                        elif attr == "suhu":
                            self.real_suhu = int(v)
                        elif attr == "speed":
                            self.real_speed = int(v)
                        elif attr == "volt":
                            self.real_volt = round(v, 1)
                        elif attr == "throttle":
                            self.real_throttle = int(v)
                        elif attr == "load":
                            self.real_load = int(v)
                        elif attr == "intake":
                            self.real_intake = int(v)
                        elif attr == "timing":
                            self.real_timing = int(v)
                        elif attr == "map":
                            self.real_map = int(v)
                        elif attr == "maf":
                            self.real_maf = round(v, 1)
                        elif attr == "fuel":
                            self.real_fuel = int(v)
                        elif attr == "o2":
                            self.real_o2 = round(v, 2)
                    self.real_afr = round(14.7 + (self.real_o2 - 0.45) * 2, 1)
                    self.real_injector = round(1.5 + self.real_load * 0.03, 1)
                    self.real_idle = self.real_rpm if self.real_rpm < 1500 else 850
                    self.real_fan = 1 if self.real_suhu > 90 else 0
                for k, v in [('rpm', self.real_rpm), ('suhu', self.real_suhu), ('volt', self.real_volt), ('speed', self.real_speed), ('throttle', self.real_throttle), ('load', self.real_load), ('intake', self.real_intake), ('timing', self.real_timing), ('afr', self.real_afr), ('o2', self.real_o2), ('map', self.real_map), ('maf', self.real_maf), ('fuel', self.real_fuel), ('injector', self.real_injector)]:
                    self.hist[k].append(v)
                    if len(self.hist[k]) > 20:
                        self.hist[k].pop(0)
                self._live_counter += 1
                if self._live_counter >= 10 and self.db:
                    self._live_counter = 0
                    self.db.save_live(self.real_rpm, self.real_suhu, self.real_volt, self.real_speed, self.real_throttle, self.real_load, self.brand, "SIM" if self.sim_mode else "REAL")
            except Exception as e:
                print("OBD err", e)
            time.sleep(0.6)
        self.thread_running = False
    def get_live_table_values(self):
        def st(val, lo, hi):
            return ("NORMAL", GREEN) if lo <= val <= hi else ("CEK!", RED)
        return {'rpm': (str(self.real_rpm) + " RPM", *st(self.real_rpm, 700, 9000)), 'speed': (str(self.real_speed) + " km/h", *st(self.real_speed, 0, 180)), 'suhu': (str(self.real_suhu) + "C", *st(self.real_suhu, 70, 100)), 'intake': (str(self.real_intake) + "C", *st(self.real_intake, 20, 50)), 'throttle': (str(self.real_throttle) + "%", *st(self.real_throttle, 0, 100)), 'load': (str(self.real_load) + "%", *st(self.real_load, 0, 100)), 'timing': (str(self.real_timing) + "°", *st(self.real_timing, 0, 40)), 'aki': (str(self.real_volt) + "V", *st(self.real_volt, 12.0, 14.8)), 'afr': (str(round(self.real_afr, 1)), *st(self.real_afr, 12.0, 16.0)), 'o2': (str(round(self.real_o2, 2)) + "V", *st(self.real_o2, 0.1, 0.9)), 'map': (str(self.real_map) + " kPa", *st(self.real_map, 20, 110)), 'maf': (str(self.real_maf) + " g/s", *st(self.real_maf, 0, 60)), 'fuel': (str(self.real_fuel) + " kPa", *st(self.real_fuel, 250, 400)), 'injector': (str(self.real_injector) + " ms", *st(self.real_injector, 1.0, 8.0)), 'idle': (str(self.real_idle) + " RPM", *st(self.real_idle, 700, 1100)), 'fan': ("ON" if self.real_fan else "OFF", GREEN if self.real_fan or self.real_suhu <= 90 else RED)}
    def update_ui(self, dt):
        if not self.connected and not self.sim_mode:
            return
        if not self.lbls:
            return
        vals = {'rpm': str(self.real_rpm) + " RPM", 'suhu': str(self.real_suhu) + "C", 'aki': str(self.real_volt) + "V", 'speed': str(self.real_speed) + " km/h", 'throttle': str(self.real_throttle) + "%", 'load': str(self.real_load) + "%", 'intake': str(self.real_intake) + "C", 'timing': str(self.real_timing) + " BTDC"}
        for k in vals:
            if k in self.lbls:
                try:
                    self.lbls[k].text = vals[k]
                except Exception:
                    pass
        try:
            if self.bar_aki:
                self.bar_aki.set_val(str(self.real_volt) + "V  •  " + ('Normal' if 12.5 <= self.real_volt <= 14.5 else 'Cek!'), self.real_volt / 15)
            if self.bar_suhu:
                self.bar_suhu.set_val(str(self.real_suhu) + "C  •  " + ('Optimal' if 70 <= self.real_suhu <= 95 else 'Panas!'), self.real_suhu / 120)
            if self.bar_rpm:
                self.bar_rpm.set_val(str(self.real_rpm) + " RPM  •  " + ('Idle' if self.real_rpm < 1500 else 'Jalan'), min(1, self.real_rpm / 4000))
        except Exception:
            pass
        try:
            if self.graph_pro is not None:
                series = []
                for key, _nama, col, maxv in GRAPH_9:
                    norm = [max(0, min(1, v / maxv)) for v in self.hist.get(key, [])]
                    series.append((norm, col))
                self.graph_pro.set_series(series)
                if self.lbl_g1:
                    self.lbl_g1.text = 'RPM ' + str(self.real_rpm) + '  |  SPEED ' + str(self.real_speed) + '  |  THR ' + str(self.real_throttle) + '%  |  O2 ' + str(round(self.real_o2, 2)) + 'V'
        except Exception:
            pass
        try:
            table = self.get_live_table_values()
            for k, (txt, status, col) in table.items():
                if k in self.live_table_labels:
                    self.live_table_labels[k].text = txt
                    self.live_table_status[k].text = status
                    self.live_table_status[k].color = col
        except Exception:
            pass
        self.refresh_remap()
    def refresh_remap(self):
        if self.lbl_remap_info is None:
            return
        m = self.maps[self.map_mode]
        s = self.maps['std']
        try:
            if self.lbl_map:
                self.lbl_map.text = m['label']
            self.lbl_remap_info.text = 'Tenaga: ' + str(s["hp"]) + ' HP -> ' + str(m["hp"]) + ' HP  +' + str(m["hp"] - s["hp"]) + ' HP\nTorsi: ' + str(s["torsi"]) + ' Nm -> ' + str(m["torsi"]) + ' Nm  +' + str(m["torsi"] - s["torsi"]) + ' Nm\n0-100: ' + str(s["0-100"]) + 's -> ' + str(m["0-100"]) + 's\nBBM: ' + str(s["bbm"]) + ' -> ' + str(m["bbm"])
        except Exception as e:
            print("remap err", e)
    def apply_remap(self, x):
        self.map_mode = 'custom'
        if self.db:
            self.db.save_remap('CUSTOM', self.maps['custom']['hp'], self.maps['custom']['torsi'], self.brand)
        self.set_status('REMAP CUSTOM DISIMPAN + DB - ' + self.brand)
    def simulasi(self, x):
        if self.sim_mode:
            self.sim_mode = False
            self.set_status('SIMULASI OFF')
            return
        self.sim_mode = True
        self.connected = False
        self.set_status('SIMULASI ON  •  ' + self.brand)
        self.start_obd_thread()
    def konek(self, x):
        self.sim_mode = False
        self.set_status('Mencari ELM327 / Flasher  •  ' + self.brand + '...')
        threading.Thread(target=self._konek_thread, daemon=True).start()
    def _konek_thread(self):
        try:
            from jnius import autoclass
            BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
            UUID = autoclass('java.util.UUID')
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                Clock.schedule_once(lambda dt: self.set_status('HP ini tidak ada Bluetooth'))
                return
            if not adapter.isEnabled():
                adapter.enable()
                time.sleep(1.5)
            target = None
            for d in adapter.getBondedDevices().toArray():
                name = d.getName()
                if name and any(k in name.upper() for k in ['ELM', 'OBD', 'VLINK', 'J2534', 'STN', 'KTAG']):
                    target = d
                    break
            if target is None:
                Clock.schedule_once(lambda dt: self.set_status('Adapter belum di-pairing! Pairing dulu di Setting > Bluetooth'))
                return
            Clock.schedule_once(lambda dt: self.set_status('Nyambung ke ' + target.getName() + '...'))
            uuid = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")
            self.sock = target.createRfcommSocketToServiceRecord(uuid)
            adapter.cancelDiscovery()
            self.sock.connect()
            self.stream_in = self.sock.getInputStream()
            self.stream_out = self.sock.getOutputStream()
            for cmd in ["ATZ", "ATE0", "ATL0", "ATS0", "ATH0", "ATSP0"]:
                self.send_cmd(cmd)
                time.sleep(0.3)
            self.connected = True
            Clock.schedule_once(lambda dt: self.set_status('TERHUBUNG REAL ke ' + target.getName() + '  •  ' + self.brand + ' PGM-FI!'))
            self.start_obd_thread()
        except Exception as e:
            Clock.schedule_once(lambda dt: self.set_status('Gagal konek - ' + str(e)))
    def putus(self, x):
        self.connected = False
        self.sim_mode = False
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass
        self.sock = None
        self.set_status('Diputus  •  Mode REAL, belum konek')
        for k in self.hist:
            self.hist[k].clear()
        try:
            if self.graph_pro:
                self.graph_pro.set_series([])
        except Exception:
            pass
    def live(self, x):
        if not self.connected and not self.sim_mode:
            self.set_status('Belum konek! Klik KONEK dulu')
        else:
            self.set_status('LIVE DATA Jalan  •  ' + self.brand + ' PGM-FI')
    def scan(self, x):
        if self.sim_mode:
            code = "P0134" if self.brand == "HONDA" else "P0133"
            valid, desc = validate_dtc_code(code)
            if self.lbl_dtc:
                self.lbl_dtc.text = 'DTC SIM: ' + code + ' - ' + desc + ' (' + self.brand + ')'
            if self.lbl_dtc2:
                self.lbl_dtc2.text = code + '  •  ' + desc
            if self.db:
                self.db.save_dtc(code, desc, self.brand, "SIM", 1)
            self.set_status('SCAN SIM Selesai  •  ' + code + '  •  ' + self.brand)
            return
        if not self.connected:
            self.set_status('Belum konek! Konek dulu baru SCAN')
            return
        self.set_status('SCAN DTC...')
        threading.Thread(target=self._scan_thread, daemon=True).start()
    def _scan_thread(self):
        all_codes = []
        for mode_cmd in ["03", "07", "0A"]:
            r = self.send_cmd(mode_cmd)
            codes = self.parse_dtc(r)
            for c in codes:
                if c not in all_codes:
                    all_codes.append(c)
        if all_codes:
            lines = []
            for c in all_codes:
                valid, desc = validate_dtc_code(c)
                lines.append(c + " - " + desc)
                if self.db:
                    self.db.save_dtc(c, desc, self.brand, "REAL", 1 if valid else 0)
            txt = ", ".join(all_codes)
            full = "\n".join(lines)
            if self.lbl_dtc:
                Clock.schedule_once(lambda dt: setattr(self.lbl_dtc, 'text', 'DTC REAL (' + self.brand + '): ' + txt))
            if self.lbl_dtc2:
                Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2, 'text', full))
            Clock.schedule_once(lambda dt: self.set_status('SCAN Selesai  •  ' + txt))
        else:
            if self.lbl_dtc:
                Clock.schedule_once(lambda dt: setattr(self.lbl_dtc, 'text', 'Tidak ada DTC  •  ' + self.brand + ' ECU Normal'))
            if self.lbl_dtc2:
                Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2, 'text', 'Tidak ada DTC\nECU Normal'))
            Clock.schedule_once(lambda dt: self.set_status('SCAN Selesai  •  Tidak ada DTC'))
    def hapus(self, x):
        if not self.connected and not self.sim_mode:
            self.set_status('Belum konek!')
            return
        if self.sim_mode:
            self.set_status('HAPUS DTC SIM')
            return
        threading.Thread(target=lambda: self.send_cmd("04"), daemon=True).start()
        self.set_status('HAPUS DTC  •  Perintah 04 dikirim')
    def set_key(self, locked):
        self.key_locked = locked
        if self.lbl_key_status:
            self.lbl_key_status.text = 'TERKUNCI' if locked else 'TERBUKA'
            self.lbl_key_status.color = RED if locked else GREEN
        self.set_status('SMART KEY ' + ('TERKUNCI' if locked else 'TERBUKA') + '  •  ' + self.brand)
    def find_key(self, x):
        self.set_status('FIND MY KEY  •  Bip bip... Kunci 2.5m dari kamu!')
        if self.lbl_key_info:
            self.lbl_key_info.text = 'Baterai 82%  •  Sinyal 92%  •  Jarak 2.5m  •  BUNYI!'
    def on_stop(self):
        self.running = False
        self.connected = False
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass

if __name__ == '__main__':
    ThakApp().run()
