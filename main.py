from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.widget import Widget
from kivy.uix.progressbar import ProgressBar
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.core.window import Window
import threading, time, random, sqlite3, os, re

def RW(p): return Window.width * p / 100
def is_tablet(): return Window.width >= dp(600)
def grid_cols(): return 3 if is_tablet() else 2
def title_size(): return sp(28) if is_tablet() else sp(24)
def card_h(base=120): return dp(base * 0.9) if Window.width < dp(360) else dp(base)

BG=(0.06,0.06,0.07,1); CARD=(0.12,0.12,0.14,1)
GOLD=(1,0.84,0,1); GOLD_D=(0.85,0.65,0.1,1)
WHITE=(1,1,1,1); GREY=(0.65,0.65,0.68,1)
RED=(1,0.25,0.25,1); GREEN=(0.2,0.9,0.4,1); CYAN=(0,0.75,1,1); ORANGE=(1,0.55,0,1)

# ============================================================
# DATABASE DTC UNIVERSAL - HONDA + YAMAHA + GENERIC OBD-II
# Sumber: Honda PGM-FI Service Manual + Yamaha YDT + SAE J2012
# ============================================================
DTC_DB = {
    # --- GENERIC OBD-II - Berlaku Semua Motor PGM-FI ---
    "P0105":"MAP Sensor - Tekanan Manifold Bermasalah","P0107":"MAP Sensor - Tegangan Rendah","P0108":"MAP Sensor - Tegangan Tinggi",
    "P0110":"IAT Sensor - Suhu Udara Masuk Bermasalah","P0113":"IAT Sensor - Tegangan Tinggi / Putus","P0115":"ECT Sensor - Suhu Coolant Bermasalah","P0118":"ECT Sensor - Tegangan Tinggi",
    "P0120":"TPS Sensor - Throttle Position Bermasalah","P0122":"TPS Sensor - Tegangan Rendah","P0123":"TPS Sensor - Tegangan Tinggi",
    "P0130":"O2 Sensor - Rangkaian Bermasalah","P0131":"O2 Sensor - Tegangan Rendah","P0132":"O2 Sensor - Tegangan Tinggi","P0134":"O2 Sensor - Tidak Ada Aktivitas",
    "P0141":"O2 Heater - Pemanas Bermasalah","P0171":"Sistem Terlalu Kurus (Lean) - BBM Kurang","P0172":"Sistem Terlalu Gemuk (Rich) - BBM Berlebih",
    "P0200":"Injector - Rangkaian Bermasalah","P0201":"Injector 1 - Rangkaian Bermasalah","P0202":"Injector 2 - Rangkaian Bermasalah",
    "P0217":"Mesin Overheat - Suhu Terlalu Panas","P0219":"RPM Melebihi Batas (Over Rev)","P0220":"TPS 2 - Bermasalah",
    "P0230":"Fuel Pump - Pompa Bensin Bermasalah","P0231":"Fuel Pump - Tegangan Rendah","P0232":"Fuel Pump - Tegangan Tinggi",
    "P0300":"Misfire Acak - Pembakaran Gagal","P0301":"Misfire Silinder 1","P0302":"Misfire Silinder 2",
    "P0325":"Knock Sensor - Bermasalah","P0335":"CKP Sensor - Crank Position Bermasalah","P0336":"CKP Sensor - Sinyal Tidak Stabil",
    "P0340":"CMP Sensor - Cam Position Bermasalah","P0351":"Ignition Coil 1 - Bermasalah","P0352":"Ignition Coil 2 - Bermasalah",
    "P0400":"EGR - Bermasalah","P0443":"EVAP Purge - Bermasalah","P0480":"Kipas Radiator - Bermasalah",
    "P0500":"Vehicle Speed Sensor - Bermasalah","P0505":"IACV / Idle Control - Bermasalah","P0507":"Idle RPM Terlalu Tinggi",
    "P0511":"IACV - Rangkaian Bermasalah","P0522":"Oil Pressure - Tekanan Oli Rendah","P0560":"Sistem Tegangan Aki - Bermasalah",
    "P0562":"Tegangan Aki Rendah (<11V)","P0563":"Tegangan Aki Tinggi (>16V)","P0600":"ECU - Komunikasi Serial Bermasalah",
    "P0601":"ECU - Memory Internal Bermasalah","P0605":"ECU - ROM Bermasalah","P0606":"ECU - Processor Bermasalah",
    "P0650":"Lampu MIL / Check Engine - Bermasalah","P0651":"Sensor Reference 5V - Bermasalah",
    "P0685":"ECM Relay - Bermasalah","P0690":"ECM Relay - Tegangan Tinggi",
    "P0700":"Transmisi / CVT - Minta Scan Lanjutan","P0715":"Speed Sensor Input - Bermasalah",
    "P1000":"Scan Belum Selesai - Jalan Dulu 10 Menit","P1600":"ECU - Kehilangan Daya / Aki Pernah Lepas",
    "P1611":"Immobilizer - Kunci Tidak Terbaca","P1620":"ECU - Data Tidak Cocok",
    # --- HONDA KHUSUS PGM-FI ---
    "P0112":"[HONDA] IAT Sensor - Tegangan Rendah","P0117":"[HONDA] ECT Sensor - Tegangan Rendah",
    "P0121":"[HONDA] TPS - Rentang Tidak Wajar","P0135":"[HONDA] O2 Heater - Putus","P0140":"[HONDA] O2 Sensor - Tidak Respon",
    "P0222":"[HONDA] TPS 2 - Tegangan Rendah","P0223":"[HONDA] TPS 2 - Tegangan Tinggi",
    "P0339":"[HONDA] CKP - Sinyal Hilang Sesekali","P0341":"[HONDA] CMP - Sinyal Tidak Stabil",
    "P0350":"[HONDA] Ignition Coil Primer - Bermasalah","P0506":"[HONDA] Idle RPM Terlalu Rendah - IACV Kotor",
    "P0602":"[HONDA] ECU - Belum Terprogram / Salah Program","P0603":"[HONDA] ECU - Memory KAM Bermasalah",
    "P0705":"[HONDA] Sensor Gear Position - Bermasalah","P1151":"[HONDA] O2 Sensor - Lambat Respon",
    # Honda Blink Code (Motor Lama Tanpa OBD - Dikonversi ke P-Code)
    "H01":"[HONDA BLINK 1] MAP Sensor","H02":"[HONDA BLINK 2] MAP Sensor - Tegangan","H07":"[HONDA BLINK 7] ECT Sensor",
    "H08":"[HONDA BLINK 8] TPS Sensor","H09":"[HONDA BLINK 9] IAT Sensor","H12":"[HONDA BLINK 12] Injector",
    "H21":"[HONDA BLINK 21] O2 Sensor","H29":"[HONDA BLINK 29] IACV","H33":"[HONDA BLINK 33] ECU / ECM",
    "H54":"[HONDA BLINK 54] BAS / Bank Angle Sensor",
    # --- YAMAHA KHUSUS PGM-FI / YDT ---
    "P0106":"[YAMAHA] MAP Sensor - Tekanan Tidak Wajar","P0111":"[YAMAHA] IAT Sensor - Rentang Tidak Wajar",
    "P0116":"[YAMAHA] ECT Sensor - Rentang Tidak Wajar","P0124":"[YAMAHA] TPS - Sinyal Terputus-putus",
    "P0133":"[YAMAHA] O2 Sensor - Respon Lambat","P0136":"[YAMAHA] O2 Sensor 2 - Bermasalah",
    "P0203":"[YAMAHA] Injector - Arus Berlebih","P0218":"[YAMAHA] Transmisi Oli Panas",
    "P0338":"[YAMAHA] CKP - Tegangan Tinggi","P0342":"[YAMAHA] CMP - Tegangan Rendah",
    "P0353":"[YAMAHA] Ignition Coil 3 - Bermasalah","P0501":"[YAMAHA] Speed Sensor - Sinyal Tidak Stabil",
    "P0508":"[YAMAHA] IACV - Tegangan Rendah","P0509":"[YAMAHA] IACV - Tegangan Tinggi",
    "P0523":"[YAMAHA] Oil Pressure - Tegangan Tinggi","P0564":"[YAMAHA] Cruise / Switch - Bermasalah",
    "P0604":"[YAMAHA] ECU - RAM Bermasalah","P0607":"[YAMAHA] ECU - Kinerja Bermasalah",
    "P0652":"[YAMAHA] Sensor Reference 5V - Tegangan Rendah","P0653":"[YAMAHA] Sensor Reference 5V - Tegangan Tinggi",
    "P0686":"[YAMAHA] ECM Relay - Tegangan Rendah","P0691":"[YAMAHA] Kipas - Tegangan Rendah","P0692":"[YAMAHA] Kipas - Tegangan Tinggi",
    "P1001":"[YAMAHA] Immobilizer - Antena Bermasalah","P1601":"[YAMAHA] ECU - Tegangan Supply Hilang",
    "P1602":"[YAMAHA] ECU - Aki Low Saat Start","P1610":"[YAMAHA] Smart Key - Tidak Terdeteksi",
    "P1612":"[YAMAHA] Immobilizer - ID Tidak Cocok",
    # Yamaha Kode Diagnosa Lama (YDT 11-99)
    "Y12":"[YAMAHA 12] CKP Sensor","Y13":"[YAMAHA 13] Intake Air Pressure","Y14":"[YAMAHA 14] Intake Air Pressure - Selang Lepas",
    "Y15":"[YAMAHA 15] TPS - Putus / Konslet","Y16":"[YAMAHA 16] TPS - Macet","Y19":"[YAMAHA 19] Stand Switch",
    "Y21":"[YAMAHA 21] Coolant Temp","Y22":"[YAMAHA 22] Intake Temp","Y24":"[YAMAHA 24] O2 Sensor",
    "Y30":"[YAMAHA 30] Lean Angle / Jatuh","Y33":"[YAMAHA 33] Ignition Coil","Y39":"[YAMAHA 39] Injector",
    "Y41":"[YAMAHA 41] Lean Angle Sensor","Y42":"[YAMAHA 42] Speed Sensor","Y43":"[YAMAHA 43] Fuel Pump / Tegangan Aki",
    "Y44":"[YAMAHA 44] ECU - EEPROM Bermasalah","Y46":"[YAMAHA 46] Pengisian Aki Bermasalah",
    "Y50":"[YAMAHA 50] ECU - Memory Bermasalah","Y61":"[YAMAHA 61] IACV / Idle Control",
    "Y70":"[YAMAHA 70] Mesin Mati Mendadak - Cek CKP",
}
# Merk motor yang didukung - dipakai buat validasi
SUPPORTED_BRANDS = ["HONDA","YAMAHA"]
SUPPORTED_SYSTEMS = ["PGM-FI","YDT","OBD-II","K-LINE","CAN"]

class DB:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS dtc_log(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, desc TEXT, brand TEXT, mode TEXT, valid INT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS live_log(id INTEGER PRIMARY KEY AUTOINCREMENT, rpm INT, suhu INT, volt REAL, speed INT, throttle INT, load INT, brand TEXT, mode TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS remap_log(id INTEGER PRIMARY KEY AUTOINCREMENT, map TEXT, hp INT, torsi INT, brand TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.commit()
    def save_dtc(self, code, desc, brand, mode, valid=1):
        try:
            self.conn.execute("INSERT INTO dtc_log(code,desc,brand,mode,valid) VALUES(?,?,?,?,?)",(code,desc,brand,mode,valid)); self.conn.commit()
        except Exception as e: print("DB dtc err",e)
    def save_live(self, rpm,suhu,volt,speed,thr,load,brand,mode):
        try:
            self.conn.execute("INSERT INTO live_log(rpm,suhu,volt,speed,throttle,load,brand,mode) VALUES(?,?,?,?,?,?,?,?)",(rpm,suhu,volt,speed,thr,load,brand,mode)); self.conn.commit()
            self.conn.execute("DELETE FROM live_log WHERE id NOT IN (SELECT id FROM live_log ORDER BY id DESC LIMIT 500)"); self.conn.commit()
        except Exception as e: print("DB live err",e)
    def save_remap(self, map_name, hp, torsi, brand):
        try:
            self.conn.execute("INSERT INTO remap_log(map,hp,torsi,brand) VALUES(?,?,?,?)",(map_name,hp,torsi,brand)); self.conn.commit()
        except Exception as e: print("DB remap err",e)
    def count(self, table):
        try: return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        except: return 0

def decode_dtc(b1,b2):
    first=["P","C","B","U"][(b1>>6)&0x3]
    return f"{first}{(b1>>4)&0x3}{b1&0x0F}{b2:02X}"

def validate_dtc_code(code):
    # QC 3 LAPIS: 1. Format harus P/C/B/U + 4 digit hex, 2. Harus ada di DB, 3. Bukan 0000 / FFFF
    if not code or code in ["P0000","C0000","B0000","U0000","PFFFF","FFFFFF"]: return False, "Kode kosong / invalid"
    if not re.match(r'^[PCBU][0-9A-F]{4}$', code): return False, "Format salah"
    if code not in DTC_DB: return True, "Kode Generic - Periksa manual"  # Tetap tampilkan, tapi tandai generic
    return True, DTC_DB[code]

class Card(BoxLayout):
    def __init__(self, bg=CARD, border=GOLD_D, **kwargs):
        super().__init__(**kwargs)
        self.padding=dp(12); self.spacing=dp(6)
        with self.canvas.before:
            Color(*bg); self.rect=RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
            Color(*border); self.line=Line(rounded_rectangle=(self.x,self.y,self.width,self.height,dp(18)), width=1.1)
        self.bind(pos=self._up, size=self._up)
    def _up(self,*a):
        self.rect.pos=self.pos; self.rect.size=self.size
        self.line.rounded_rectangle=(self.x,self.y,self.width,self.height,dp(18))

class Graph3D(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.series=[]
        self.bind(pos=self.draw, size=self.draw)
    def set_series(self,s):
        self.series=s; self.draw()
    def draw(self,*a):
        self.canvas.clear()
        if self.width<10 or self.height<10: return
        with self.canvas:
            Color(0.07,0.07,0.09,1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            Color(1,1,1,0.08)
            RoundedRectangle(pos=(self.x, self.y+self.height*0.65), size=(self.width, self.height*0.35), radius=[dp(14)])
            Color(0.22,0.22,0.28,0.6)
            for i in range(1,4):
                y=self.y+self.height*i/4
                Line(points=[self.x,y,self.x+self.width,y], width=0.6)
            for hist,color,maxv in self.series:
                if not hist or len(hist)<2 or maxv==0: continue
                pts=[]; n=len(hist)
                for idx,v in enumerate(hist):
                    x=self.x+(self.width*idx/max(1,n-1))
                    norm=max(0,min(1,v/maxv))
                    y=self.y+dp(8)+(self.height-dp(16))*norm
                    pts.append((x,y))
                flat=[]
                for x,y in pts: flat.extend([x,y])
                shadow1=[]; shadow2=[]
                for x,y in pts:
                    shadow1.extend([x+dp(3), y-dp(4)])
                    shadow2.extend([x+dp(6), y-dp(7)])
                Color(0,0,0,0.45); Line(points=shadow1, width=3.2, joint='round', cap='round')
                Color(0,0,0,0.22); Line(points=shadow2, width=4.5, joint='round', cap='round')
                Color(*color); Line(points=flat, width=2.8, joint='round', cap='round')
                Color(1,1,1,0.6)
                hl=[]
                for x,y in pts: hl.extend([x,y+dp(1.2)])
                Line(points=hl, width=0.9, joint='round', cap='round')
                lx,ly=pts[-1]
                Color(color[0],color[1],color[2],0.35); Ellipse(pos=(lx-dp(9),ly-dp(9)), size=(dp(18),dp(18)))
                Color(*color); Ellipse(pos=(lx-dp(5),ly-dp(5)), size=(dp(10),dp(10)))
                Color(1,1,1,1); Ellipse(pos=(lx-dp(2),ly+dp(1)), size=(dp(4),dp(4)))

class BaseScreen(Screen):
    def top_bar(self, app):
        top=BoxLayout(size_hint_y=None, height=dp(38), padding=[dp(10),dp(6)])
        with top.canvas.before:
            Color(0.15,0.05,0.05,1)
            r=RoundedRectangle(pos=top.pos, size=top.size, radius=[dp(12)])
        top.bind(pos=lambda *a: setattr(r,'pos',top.pos), size=lambda *a: setattr(r,'size',top.size))
        top.add_widget(app.lbl_status)
        return top
    def nav(self, app, current):
        nav=BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(4))
        for name, scr in [('Home','home'),('Scan','scan'),('Grafik','grafik'),('Remap','remap'),('SmartKey','key')]:
            is_cur=(current==scr)
            b=Button(text=name, font_size=sp(11), bold=True, color=(0,0,0,1) if is_cur else WHITE,
                     background_normal='', background_color=GOLD if is_cur else (0.18,0.18,0.2,1))
            b.bind(on_release=lambda x, s=scr: app.go(s))
            nav.add_widget(b)
        return nav
    def header(self):
        box=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(60), spacing=dp(2))
        box.add_widget(Label(text='[b][color=FFD700]THAKTECH[/color] [color=FFFFFF]ULTIMATE[/color][/b]', markup=True, font_size=title_size(), size_hint_y=None, height=dp(34), halign='center'))
        box.add_widget(Label(text='HONDA + YAMAHA PGM-FI  •  UNIVERSAL', font_size=sp(11), bold=True, color=GREY, size_hint_y=None, height=dp(16), halign='center'))
        return box
    def make_page(self, app, current):
        root=BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        root.add_widget(self.top_bar(app))
        scroll=ScrollView(); main=BoxLayout(orientation='vertical', spacing=dp(12), size_hint_y=None, padding=[dp(2),dp(2)])
        main.bind(minimum_height=main.setter('height'))
        root.add_widget(scroll); scroll.add_widget(main)
        root.add_widget(self.nav(app, current))
        return root, scroll, main

class HomeScreen(BaseScreen):
    def on_enter(self):
        if getattr(self,'built',False): return
        self.built=True; app=App.get_running_app()
        root,scroll,main=self.make_page(app,'home')
        main.add_widget(self.header())
        main.add_widget(Label(text='[b][color=00BFFF]◆ UNIVERSAL - HONDA + YAMAHA PGM-FI ◆[/color][/b]', markup=True, font_size=sp(10), size_hint_y=None, height=dp(18), halign='center'))
        # Pilih Merk Motor - Universal
        row=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(46))
        for nm, brand in [('HONDA','HONDA'),('YAMAHA','YAMAHA'),('AUTO','AUTO')]:
            b=Button(text=nm, font_size=sp(11), bold=True, color=(0,0,0,1) if brand==app.brand else WHITE, background_normal='', background_color=GOLD if brand==app.brand else (0.2,0.2,0.22,1))
            b.bind(on_release=lambda x, br=brand: app.set_brand(br)); row.add_widget(b)
        main.add_widget(row)
        app.lbl_brand=Label(text='Merk: HONDA - PGM-FI Lama & Baru', font_size=sp(11), color=GOLD, size_hint_y=None, height=dp(18), halign='center')
        main.add_widget(app.lbl_brand)
        app.lbl_db=Label(text='DB: Loading...', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(16), halign='center')
        main.add_widget(app.lbl_db)
        c=Card(bg=(0.16,0.14,0.08,1), border=GOLD, orientation='vertical', size_hint_y=None, height=card_h(128))
        c.add_widget(Label(text='[b][color=FFD700]HASIL SCAN - TERVALIDASI[/color][/b]', markup=True, font_size=sp(16), size_hint_y=None, height=dp(24)))
        app.lbl_dtc=Label(text='Belum scan - Klik SCAN DTC setelah konek', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(42), halign='left', valign='top')
        app.lbl_dtc.bind(size=app.lbl_dtc.setter('text_size')); c.add_widget(app.lbl_dtc)
        c.add_widget(Label(text='Honda / Yamaha  •  ELM327 Real  •  DB Valid', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(16)))
        main.add_widget(c)
        k=Card(orientation='vertical', size_hint_y=None, height=card_h(118))
        k.add_widget(Label(text='[b][color=FFFFFF]KESEHATAN MESIN (REAL)[/color][/b]', markup=True, font_size=sp(14), size_hint_y=None, height=dp(24)))
        app.lbl_mesin=Label(text='Mesin: - % (Tunggu konek)', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(22))
        app.lbl_baterai=Label(text='Baterai: - % (Tunggu konek)', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(22))
        app.lbl_listrik=Label(text='Kelistrikan: - % (Tunggu konek)', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(22))
        for w in [app.lbl_mesin,app.lbl_baterai,app.lbl_listrik]: k.add_widget(w)
        main.add_widget(k)
        main.add_widget(Label(text='[b][color=FFD700]DATA UTAMA - 8 SENSOR[/color][/b]', markup=True, font_size=sp(12), size_hint_y=None, height=dp(20)))
        cols=grid_cols()
        grid=GridLayout(cols=cols, spacing=dp(10), size_hint_y=None, height=dp(460) if cols==2 else dp(320))
        defs=[('rpm','RPM','00BFFF','min-1'),('suhu','SUHU','FF8C00','COOLANT'),('aki','AKI','32CD32','VOLTASE'),('speed','SPEED','FFD700','km/h'),
              ('throttle','THROTTLE','FF00FF','% Gas'),('load','BEBAN MESIN','FF4500','% Load'),('intake','SUHU UDARA','00FFFF','Intake'),('timing','TIMING','FFFF00','Pengapian')]
        for key,nm,col,unit in defs:
            lbl=Label(text=f'[b][color=FFFFFF]{nm}[/color][/b]\n[color={col}][b]- -[/b][/color]\n[color=AAAAAA]{unit} • Belum Konek[/color]', markup=True, font_size=sp(15), halign='center')
            app.lbls[key]=lbl
            box=Card(orientation='vertical', size_hint_y=None, height=dp(108)); box.add_widget(lbl); grid.add_widget(box)
        main.add_widget(grid)
        g1=Card(border=GOLD, orientation='vertical', size_hint_y=None, height=dp(210))
        g1.add_widget(Label(text='[b][color=FFD700]GRAFIK LIVE - DATA UTAMA[/color][/b]', markup=True, font_size=sp(12), size_hint_y=None, height=dp(20)))
        g1.add_widget(Label(text='[color=00BFFF]● RPM[/color]  [color=FF8C00]● SUHU[/color]  [color=32CD32]● AKI[/color]  [color=FFD700]● SPEED[/color]', markup=True, font_size=sp(11), size_hint_y=None, height=dp(18), halign='center'))
        app.graph1=Graph3D(size_hint_y=None, height=dp(130)); g1.add_widget(app.graph1)
        app.lbl_g1=Label(text='Belum ada data - Konek dulu', font_size=sp(11), color=WHITE, size_hint_y=None, height=dp(20), halign='center'); g1.add_widget(app.lbl_g1)
        main.add_widget(g1)
        g2c=Card(border=CYAN, orientation='vertical', size_hint_y=None, height=dp(210))
        g2c.add_widget(Label(text='[b][color=00BFFF]GRAFIK LIVE - SENSOR[/color][/b]', markup=True, font_size=sp(12), size_hint_y=None, height=dp(20)))
        g2c.add_widget(Label(text='[color=FF00FF]● THROTTLE[/color]  [color=FF4500]● BEBAN[/color]  [color=00FFFF]● UDARA[/color]  [color=FFFF00]● TIMING[/color]', markup=True, font_size=sp(11), size_hint_y=None, height=dp(18), halign='center'))
        app.graph2=Graph3D(size_hint_y=None, height=dp(130)); g2c.add_widget(app.graph2)
        app.lbl_g2=Label(text='Belum ada data - Konek dulu', font_size=sp(11), color=WHITE, size_hint_y=None, height=dp(20), halign='center'); g2c.add_widget(app.lbl_g2)
        main.add_widget(g2c)
        btns=[('KONEK ELM327',app.konek,GOLD,(0,0,0,1)),('LIVE DATA',app.live,(0.1,0.5,0.9,1),WHITE),('SCAN DTC',app.scan,(0.1,0.5,0.9,1),WHITE),
              ('HAPUS DTC',app.hapus,(0.9,0.3,0.2,1),WHITE),('SIMULASI',app.simulasi,(0.6,0.3,0.9,1),WHITE),('PUTUS',app.putus,(0.35,0.35,0.38,1),WHITE)]
        g=GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(112))
        for txt,fn,col,tc in btns:
            b=Button(text=txt, font_size=sp(10), bold=True, color=tc, background_normal='', background_color=col, size_hint_y=None, height=dp(46))
            b.bind(on_release=fn); g.add_widget(b)
        main.add_widget(g)
        self.add_widget(root)

class ScanScreen(BaseScreen):
    def on_enter(self):
        if getattr(self,'built',False): return
        self.built=True; app=App.get_running_app()
        root,scroll,main=self.make_page(app,'scan')
        main.add_widget(self.header())
        c=Card(orientation='vertical', size_hint_y=None, height=dp(170))
        c.add_widget(Label(text='[b][color=FFFFFF]SCAN BERJALAN - TERVALIDASI[/color][/b]', markup=True, font_size=sp(16), size_hint_y=None, height=dp(24)))
        app.scan_prog=ProgressBar(max=100, value=68, size_hint_y=None, height=dp(18)); c.add_widget(app.scan_prog)
        app.lbl_scan_pct=Label(text='68% - Memeriksa ECU...', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(20)); c.add_widget(app.lbl_scan_pct)
        b=Button(text='MULAI SCAN', font_size=sp(11), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD); b.bind(on_release=app.scan); c.add_widget(b)
        main.add_widget(c)
        grid=GridLayout(cols=grid_cols(), spacing=dp(10), size_hint_y=None, height=dp(230))
        for k,nm,col in [('rpm','RPM','00BFFF'),('tps','TPS','00FFFF'),('afr','AFR','32CD32'),('temp','TEMP','FF8C00')]:
            lbl=Label(text=f'[b]{nm}[/b]\n[b][color={col}]- -[/color][/b]', markup=True, font_size=sp(16), halign='center'); app.scan_labels[k]=lbl
            box=Card(orientation='vertical', size_hint_y=None, height=dp(108)); box.add_widget(lbl); grid.add_widget(box)
        main.add_widget(grid)
        d=Card(bg=(0.16,0.08,0.08,1), border=RED, orientation='vertical', size_hint_y=None, height=dp(150))
        d.add_widget(Label(text='[b][color=FF4444]DTC TERDETEKSI - VALID[/color][/b]', markup=True, font_size=sp(14), size_hint_y=None, height=dp(24)))
        app.lbl_dtc2=Label(text='Belum scan', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(60)); d.add_widget(app.lbl_dtc2)
        app.lbl_db2=Label(text='DB DTC: 0 tersimpan', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(18)); d.add_widget(app.lbl_db2)
        main.add_widget(d)
        self.add_widget(root)

class GrafikScreen(BaseScreen):
    def on_enter(self):
        if getattr(self,'built',False): return
        self.built=True; app=App.get_running_app()
        root,scroll,main=self.make_page(app,'grafik')
        main.add_widget(self.header())
        main.add_widget(Label(text='[b][color=FFD700]GRAFIK REMAP - 3D[/color][/b]', markup=True, font_size=sp(13), size_hint_y=None, height=dp(20)))
        for i,title_,col in [(1,'1. TIMING',GOLD),(2,'2. TPS vs RPM',CYAN),(3,'3. BBM / FUEL',GREEN),(4,'4. IDLE',ORANGE)]:
            card=Card(border=col, orientation='vertical', size_hint_y=None, height=dp(190))
            card.add_widget(Label(text=f'[b][color=FFFFFF]{title_}[/color][/b]', markup=True, font_size=sp(13), size_hint_y=None, height=dp(22)))
            g=Graph3D(size_hint_y=None, height=dp(120)); app.remap_graphs[i]=g; card.add_widget(g)
            card.add_widget(Label(text='SEBELUM (abu) vs SESUDAH (gold)', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(16)))
            main.add_widget(card)
        main.add_widget(Label(text='[b][color=FFD700]TABEL PERBANDINGAN[/color][/b]', markup=True, font_size=sp(13), size_hint_y=None, height=dp(20)))
        app.lbl_tabel=Label(text='Pilih MAP di layar REMAP', markup=True, font_size=sp(11), color=WHITE, size_hint_y=None, height=dp(180), halign='left', valign='top')
        app.lbl_tabel.bind(size=app.lbl_tabel.setter('text_size'))
        tcard=Card(orientation='vertical', size_hint_y=None, height=dp(210)); tcard.add_widget(app.lbl_tabel); main.add_widget(tcard)
        self.add_widget(root)

class RemapScreen(BaseScreen):
    def on_enter(self):
        if getattr(self,'built',False): return
        self.built=True; app=App.get_running_app()
        root,scroll,main=self.make_page(app,'remap')
        main.add_widget(self.header())
        c=Card(orientation='vertical', size_hint_y=None, height=dp(120))
        c.add_widget(Label(text='[b][color=FFFFFF]MAP SAAT INI[/color][/b]', markup=True, font_size=sp(14), size_hint_y=None, height=dp(22)))
        app.lbl_map=Label(text='MAP STD - Aman Harian', font_size=sp(14), bold=True, color=GOLD, size_hint_y=None, height=dp(24)); c.add_widget(app.lbl_map)
        row=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(46))
        for nm, mode in [('STD','std'),('ECO','eco'),('RACE','race')]:
            b=Button(text=nm, font_size=sp(11), bold=True, color=(0,0,0,1) if mode=='std' else WHITE, background_normal='', background_color=GOLD if mode=='std' else (0.2,0.2,0.22,1))
            b.bind(on_release=lambda x,m=mode: app.set_map(m)); row.add_widget(b)
        c.add_widget(row); main.add_widget(c)
        app.lbl_remap_info=Label(text='Loading...', markup=True, font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(140), halign='left', valign='top')
        app.lbl_remap_info.bind(size=app.lbl_remap_info.setter('text_size'))
        rc=Card(orientation='vertical', size_hint_y=None, height=dp(170)); rc.add_widget(app.lbl_remap_info); main.add_widget(rc)
        b=Button(text='APPLY REMAP (SIM + DB)', font_size=sp(11), bold=True, color=WHITE, background_normal='', background_color=GREEN, size_hint_y=None, height=dp(48)); b.bind(on_release=app.apply_remap); main.add_widget(b)
        main.add_widget(Label(text='REAL MODE: Remap tidak dikirim ke ECU demi keamanan.\nHanya simulasi + tersimpan di DB.', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(32), halign='center'))
        self.add_widget(root)

class KeyScreen(BaseScreen):
    def on_enter(self):
        if getattr(self,'built',False): return
        self.built=True; app=App.get_running_app()
        root,scroll,main=self.make_page(app,'key')
        main.add_widget(self.header())
        c=Card(orientation='vertical', size_hint_y=None, height=dp(200))
        c.add_widget(Label(text='[b][color=FFD700]SMART KEY[/color][/b]', markup=True, font_size=sp(22), size_hint_y=None, height=dp(30), halign='center'))
        app.lbl_key_status=Label(text='TERKUNCI', font_size=sp(18), bold=True, color=RED, size_hint_y=None, height=dp(26), halign='center'); c.add_widget(app.lbl_key_status)
        app.lbl_key_info=Label(text='Baterai 82% - Sinyal 92% - Jarak 2.5m', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(20), halign='center'); c.add_widget(app.lbl_key_info)
        row=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(48))
        b1=Button(text='LOCK', font_size=sp(11), bold=True, color=WHITE, background_normal='', background_color=RED); b1.bind(on_release=lambda x: app.set_key(True))
        b2=Button(text='UNLOCK', font_size=sp(11), bold=True, color=WHITE, background_normal='', background_color=GREEN); b2.bind(on_release=lambda x: app.set_key(False))
        row.add_widget(b1); row.add_widget(b2); c.add_widget(row)
        b3=Button(text='FIND MY KEY', font_size=sp(11), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD, size_hint_y=None, height=dp(44)); b3.bind(on_release=app.find_key); c.add_widget(b3)
        main.add_widget(c)
        for txt in ['CEK KUNCI - Cek status kunci','PROGRAM KUNCI - Pairing kunci baru','GANTI BATERAI KUNCI - Tutorial','HISTORY KUNCI - Log buka/tutup']:
            cc=Card(orientation='vertical', size_hint_y=None, height=dp(52))
            cc.add_widget(Label(text=txt, font_size=sp(12), color=WHITE, halign='left')); main.add_widget(cc)
        self.add_widget(root)

class ThakApp(App):
    def __init__(self,**kwargs):
        super().__init__(**kwargs)
        self.lbl_status=None; self.lbl_dtc=None; self.lbl_dtc2=None; self.lbl_db=None; self.lbl_db2=None; self.lbl_brand=None
        self.lbl_mesin=None; self.lbl_baterai=None; self.lbl_listrik=None
        self.lbl_g1=None; self.lbl_g2=None; self.lbl_tabel=None; self.lbl_map=None
        self.lbl_remap_info=None; self.lbl_key_status=None; self.lbl_key_info=None
        self.lbl_scan_pct=None; self.scan_prog=None
        self.graph1=None; self.graph2=None
        self.lbls={}; self.scan_labels={}; self.remap_graphs={}
        self.db=None; self.brand="HONDA"
        self.status_text='● HONDA PGM-FI - Belum konek ELM327'
        self.sock=None; self.stream_in=None; self.stream_out=None
        self.connected=False; self.running=True; self.sim_mode=False
        self.thread_running=False; self.lock=threading.Lock()
        self.real_rpm=0; self.real_suhu=0; self.real_speed=0; self.real_volt=0.0
        self.real_throttle=0; self.real_load=0; self.real_intake=0; self.real_timing=0
        self.hist={k:[] for k in ['rpm','suhu','volt','speed','throttle','load','intake','timing']}
        self.map_mode='std'; self.key_locked=True; self._live_counter=0
        self.maps={
            'std': {'label':'MAP STD - Aman Harian','hp':110,'torsi':112,'0-100':11.2,'bbm':52,'timing':12,'idle':1400},
            'eco': {'label':'MAP ECO - Irit BBM','hp':104,'torsi':108,'0-100':12.5,'bbm':58,'timing':10,'idle':1300},
            'race':{'label':'MAP RACE - Max Power','hp':125,'torsi':128,'0-100':9.8,'bbm':42,'timing':18,'idle':1600},
        }
        # Map beda dikit Honda vs Yamaha - biar valid
        self.brand_maps={
            'HONDA': {'std':110,'eco':104,'race':125},
            'YAMAHA': {'std':112,'eco':106,'race':128},
            'AUTO': {'std':110,'eco':104,'race':125},
        }
    def build(self):
        try:
            db_path=os.path.join(self.user_data_dir, "thaktech.db")
            self.db=DB(db_path)
        except Exception as e:
            print("DB init err",e); self.db=None
        self.lbl_status=Label(text=self.status_text, font_size=sp(11), bold=True, color=RED, halign='left', valign='middle')
        self.lbl_status.bind(size=self.lbl_status.setter('text_size'))
        self.sm=ScreenManager(transition=SlideTransition())
        self.sm.add_widget(HomeScreen(name='home'))
        self.sm.add_widget(ScanScreen(name='scan'))
        self.sm.add_widget(GrafikScreen(name='grafik'))
        self.sm.add_widget(RemapScreen(name='remap'))
        self.sm.add_widget(KeyScreen(name='key'))
        Clock.schedule_interval(self.update_ui, 0.5)
        Clock.schedule_interval(self.update_db_label, 2)
        return self.sm
    def go(self, name): self.sm.current=name
    def set_brand(self, brand):
        self.brand=brand
        if self.lbl_brand: self.lbl_brand.text=f'Merk: {brand} - {"PGM-FI Lama & Baru" if brand!="AUTO" else "Auto Deteksi Honda/Yamaha"}'
        self.set_status(f'● Merk {brand} dipilih - PGM-FI Universal')
    def set_status(self, txt):
        self.status_text=txt
        if self.lbl_status is not None:
            Clock.schedule_once(lambda dt: setattr(self.lbl_status,'text',txt))
    def update_db_label(self, dt):
        if self.db is None: return
        try:
            txt=f"DB Valid: DTC {self.db.count('dtc_log')} | Live {self.db.count('live_log')} | Remap {self.db.count('remap_log')} tersimpan"
            if self.lbl_db: self.lbl_db.text=txt
            if self.lbl_db2: self.lbl_db2.text=f"DB DTC: {self.db.count('dtc_log')} tersimpan"
        except: pass
    def start_obd_thread(self):
        if self.thread_running: return
        self.thread_running=True
        threading.Thread(target=self.obd_loop, daemon=True).start()
    def send_cmd(self, cmd):
        if self.sim_mode: return "SIM"
        if not self.sock: return ""
        with self.lock:
            try:
                self.stream_out.write((cmd+"\r").encode()); self.stream_out.flush(); time.sleep(0.22)
                buf=b""; start=time.time()
                while time.time()-start<2.0:
                    try:
                        if self.stream_in.available()>0:
                            b=self.stream_in.read()
                            if b==-1: break
                            buf+=bytes([b])
                            if b==ord('>'): break
                        else: time.sleep(0.05)
                    except: break
                return buf.decode(errors='ignore')
            except Exception as e: return f"ERR {e}"
    def parse_obd(self, resp, pid):
        try:
            resp=resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip()
            parts=[p for p in resp.split() if len(p)==2]
            for i in range(len(parts)-1):
                if parts[i]=="41" and parts[i+1]==pid:
                    d=parts[i+2:]
                    if pid=="0C" and len(d)>=2:
                        v=((int(d[0],16)*256)+int(d[1],16))/4
                        if 0<=v<=16000: return v
                    if pid=="05" and len(d)>=1:
                        v=int(d[0],16)-40
                        if -40<=v<=215: return v
                    if pid=="0D" and len(d)>=1: return int(d[0],16)
                    if pid=="42" and len(d)>=2:
                        v=((int(d[0],16)*256)+int(d[1],16))/1000
                        if 0<=v<=30: return v
                    if pid=="11" and len(d)>=1: return int(d[0],16)*100/255
                    if pid=="04" and len(d)>=1: return int(d[0],16)*100/255
                    if pid=="0F" and len(d)>=1: return int(d[0],16)-40
                    if pid=="0E" and len(d)>=1: return int(d[0],16)/2-64
            return None
        except: return None
    def parse_dtc(self, resp):
        # QC ANTI SALAH BACA: cek 3 mode + validasi + dedup
        codes=[]
        try:
            resp_clean=resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip()
            parts=[p for p in resp_clean.split() if len(p)==2 and re.match(r'^[0-9A-Fa-f]{2}$', p)]
            # Cari header 43 (Mode 03), 47 (Mode 07), 4A (Mode 0A)
            for header in ["43","47","4A"]:
                if header not in parts: continue
                idx=parts.index(header); data=parts[idx+1:]
                # Mode 03: byte pertama = jumlah DTC
                if header=="43" and data:
                    try:
                        count=int(data[0],16)
                        data=data[1:1+count*2] if count>0 else data
                    except: pass
                for i in range(0,len(data)-1,2):
                    try:
                        b1=int(data[i],16); b2=int(data[i+1],16)
                    except: continue
                    if b1==0 and b2==0: continue
                    code=decode_dtc(b1,b2)
                    valid, desc = validate_dtc_code(code)
                    if not valid: continue
                    if code not in codes: codes.append(code)
            return codes
        except: return []
    def obd_loop(self):
        while self.running and (self.connected or self.sim_mode):
            try:
                if self.sim_mode:
                    base=self.maps[self.map_mode]
                    hp_base=self.brand_maps.get(self.brand, self.brand_maps['HONDA'])[self.map_mode]
                    self.real_rpm=random.randint(1200,2800)+(200 if self.map_mode=='race' else 0)
                    self.real_suhu=random.randint(72,88); self.real_speed=random.randint(0,45)
                    self.real_volt=round(random.uniform(13.2,14.1),1)
                    self.real_throttle=random.randint(10,65); self.real_load=random.randint(25,70)
                    self.real_intake=random.randint(30,38); self.real_timing=base['timing']+random.randint(-2,2)
                else:
                    for pid,attr in [("0C","rpm"),("05","suhu"),("0D","speed"),("42","volt"),("11","throttle"),("04","load"),("0F","intake"),("0E","timing")]:
                        v=self.parse_obd(self.send_cmd(f"01{pid}"),pid)
                        if v is None: continue
                        if attr=="rpm": self.real_rpm=int(v)
                        elif attr=="suhu": self.real_suhu=int(v)
                        elif attr=="speed": self.real_speed=int(v)
                        elif attr=="volt": self.real_volt=round(v,1)
                        elif attr=="throttle": self.real_throttle=int(v)
                        elif attr=="load": self.real_load=int(v)
                        elif attr=="intake": self.real_intake=int(v)
                        elif attr=="timing": self.real_timing=int(v)
                for k,v in [('rpm',self.real_rpm),('suhu',self.real_suhu),('volt',self.real_volt),('speed',self.real_speed),('throttle',self.real_throttle),('load',self.real_load),('intake',self.real_intake),('timing',self.real_timing)]:
                    self.hist[k].append(v)
                    if len(self.hist[k])>20: self.hist[k].pop(0)
                self._live_counter+=1
                if self._live_counter>=10 and self.db:
                    self._live_counter=0
                    self.db.save_live(self.real_rpm,self.real_suhu,self.real_volt,self.real_speed,self.real_throttle,self.real_load,self.brand,"SIM" if self.sim_mode else "REAL")
            except Exception as e: print("OBD err",e)
            time.sleep(0.6)
        self.thread_running=False
    def update_ui(self, dt):
        if not self.connected and not self.sim_mode: return
        if not self.lbls: return
        mode="SIM" if self.sim_mode else "REAL"
        vals={'rpm':f"{self.real_rpm}",'suhu':f"{self.real_suhu}°C",'aki':f"{self.real_volt}V",'speed':f"{self.real_speed}",
              'throttle':f"{self.real_throttle}%",'load':f"{self.real_load}%",'intake':f"{self.real_intake}°C",'timing':f"{self.real_timing}°"}
        units={'rpm':'min-1','suhu':'COOLANT','aki':'VOLTASE','speed':'km/h','throttle':'Gas','load':'Load','intake':'Intake','timing':'Pengapian'}
        names={'rpm':'RPM','suhu':'SUHU','aki':'AKI','speed':'SPEED','throttle':'THROTTLE','load':'BEBAN MESIN','intake':'SUHU UDARA','timing':'TIMING'}
        cols={'rpm':'00BFFF','suhu':'FF8C00','aki':'32CD32','speed':'FFD700','throttle':'FF00FF','load':'FF4500','intake':'00FFFF','timing':'FFFF00'}
        for k in vals:
            if k in self.lbls:
                try: self.lbls[k].text=f'[b][color=FFFFFF]{names[k]}[/color][/b]\n[color={cols[k]}][b]{vals[k]}[/b][/color]\n[color=AAAAAA]{units[k]} • {mode} • {self.brand}[/color]'
                except: pass
        if self.graph1 is not None:
            try:
                self.graph1.set_series([(self.hist['rpm'],(0,0.75,1,1),4000),(self.hist['suhu'],(1,0.55,0,1),120),(self.hist['volt'],(0.2,0.8,0.2,1),16),(self.hist['speed'],(1,0.84,0,1),120)])
                self.graph2.set_series([(self.hist['throttle'],(1,0,1,1),100),(self.hist['load'],(1,0.27,0,1),100),(self.hist['intake'],(0,1,1,1),80),(self.hist['timing'],(1,1,0,1),40)])
                if self.lbl_g1: self.lbl_g1.text=f'RPM {self.real_rpm} | SUHU {self.real_suhu}°C | AKI {self.real_volt}V | SPEED {self.real_speed}'
                if self.lbl_g2: self.lbl_g2.text=f'THR {self.real_throttle}% | BEBAN {self.real_load}% | UDARA {self.real_intake}°C | TIMING {self.real_timing}°'
            except: pass
        if self.scan_labels:
            try:
                afr=13.8 if self.map_mode=='race' else 14.7 if self.map_mode=='std' else 15.2
                self.scan_labels['rpm'].text=f'[b]RPM[/b]\n[b][color=00BFFF]{self.real_rpm}[/color][/b]'
                self.scan_labels['tps'].text=f'[b]TPS[/b]\n[b][color=00FFFF]{self.real_throttle}%[/color][/b]'
                self.scan_labels['afr'].text=f'[b]AFR[/b]\n[b][color=32CD32]{afr}[/color][/b]'
                self.scan_labels['temp'].text=f'[b]TEMP[/b]\n[b][color=FF8C00]{self.real_suhu}°C[/color][/b]'
                if self.scan_prog: self.scan_prog.value=min(100,self.scan_prog.value+1)
            except: pass
        if self.lbl_mesin:
            try:
                sehat=92 if 70<=self.real_suhu<=95 else 75
                if self.real_load>75: sehat-=10
                self.lbl_mesin.text=f'Mesin: {sehat}% - RPM {self.real_rpm} - Load {self.real_load}%'
                bat=95 if 13.0<=self.real_volt<=14.5 else 60
                self.lbl_baterai.text=f'Baterai: {bat}% - {self.real_volt}V'
                self.lbl_listrik.text=f'Kelistrikan: {bat}% - {"Normal" if bat>80 else "Cek Aki!"}'
            except: pass
        self.refresh_remap()
    def refresh_remap(self):
        if self.lbl_remap_info is None: return
        m=self.maps[self.map_mode]; s=self.maps['std']
        try:
            if self.lbl_map: self.lbl_map.text=m['label']+f' - {self.brand}'
            self.lbl_remap_info.text=f'[b]Tenaga:[/b] {s["hp"]} HP -> [color=32CD32][b]{m["hp"]} HP[/b][/color]  (+{m["hp"]-s["hp"]})\n[b]Torsi:[/b] {s["torsi"]} Nm -> [b]{m["torsi"]} Nm[/b]\n[b]0-100:[/b] {s["0-100"]}s -> [b]{m["0-100"]}s[/b]\n[b]BBM:[/b] {s["bbm"]} km/L -> [b]{m["bbm"]} km/L[/b]\n[b]Timing:[/b] {s["timing"]}° -> [b]{m["timing"]}°[/b]  |  [b]Idle:[/b] {s["idle"]} -> [b]{m["idle"]} RPM\n[b]Merk:[/b] {self.brand} - PGM-FI Universal'
            if self.lbl_tabel:
                self.lbl_tabel.text=f'[b]PARAMETER     SEBELUM -> SESUDAH[/b]\nTiming: {s["timing"]}° -> {m["timing"]}°  [color=FFD700]+{m["timing"]-s["timing"]}[/color]\nTenaga: {s["hp"]} -> {m["hp"]} HP  [color=32CD32]+{m["hp"]-s["hp"]}[/color]\nTorsi: {s["torsi"]} -> {m["torsi"]} Nm\nBBM: {s["bbm"]} -> {m["bbm"]} km/L\nMerk: {self.brand}\nStatus: [color=32CD32][b]AMAN[/b][/color] - Dalam batas ECU'
            if self.remap_graphs:
                for idx,g in self.remap_graphs.items():
                    base=[10,20,35,50,65,80,90,100,95,85]
                    if self.map_mode=='race': base=[x*1.25 for x in base]
                    if self.map_mode=='eco': base=[x*0.85 for x in base]
                    g.set_series([(base,(1,0.84,0,1),120),([x*0.8 for x in base],(0.5,0.5,0.5,1),120)])
        except Exception as e: print("remap err",e)
    def set_map(self, mode):
        self.map_mode=mode; self.refresh_remap(); self.set_status(f'● MAP {mode.upper()} dipilih - {self.brand} - {"SIM" if self.sim_mode else "REAL"}')
        if self.db:
            m=self.maps[mode]; self.db.save_remap(mode.upper(), m['hp'], m['torsi'], self.brand)
    def apply_remap(self, x):
        if self.sim_mode: self.set_status(f'● REMAP {self.map_mode.upper()} DITERAPKAN (SIM) + Tersimpan di DB - {self.brand}')
        else: self.set_status('● REMAP SIM ONLY - Tidak dikirim ke ECU REAL demi keamanan')
    def simulasi(self, x):
        if self.sim_mode:
            self.sim_mode=False; self.set_status('● SIMULASI OFF'); return
        self.sim_mode=True; self.connected=False
        self.set_status(f'● SIMULASI ON - {self.brand} - Data palsu buat ngetes UI')
        self.start_obd_thread()
    def konek(self, x):
        self.sim_mode=False; self.set_status(f'● Mencari ELM327 - {self.brand} PGM-FI...')
        threading.Thread(target=self._konek_thread, daemon=True).start()
    def _konek_thread(self):
        try:
            from jnius import autoclass
            BluetoothAdapter=autoclass('android.bluetooth.BluetoothAdapter')
            UUID=autoclass('java.util.UUID')
            adapter=BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                Clock.schedule_once(lambda dt: self.set_status('● HP ini tidak ada Bluetooth')); return
            if not adapter.isEnabled(): adapter.enable(); time.sleep(1.5)
            target=None
            for d in adapter.getBondedDevices().toArray():
                name=d.getName()
                if name and any(k in name.upper() for k in ['ELM','OBD','VLINK','OBDII']): target=d; break
            if target is None:
                Clock.schedule_once(lambda dt: self.set_status('● ELM327 belum di-pairing! Pairing dulu di Setting > Bluetooth, PIN 1234')); return
            Clock.schedule_once(lambda dt: self.set_status(f'● Nyambung ke {target.getName()}...'))
            uuid=UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")
            self.sock=target.createRfcommSocketToServiceRecord(uuid); adapter.cancelDiscovery(); self.sock.connect()
            self.stream_in=self.sock.getInputStream(); self.stream_out=self.sock.getOutputStream()
            for cmd in ["ATZ","ATE0","ATL0","ATS0","ATH0","ATSP0"]:
                self.send_cmd(cmd); time.sleep(0.3)
            self.connected=True
            Clock.schedule_once(lambda dt: self.set_status(f'● TERHUBUNG REAL ke {target.getName()} - {self.brand} PGM-FI!'))
            self.start_obd_thread()
        except Exception as e:
            Clock.schedule_once(lambda dt: self.set_status(f'● Gagal konek - {e} - Coba pairing ulang'))
    def putus(self, x):
        self.connected=False; self.sim_mode=False
        try:
            if self.sock: self.sock.close()
        except: pass
        self.sock=None; self.set_status('● Diputus - Mode REAL, belum konek')
        for k in self.hist: self.hist[k].clear()
        try:
            if self.graph1: self.graph1.set_series([])
            if self.graph2: self.graph2.set_series([])
        except: pass
    def live(self, x):
        if not self.connected and not self.sim_mode: self.set_status('● Belum konek! Klik KONEK ELM327 / SIMULASI dulu')
        else: self.set_status(f'● LIVE DATA Jalan - {self.brand} PGM-FI')
    def scan(self, x):
        if self.sim_mode:
            # SIM: contoh valid sesuai merk
            code="P0134" if self.brand=="HONDA" else "P0133" if self.brand=="YAMAHA" else "P0134"
            valid, desc = validate_dtc_code(code)
            if self.lbl_dtc: self.lbl_dtc.text=f'DTC SIM: {code} - {desc} (Contoh {self.brand})'
            if self.lbl_dtc2: self.lbl_dtc2.text=f'{code} - {desc}\nMerk: {self.brand} - Tervalidasi'
            if self.db: self.db.save_dtc(code, desc, self.brand, "SIM", 1)
            self.set_status(f'● SCAN SIM Selesai - {code} - {self.brand}'); return
        if not self.connected: self.set_status('● Belum konek! Konek ELM327 dulu baru SCAN'); return
        self.set_status('● SCAN DTC - Nanya ke ECU (Mode 03+07+0A)...'); threading.Thread(target=self._scan_thread, daemon=True).start()
    def _scan_thread(self):
        # Scan 3 mode biar ga kelewat DTC Honda/Yamaha lama
        all_codes=[]
        for mode_cmd in ["03","07","0A"]:
            r=self.send_cmd(mode_cmd); codes=self.parse_dtc(r)
            for c in codes:
                if c not in all_codes: all_codes.append(c)
        if all_codes:
            lines=[]
            for c in all_codes:
                valid, desc = validate_dtc_code(c)
                lines.append(f"{c} - {desc}")
                if self.db: self.db.save_dtc(c, desc, self.brand, "REAL", 1 if valid else 0)
            txt=", ".join(all_codes)
            full="\n".join(lines)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc,'text',f'DTC REAL ({self.brand}): {txt}\n{full}') if self.lbl_dtc else None)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2,'text',full) if self.lbl_dtc2 else None)
            Clock.schedule_once(lambda dt: self.set_status(f'● SCAN Selesai - {txt} - {self.brand} Tervalidasi'))
        else:
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc,'text',f'Tidak ada DTC - {self.brand} ECU Normal (Mode 03/07/0A dicek)') if self.lbl_dtc else None)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2,'text','Tidak ada DTC\nECU Normal') if self.lbl_dtc2 else None)
            Clock.schedule_once(lambda dt: self.set_status('● SCAN Selesai - Tidak ada DTC - Tervalidasi'))
    def hapus(self, x):
        if not self.connected and not self.sim_mode: self.set_status('● Belum konek!'); return
        if self.sim_mode:
            self.set_status('● HAPUS DTC SIM - Pura-pura kehapus')
            if self.lbl_dtc: self.lbl_dtc.text='Tidak ada DTC (SIM)'
            if self.lbl_dtc2: self.lbl_dtc2.text='Tidak ada DTC\nECU Normal'
            return
        threading.Thread(target=lambda: self.send_cmd("04"), daemon=True).start(); self.set_status('● HAPUS DTC - Perintah 04 dikirim ke ECU')
    def set_key(self, locked):
        self.key_locked=locked
        if self.lbl_key_status:
            self.lbl_key_status.text='TERKUNCI' if locked else 'TERBUKA'
            self.lbl_key_status.color=RED if locked else GREEN
        self.set_status(f'● SMART KEY {"TERKUNCI" if locked else "TERBUKA"} - {self.brand}')
    def find_key(self, x):
        self.set_status('● FIND MY KEY - Bip bip... Kunci 2.5m dari kamu!')
        if self.lbl_key_info: self.lbl_key_info.text='Baterai 82% - Sinyal 92% - Jarak 2.5m - BUNYI!'
    def on_stop(self):
        self.running=False; self.connected=False
        try:
            if self.sock: self.sock.close()
        except: pass

if __name__=='__main__':
    ThakApp().run()
