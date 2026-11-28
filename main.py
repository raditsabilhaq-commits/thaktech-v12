from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.widget import Widget
from kivy.uix.progressbar import ProgressBar
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.core.window import Window
import threading, time, random, sqlite3, os, re

def is_tablet(): return Window.width >= dp(600)
def grid_cols(): return 3 if is_tablet() else 2
def card_h(b=120): return dp(b*0.9) if Window.width < dp(360) else dp(b)
CARD=(0.10,0.10,0.11,0.92); GOLD=(1,0.84,0,1); GOLD2=(0.95,0.80,0.35,1); GOLD_D=(0.75,0.58,0.12,1)
WHITE=(1,1,1,1); GREY=(0.65,0.65,0.68,1); DARKGREY=(0.35,0.35,0.38,1)
RED=(1,0.25,0.25,1); GREEN=(0.20,0.90,0.40,1); CYAN=(0,0.75,1,1); BLUE=(0.15,0.45,0.95,1); YELLOW=(1,0.85,0.20,1)

DTC_DB = {
    "P0105":"MAP Sensor - Tekanan Manifold","P0107":"MAP Sensor - Tegangan Rendah","P0110":"IAT Sensor - Suhu Udara Masuk","P0113":"IAT Sensor - Tegangan Tinggi",
    "P0115":"ECT Sensor - Suhu Coolant","P0120":"TPS Sensor - Throttle Position","P0122":"TPS Sensor - Tegangan Rendah","P0123":"TPS Sensor - Tegangan Tinggi",
    "P0130":"O2 Sensor - Rangkaian","P0131":"O2 Sensor - Tegangan Rendah","P0132":"O2 Sensor - Tegangan Tinggi","P0134":"O2 Sensor Circuit - No Activity (Bank 1)",
    "P0141":"O2 Heater - Pemanas","P0171":"Sistem Terlalu Kurus (Lean)","P0172":"Sistem Terlalu Gemuk (Rich)","P0200":"Injector - Rangkaian","P0201":"Injector 1 - Rangkaian",
    "P0217":"Mesin Overheat","P0230":"Fuel Pump - Pompa Bensin","P0300":"Misfire Acak","P0301":"Misfire Silinder 1","P0325":"Knock Sensor",
    "P0335":"CKP Sensor - Crank Position","P0340":"CMP Sensor - Cam Position","P0351":"Ignition Coil 1","P0480":"Kipas Radiator",
    "P0500":"Vehicle Speed Sensor","P0505":"IACV / Idle Control","P0507":"Idle RPM Terlalu Tinggi","P0522":"Oil Pressure - Rendah",
    "P0562":"Tegangan Aki Rendah (<11V)","P0563":"Tegangan Aki Tinggi (>16V)","P0601":"ECU - Memory Internal","P0606":"ECU - Processor","P0650":"Lampu MIL / Check Engine",
    "P0112":"[HONDA] IAT - Tegangan Rendah","P0117":"[HONDA] ECT - Tegangan Rendah","P0121":"[HONDA] TPS - Rentang Tidak Wajar","P0135":"[HONDA] O2 Heater - Putus",
    "P0339":"[HONDA] CKP - Sinyal Hilang","P0506":"[HONDA] Idle Rendah - IACV Kotor","P1151":"[HONDA] O2 - Lambat Respon",
    "H01":"[HONDA BLINK 1] MAP Sensor","H07":"[HONDA BLINK 7] ECT","H08":"[HONDA BLINK 8] TPS","H09":"[HONDA BLINK 9] IAT","H12":"[HONDA BLINK 12] Injector","H21":"[HONDA BLINK 21] O2 Sensor","H29":"[HONDA BLINK 29] IACV","H33":"[HONDA BLINK 33] ECU",
    "P0106":"[YAMAHA] MAP - Tekanan Tidak Wajar","P0111":"[YAMAHA] IAT - Rentang Tidak Wajar","P0124":"[YAMAHA] TPS - Terputus-putus","P0133":"[YAMAHA] O2 - Respon Lambat",
    "P0338":"[YAMAHA] CKP - Tegangan Tinggi","P0508":"[YAMAHA] IACV - Tegangan Rendah","P0604":"[YAMAHA] ECU - RAM","P1610":"[YAMAHA] Smart Key - Tidak Terdeteksi",
    "Y12":"[YAMAHA 12] CKP","Y15":"[YAMAHA 15] TPS","Y21":"[YAMAHA 21] Coolant Temp","Y24":"[YAMAHA 24] O2 Sensor","Y30":"[YAMAHA 30] Lean Angle","Y33":"[YAMAHA 33] Ignition Coil","Y39":"[YAMAHA 39] Injector","Y42":"[YAMAHA 42] Speed Sensor","Y43":"[YAMAHA 43] Fuel Pump / Aki","Y46":"[YAMAHA 46] Pengisian Aki","Y61":"[YAMAHA 61] IACV",
}
class DB:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.conn=sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS dtc_log(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, desc TEXT, brand TEXT, mode TEXT, valid INT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS live_log(id INTEGER PRIMARY KEY AUTOINCREMENT, rpm INT, suhu INT, volt REAL, speed INT, throttle INT, load INT, brand TEXT, mode TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS remap_log(id INTEGER PRIMARY KEY AUTOINCREMENT, map TEXT, hp INT, torsi INT, brand TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.commit()
    def save_dtc(self, code, desc, brand, mode, valid=1):
        try: self.conn.execute("INSERT INTO dtc_log(code,desc,brand,mode,valid) VALUES(?,?,?,?,?)",(code,desc,brand,mode,valid)); self.conn.commit()
        except: pass
    def save_live(self, rpm,suhu,volt,speed,thr,load,brand,mode):
        try:
            self.conn.execute("INSERT INTO live_log(rpm,suhu,volt,speed,throttle,load,brand,mode) VALUES(?,?,?,?,?,?,?,?)",(rpm,suhu,volt,speed,thr,load,brand,mode)); self.conn.commit()
            self.conn.execute("DELETE FROM live_log WHERE id NOT IN (SELECT id FROM live_log ORDER BY id DESC LIMIT 500)"); self.conn.commit()
        except: pass
    def save_remap(self, m,hp,torsi,brand):
        try: self.conn.execute("INSERT INTO remap_log(map,hp,torsi,brand) VALUES(?,?,?,?)",(m,hp,torsi,brand)); self.conn.commit()
        except: pass
    def count(self,t):
        try: return self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        except: return 0
    def last_dtc(self, n=5):
        try: return self.conn.execute("SELECT code, desc, brand, ts FROM dtc_log ORDER BY id DESC LIMIT ?",(n,)).fetchall()
        except: return []
    def last_remap(self, n=5):
        try: return self.conn.execute("SELECT map, hp, torsi, brand, ts FROM remap_log ORDER BY id DESC LIMIT ?",(n,)).fetchall()
        except: return []
def decode_dtc(b1,b2):
    first=["P","C","B","U"][(b1>>6)&0x3]
    return f"{first}{(b1>>4)&0x3}{b1&0x0F}{b2:02X}"
def validate_dtc_code(code):
    if not code or code in ["P0000","PFFFF"]: return False, "Kode kosong / invalid"
    if not re.match(r'^[PCBU][0-9A-F]{4}$', code): return False, "Format salah"
    if code not in DTC_DB: return True, "Kode Generic - Periksa manual"
    return True, DTC_DB[code]
class GoldCard(BoxLayout):
    def __init__(self, bg=CARD, border=GOLD_D, **kwargs):
        super().__init__(**kwargs)
        self.padding=dp(14); self.spacing=dp(8)
        with self.canvas.before:
            Color(*bg); self.rect=RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            Color(*border); self.line=Line(rounded_rectangle=(self.x,self.y,self.width,self.height,dp(14)), width=1.0)
        self.bind(pos=self._up, size=self._up)
    def _up(self,*a):
        self.rect.pos=self.pos; self.rect.size=self.size
        self.line.rounded_rectangle=(self.x,self.y,self.width,self.height,dp(14))
class HealthBar(BoxLayout):
    def __init__(self, label, value_text, pct=0.85, **kwargs):
        super().__init__(orientation='vertical', size_hint_y=None, height=dp(36), spacing=dp(2), **kwargs)
        top=BoxLayout(size_hint_y=None, height=dp(16))
        top.add_widget(Label(text=label, font_size=sp(11), color=WHITE, halign='left'))
        self.lbl_val=Label(text=value_text, font_size=sp(11), color=GOLD, halign='right', bold=True)
        top.add_widget(self.lbl_val); self.add_widget(top)
        bar_bg=BoxLayout(size_hint_y=None, height=dp(7))
        with bar_bg.canvas.before:
            Color(0.25,0.25,0.28,1); RoundedRectangle(pos=bar_bg.pos, size=bar_bg.size, radius=[dp(4)])
        bar_bg.bind(pos=lambda *a: self._draw_bar(bar_bg)); self.bar_bg=bar_bg; self.pct=pct; self.add_widget(bar_bg)
    def _draw_bar(self, bg):
        bg.canvas.after.clear()
        with bg.canvas.after:
            Color(*GOLD); RoundedRectangle(pos=bg.pos, size=(bg.width*self.pct, bg.height), radius=[dp(4)])
    def set_val(self, txt, pct):
        self.lbl_val.text=txt; self.pct=max(0,min(1,pct)); self._draw_bar(self.bar_bg)
class ValueCard(BoxLayout):
    def __init__(self, title, value, **kwargs):
        super().__init__(orientation='vertical', size_hint_y=None, height=dp(78), padding=[dp(6),dp(8)], spacing=dp(2), **kwargs)
        with self.canvas.before:
            Color(*CARD); self.rect=RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
            Color(0.45,0.38,0.12,1); self.line=Line(rounded_rectangle=(self.x,self.y,self.width,self.height,dp(12)), width=0.9)
        self.bind(pos=self._up, size=self._up)
        self.add_widget(Label(text=title, font_size=sp(11), bold=True, color=GOLD, size_hint_y=None, height=dp(18), halign='center'))
        self.lbl=Label(text=value, font_size=sp(14), bold=True, color=WHITE, halign='center'); self.add_widget(self.lbl)
    def _up(self,*a):
        self.rect.pos=self.pos; self.rect.size=self.size
        self.line.rounded_rectangle=(self.x,self.y,self.width,self.height,dp(12))
class GraphGold(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.series=[]; self.bind(pos=self.draw, size=self.draw)
    def set_series(self,s): self.series=s; self.draw()
    def draw(self,*a):
        self.canvas.clear()
        if self.width<10 or self.height<10: return
        with self.canvas:
            Color(0.08,0.08,0.09,1); RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(0.15,0.65,0.25,0.55); RoundedRectangle(pos=(self.x, self.y), size=(self.width*0.45, self.height*0.55), radius=[dp(6)])
            Color(0.85,0.75,0.15,0.55); RoundedRectangle(pos=(self.x+self.width*0.35, self.y+self.height*0.25), size=(self.width*0.45, self.height*0.55), radius=[dp(6)])
            Color(0.85,0.20,0.15,0.55); RoundedRectangle(pos=(self.x+self.width*0.65, self.y+self.height*0.45), size=(self.width*0.35, self.height*0.45), radius=[dp(6)])
            for hist,color,maxv,dashed in self.series:
                if not hist or len(hist)<2: continue
                pts=[]
                for idx,v in enumerate(hist):
                    x=self.x+(self.width*idx/max(1,len(hist)-1)); y=self.y+dp(8)+(self.height-dp(16))*max(0,min(1,v/maxv)); pts.append((x,y))
                flat=[]
                for x,y in pts: flat.extend([x,y])
                if dashed:
                    for i in range(len(pts)-1):
                        x1,y1=pts[i]; x2,y2=pts[i+1]; mx,my=(x1+x2)/2,(y1+y2)/2
                        Color(0.70,0.70,0.75,1); Line(points=[x1,y1,mx,my], width=1.8)
                else:
                    Color(*color); Line(points=flat, width=2.6, joint='round', cap='round')
                    lx,ly=pts[-1]; Color(1,0.84,0,1); Ellipse(pos=(lx-dp(5),ly-dp(5)), size=(dp(10),dp(10)))
class BaseScreen(Screen):
    def top_bar(self, app):
        box=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(64), spacing=dp(2))
        row=BoxLayout(size_hint_y=None, height=dp(36))
        row.add_widget(Label(text='', size_hint_x=0.18))
        row.add_widget(Label(text='[b][color=FFD700]THAKTECH[/color][/b]', markup=True, font_size=sp(26), halign='center', bold=True))
        badge=Button(text='● LIVE', font_size=sp(10), bold=True, color=(0,0,0,1), background_normal='', background_color=GREEN, size_hint_x=None, width=dp(62), size_hint_y=None, height=dp(24))
        row.add_widget(badge); box.add_widget(row)
        box.add_widget(Label(text='ULTIMATE', font_size=sp(13), color=GOLD, halign='center', bold=True, size_hint_y=None, height=dp(16)))
        lbl=Label(text=app.status_text, font_size=sp(10), color=GREY, halign='center', size_hint_y=None, height=dp(14))
        app.status_labels[self.name]=lbl; box.add_widget(lbl); return box
    def nav(self, app, current):
        nav=BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(2), padding=[dp(4),dp(4)])
        with nav.canvas.before:
            Color(0.08,0.08,0.09,1); RoundedRectangle(pos=nav.pos, size=nav.size, radius=[dp(16)])
        icons={'home':'🏠','scan':'🔍','grafik':'📊','remap':'⚙️','profil':'👤'}
        labels={'home':'HOME','scan':'SCAN','grafik':'GRAFIK','remap':'REMAP','profil':'PROFIL'}
        for scr in ['home','scan','grafik','remap','profil']:
            is_cur=(current==scr)
            b=Button(text=f"{icons[scr]}\n{labels[scr]}", font_size=sp(10), bold=True, color=GOLD if is_cur else GREY, background_normal='', background_color=(0.25,0.20,0.05,1) if is_cur else (0.12,0.12,0.13,1))
            b.bind(on_release=lambda x, s=scr: app.go_safe(s)); nav.add_widget(b)
        return nav
    def make_page(self, app, current):
        root=BoxLayout(orientation='vertical', padding=[dp(14),dp(10)], spacing=dp(10))
        root.add_widget(self.top_bar(app))
        scroll=ScrollView(); main=BoxLayout(orientation='vertical', spacing=dp(12), size_hint_y=None, padding=[dp(2),dp(2)])
        main.bind(minimum_height=main.setter('height')); root.add_widget(scroll); scroll.add_widget(main); root.add_widget(self.nav(app, current))
        return root, scroll, main
    def build_ui(self, app): pass
    def gold_btn(self, text, sub, fn, bg=GOLD2, tc=(0,0,0,1), h=dp(56)):
        b=Button(text=f'[b]{text}[/b]\n[size=11]{sub}[/size]', markup=True, font_size=sp(15), bold=True, color=tc, background_normal='', background_color=bg, size_hint_y=None, height=h)
        b.bind(on_release=fn); return b
    def blue_btn(self, text, fn):
        b=Button(text=text, font_size=sp(13), bold=True, color=WHITE, background_normal='', background_color=BLUE, size_hint_y=None, height=dp(48))
        b.bind(on_release=fn); return b
class HomeScreen(BaseScreen):
    def build_ui(self, app):
        root,scroll,main=self.make_page(app,'home')
        c=GoldCard(orientation='vertical', size_hint_y=None, height=dp(78))
        top=BoxLayout(size_hint_y=None, height=dp(24))
        top.add_widget(Label(text='[b][color=FFD700]HASIL SCAN HONDA[/color][/b]', markup=True, font_size=sp(14), halign='left'))
        top.add_widget(Label(text='[b][color=FFFFFF]✓ SEHAT[/color][/b]', markup=True, font_size=sp(11), halign='right', size_hint_x=None, width=dp(70)))
        c.add_widget(top)
        app.lbl_dtc=Label(text='Terhubung • Honda Civic 2021 • ECUID: HON-ECU-21A3', font_size=sp(11), color=GREY, halign='left', size_hint_y=None, height=dp(18)); c.add_widget(app.lbl_dtc); main.add_widget(c)
        k=GoldCard(orientation='vertical', size_hint_y=None, height=dp(148))
        k.add_widget(Label(text='[b][color=FFD700]KESEHATAN MESIN[/color][/b]', markup=True, font_size=sp(13), halign='left', size_hint_y=None, height=dp(20)))
        app.bar_aki=HealthBar('Baterai / Voltase','12.6V • Normal',0.85); k.add_widget(app.bar_aki)
        app.bar_suhu=HealthBar('Suhu Mesin','86°C • Optimal',0.80); k.add_widget(app.bar_suhu)
        app.bar_rpm=HealthBar('Throttle / RPM','820 RPM • Idle',0.45); k.add_widget(app.bar_rpm); main.add_widget(k)
        main.add_widget(Label(text='[b][color=FFD700]LIVE VALUES[/color][/b]', markup=True, font_size=sp(12), halign='left', size_hint_y=None, height=dp(18)))
        grid=GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(340))
        for key,nm,val in [('rpm','RPM','820 RPM'),('suhu','SUHU','86°C'),('aki','AKI','12.6V'),('speed','SPEED','0 km/h'),('throttle','THROTTLE','12%'),('load','BEBAN','21%'),('intake','UDARA','34°C'),('timing','TIMING','12° BTDC')]:
            card=ValueCard(nm, val); app.lbls[key]=card.lbl; grid.add_widget(card)
        main.add_widget(grid)
        main.add_widget(self.gold_btn('KONEK ELM327','Terhubung ke OBD2 • Siap Diagnosa', app.konek, bg=GOLD2, h=dp(62)))
        row=BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(48)); row.add_widget(self.blue_btn('LIVE DATA', app.live)); row.add_widget(self.blue_btn('SCAN DTC', app.scan)); main.add_widget(row)
        row2=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        for nm, br in [('HONDA','HONDA'),('YAMAHA','YAMAHA'),('SMART KEY','KEY')]:
            b=Button(text=nm, font_size=sp(11), bold=True, color=(0,0,0,1) if br==app.brand else WHITE, background_normal='', background_color=GOLD if br==app.brand else (0.2,0.2,0.22,1))
            if br=='KEY': b.bind(on_release=lambda x: app.go_safe('key'))
            else: b.bind(on_release=lambda x, br2=br: app.set_brand(br2))
            row2.add_widget(b)
        main.add_widget(row2)
        app.lbl_brand=Label(text='Merk: HONDA - PGM-FI Lama & Baru', font_size=sp(11), color=GOLD, halign='center', size_hint_y=None, height=dp(18)); main.add_widget(app.lbl_brand)
        app.lbl_db=Label(text='DB: Loading...', font_size=sp(10), color=GREY, halign='center', size_hint_y=None, height=dp(16)); main.add_widget(app.lbl_db)
        g1=GoldCard(orientation='vertical', size_hint_y=None, height=dp(170)); g1.add_widget(Label(text='[b][color=FFD700]GRAFIK LIVE[/color][/b]', markup=True, font_size=sp(12), size_hint_y=None, height=dp(18)))
        app.graph1=GraphGold(size_hint_y=None, height=dp(110)); g1.add_widget(app.graph1)
        app.lbl_g1=Label(text='Belum ada data - Konek dulu', font_size=sp(11), color=WHITE, halign='center', size_hint_y=None, height=dp(18)); g1.add_widget(app.lbl_g1); main.add_widget(g1)
        g2=GoldCard(orientation='vertical', size_hint_y=None, height=dp(170)); g2.add_widget(Label(text='[b][color=00BFFF]GRAFIK SENSOR[/color][/b]', markup=True, font_size=sp(12), size_hint_y=None, height=dp(18)))
        app.graph2=GraphGold(size_hint_y=None, height=dp(110)); g2.add_widget(app.graph2)
        app.lbl_g2=Label(text='Belum ada data', font_size=sp(11), color=WHITE, halign='center', size_hint_y=None, height=dp(18)); g2.add_widget(app.lbl_g2); main.add_widget(g2)
        self.add_widget(root)
class ScanScreen(BaseScreen):
    def build_ui(self, app):
        root,scroll,main=self.make_page(app,'scan')
        c=GoldCard(orientation='vertical', size_hint_y=None, height=dp(150))
        c.add_widget(Label(text='[b][color=FFD700]68%[/color][/b]', markup=True, font_size=sp(38), halign='center', size_hint_y=None, height=dp(44)))
        c.add_widget(Label(text='SCAN BERJALAN', font_size=sp(12), color=GOLD, halign='center', bold=True, size_hint_y=None, height=dp(18)))
        app.scan_prog=ProgressBar(max=100, value=68, size_hint_y=None, height=dp(14)); c.add_widget(app.scan_prog)
        app.lbl_scan_pct=Label(text='68% - Memeriksa ECU...', font_size=sp(11), color=WHITE, halign='center', size_hint_y=None, height=dp(18)); c.add_widget(app.lbl_scan_pct); main.add_widget(c)
        main.add_widget(Label(text='[b][color=FFD700]LIVE DATA[/color][/b]', markup=True, font_size=sp(12), halign='center', size_hint_y=None, height=dp(18)))
        grid=GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(320))
        for k,nm,val,stat,col in [('rpm','RPM','1,250','● NORMAL',GREEN),('tps','TPS','12%','● NORMAL',GREEN),('afr','AFR','13.8','● RICH',YELLOW),('temp','TEMP','92°C','● HIGH',RED)]:
            card=GoldCard(orientation='vertical', size_hint_y=None, height=dp(148))
            card.add_widget(Label(text=f'[b][color=FFD700]{nm}[/color][/b]', markup=True, font_size=sp(12), halign='center', size_hint_y=None, height=dp(20)))
            lbl=Label(text=val, font_size=sp(32), bold=True, color=WHITE, halign='center'); app.scan_labels[k]=lbl; card.add_widget(lbl)
            card.add_widget(Label(text=stat, font_size=sp(12), bold=True, color=col, halign='center', size_hint_y=None, height=dp(18))); grid.add_widget(card)
        main.add_widget(grid)
        d=GoldCard(orientation='vertical', size_hint_y=None, height=dp(110))
        d.add_widget(Label(text='[b][color=FFD700]DTC CODES[/color][/b]', markup=True, font_size=sp(12), halign='center', size_hint_y=None, height=dp(18)))
        app.lbl_dtc2=Label(text='⚠️  P0134 - O2 Sensor Circuit\n[WARNING] No Activity (Bank 1)', markup=True, font_size=sp(13), color=WHITE, halign='left', size_hint_y=None, height=dp(40)); d.add_widget(app.lbl_dtc2)
        app.lbl_db2=Label(text='DB DTC: 0 tersimpan', font_size=sp(10), color=GREY, halign='center', size_hint_y=None, height=dp(16)); d.add_widget(app.lbl_db2); main.add_widget(d)
        b=Button(text='MULAI SCAN', font_size=sp(12), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD, size_hint_y=None, height=dp(48)); b.bind(on_release=app.scan); main.add_widget(b)
        self.add_widget(root)
class GrafikScreen(BaseScreen):
    def build_ui(self, app):
        root,scroll,main=self.make_page(app,'grafik')
        main.add_widget(Label(text='[b][color=FFD700]EDIT REMAP / TABEL TUNING[/color][/b]', markup=True, font_size=sp(13), halign='center', size_hint_y=None, height=dp(20)))
        panels=[
            (1,'1. TIMING PENGAPIAN','TIMING PENGAPIAN','TIMING PENGAPIAN — PERBANDINGAN (° BTDC)', [('10%','12° → 16° +4','14° → 17° +4','15° → 28° +3'),('50%','16° → 20° +4','21° → 23° +2','28° → 25° +2'),('100%','22° → 24° +2','28° → 25° +2','28° → 26° -2')]),
            (2,'2. TPS vs RPM','TPS vs RPM','TPS vs RPM — PERBANDINGAN (°)', [('25%','18° → 22° +4','20° → 23° +3','22° → 24° +2'),('50%','20° → 24° +4','22° → 25° +3','24° → 26° +2'),('100%','22° → 26° +4','24° → 25° +1','26° → 24° -2')]),
            (3,'3. BBM / FUEL','BBM / FUEL','BBM / FUEL — PERBANDINGAN (ms)', [('TP%','8.5 ms → 10.2 +1.7','10.0 ms → 11.4 +1.4','11.6 ms → 12.8 +1.2'),('25%','10.5 ms → 12.2 ms','12.8 ms → 14.0 +1.2','14.5 ms → 15.2 +0.7'),('50%','12.5 ms → 14.2 +1.7','15.0 ms → 14.8 -0.2','17.0 ms → 15.8 -1.2')]),
            (4,'4. IDLE','IDLE','IDLE — PERBANDINGAN', [('IDLE RPM','850 → 900 +50','-','-'),('IDLE TIMING','12° → 13° +1','-','-'),('IDLE AFR','14.7 → 14.5 -0.2','-','-'),('IDLE FUEL','2.2 ms → 2.0 ms -0.2','-','-')]),
        ]
        for idx,title,tab_label,table_title,rows in panels:
            card=GoldCard(orientation='vertical', size_hint_y=None, height=dp(460))
            card.add_widget(Label(text=f'[b][color=FFD700]{title}[/color][/b]', markup=True, font_size=sp(14), halign='center', size_hint_y=None, height=dp(20)))
            card.add_widget(Label(text='EDIT REMAP / TABEL TUNING   [LIVE]', font_size=sp(10), color=GREY, halign='center', size_hint_y=None, height=dp(16)))
            tabs=BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(30))
            tabs.add_widget(Button(text=tab_label, font_size=sp(10), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD))
            tabs.add_widget(Button(text='PERBANDINGAN', font_size=sp(10), bold=True, color=WHITE, background_normal='', background_color=(0.25,0.25,0.28,1))); card.add_widget(tabs)
            g=GraphGold(size_hint_y=None, height=dp(140)); app.remap_graphs[idx]=g; card.add_widget(g)
            card.add_widget(Label(text='1000        2000        6000  •  GULIR / GESER', font_size=sp(9), color=GREY, halign='center', size_hint_y=None, height=dp(14)))
            card.add_widget(Label(text=f'[b][color=FFD700]{table_title}[/color][/b]', markup=True, font_size=sp(10), halign='center', size_hint_y=None, height=dp(16)))
            hdr=GridLayout(cols=4, size_hint_y=None, height=dp(22), spacing=dp(4)); hdr.add_widget(Label(text='', font_size=sp(10)))
            for rpm in ['2000','4000','6000']: hdr.add_widget(Label(text=rpm, font_size=sp(10), bold=True, color=GOLD, halign='center'))
            card.add_widget(hdr)
            for r in rows:
                rowg=GridLayout(cols=4, size_hint_y=None, height=dp(28), spacing=dp(4)); rowg.add_widget(Label(text=r[0], font_size=sp(10), color=GOLD, halign='center'))
                for cell in r[1:4]:
                    if cell=='-': rowg.add_widget(Label(text='', font_size=sp(10)))
                    else: rowg.add_widget(Label(text=cell, font_size=sp(9), bold=True, color=WHITE, halign='center'))
                card.add_widget(rowg)
            card.add_widget(Label(text='● Hijau Aman  ● Kuning Perhatian  ● Merah Bahaya', font_size=sp(9), color=GREY, halign='center', size_hint_y=None, height=dp(16)))
            btnrow=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(40))
            btnrow.add_widget(Button(text='BATALKAN', font_size=sp(11), bold=True, color=WHITE, background_normal='', background_color=DARKGREY))
            b2=Button(text='SIMPAN MAP', font_size=sp(11), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD); b2.bind(on_release=app.apply_remap); btnrow.add_widget(b2); card.add_widget(btnrow)
            main.add_widget(card)
        app.lbl_tabel=Label(text='Pilih MAP di REMAP untuk lihat perbandingan', markup=True, font_size=sp(11), color=WHITE, size_hint_y=None, height=dp(40)); main.add_widget(app.lbl_tabel)
        self.add_widget(root)
class RemapScreen(BaseScreen):
    def build_ui(self, app):
        root,scroll,main=self.make_page(app,'remap')
        main.add_widget(Label(text='[b][color=FFD700]REMAP[/color][/b]', markup=True, font_size=sp(18), halign='center', size_hint_y=None, height=dp(22)))
        c=GoldCard(orientation='vertical', size_hint_y=None, height=dp(110))
        c.add_widget(Label(text='MAP SAAT INI:', font_size=sp(13), color=GOLD, halign='center', bold=True, size_hint_y=None, height=dp(18)))
        app.lbl_map=Label(text='STD - STANDAR', font_size=sp(16), bold=True, color=WHITE, halign='center', size_hint_y=None, height=dp(22)); c.add_widget(app.lbl_map)
        row=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(28)); row.add_widget(Label(text='Tenaga  110 HP', font_size=sp(11), color=WHITE, halign='center')); row.add_widget(Label(text='Torsi  140 Nm', font_size=sp(11), color=WHITE, halign='center')); c.add_widget(row); main.add_widget(c)
        main.add_widget(Label(text='[b][color=FFD700]PILIH MODE REMAP[/color][/b]', markup=True, font_size=sp(12), halign='center', size_hint_y=None, height=dp(18)))
        modes=BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(60))
        for nm, mode, sub in [('ECO','eco','Hemat BBM  -8'),('RACE','race','+28 HP  ✓')]:
            b=Button(text=f'[b]{nm}[/b]\n[size=11]{sub}[/size]', markup=True, font_size=sp(13), bold=True, color=WHITE, background_normal='', background_color=(0.18,0.18,0.20,1))
            b.bind(on_release=lambda x,m=mode: app.set_map(m)); modes.add_widget(b)
        main.add_widget(modes)
        t=GoldCard(orientation='vertical', size_hint_y=None, height=dp(150))
        app.lbl_remap_info=Label(text='Tenaga: 110 HP → 125 HP  +15 HP\nTorsi: 140 Nm → 165 Nm  +25 Nm\n0-100: 12.5s → 10.8s  -1.7s\nBBM: 1:14 → 1:13.2  +5%', font_size=sp(12), color=WHITE, halign='left', size_hint_y=None, height=dp(100)); t.add_widget(app.lbl_remap_info); main.add_widget(t)
        main.add_widget(Label(text='[b][color=FFD700]PERBANDINGAN REMAP  STD → SPORT[/color][/b]', markup=True, font_size=sp(11), halign='center', size_hint_y=None, height=dp(18)))
        gcard=GoldCard(orientation='vertical', size_hint_y=None, height=dp(190)); gcard.add_widget(Label(text='GRAFIK TENAGA (HP)  STD → SPORT', font_size=sp(11), color=GOLD, halign='center', size_hint_y=None, height=dp(18)))
        g=GraphGold(size_hint_y=None, height=dp(130)); app.remap_graphs[99]=g; gcard.add_widget(g); main.add_widget(gcard)
        main.add_widget(Label(text='⚠️ CATATAN KESELAMATAN: mengubah performa mesin. Pastikan bahan bakar berkualitas & lakukan servis.', font_size=sp(10), color=GREY, halign='left', size_hint_y=None, height=dp(40)))
        b=Button(text='TERAPKAN REMAP / APPLY', font_size=sp(15), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD, size_hint_y=None, height=dp(56)); b.bind(on_release=app.apply_remap); main.add_widget(b)
        self.add_widget(root)
class KeyScreen(BaseScreen):
    def build_ui(self, app):
        root,scroll,main=self.make_page(app,'key')
        main.add_widget(Label(text='[b][color=FFD700]SMART KEY / KUNCI[/color][/b]', markup=True, font_size=sp(16), halign='center', size_hint_y=None, height=dp(22)))
        main.add_widget(Label(text='🔑', font_size=sp(70), halign='center', size_hint_y=None, height=dp(80)))
        main.add_widget(Label(text='● Terhubung', font_size=sp(11), color=GREEN, halign='center', bold=True, size_hint_y=None, height=dp(18)))
        c1=GoldCard(orientation='vertical', size_hint_y=None, height=dp(70)); c1.add_widget(Label(text='Baterai Kunci  82%   [82%]', font_size=sp(13), color=WHITE, halign='left', size_hint_y=None, height=dp(22)))
        app.bar_key_bat=HealthBar('Baterai Kunci','82%',0.82); c1.add_widget(app.bar_key_bat); main.add_widget(c1)
        c2=GoldCard(orientation='vertical', size_hint_y=None, height=dp(70)); c2.add_widget(Label(text='Sinyal Kunci  92% Kuat   [92%]', font_size=sp(13), color=WHITE, halign='left', size_hint_y=None, height=dp(22)))
        app.bar_key_sig=HealthBar('Sinyal Kunci','92% Kuat',0.92); c2.add_widget(app.bar_key_sig); main.add_widget(c2)
        app.lbl_key_status=Label(text='TERKUNCI', font_size=sp(16), bold=True, color=RED, halign='center', size_hint_y=None, height=dp(22)); main.add_widget(app.lbl_key_status)
        app.lbl_key_info=Label(text='Baterai 82% - Sinyal 92% - Jarak 2.5m', font_size=sp(11), color=WHITE, halign='center', size_hint_y=None, height=dp(18)); main.add_widget(app.lbl_key_info)
        row=BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(48))
        b1=Button(text='KUNCI / LOCK', font_size=sp(12), bold=True, color=WHITE, background_normal='', background_color=RED); b1.bind(on_release=lambda x: app.set_key(True))
        b2=Button(text='BUKA / UNLOCK', font_size=sp(12), bold=True, color=WHITE, background_normal='', background_color=GREEN); b2.bind(on_release=lambda x: app.set_key(False))
        row.add_widget(b1); row.add_widget(b2); main.add_widget(row)
        f=GoldCard(orientation='vertical', size_hint_y=None, height=dp(90)); f.add_widget(Label(text='FIND MY KEY / CARI KUNCI SAYA', font_size=sp(11), color=GOLD, halign='left', bold=True, size_hint_y=None, height=dp(18)))
        f.add_widget(Label(text='Jarak Kunci: 2.5m • Sangat Dekat', font_size=sp(11), color=WHITE, halign='left', size_hint_y=None, height=dp(18)))
        b3=Button(text='BUNYIKAN KUNCI', font_size=sp(12), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD, size_hint_y=None, height=dp(40)); b3.bind(on_release=app.find_key); f.add_widget(b3); main.add_widget(f)
        main.add_widget(Label(text='KONTROL KUNCI', font_size=sp(11), color=GOLD, halign='left', size_hint_y=None, height=dp(18)))
        for txt in ['CEK KUNCI','PROGRAM KUNCI BARU','GANTI BATERAI','RIWAYAT KUNCI']:
            cc=GoldCard(orientation='vertical', size_hint_y=None, height=dp(48)); cc.add_widget(Label(text=f'{txt}  >', font_size=sp(12), color=WHITE, halign='left')); main.add_widget(cc)
        self.add_widget(root)
class ProfilScreen(BaseScreen):
    def build_ui(self, app):
        root,scroll,main=self.make_page(app,'profil')
        main.add_widget(Label(text='[b][color=FFD700]PROFIL[/color][/b]', markup=True, font_size=sp(16), halign='center', size_hint_y=None, height=dp(22)))
        c=GoldCard(orientation='vertical', size_hint_y=None, height=dp(170))
        c.add_widget(Label(text='[b][color=FFFFFF]MOTOR SAYA[/color][/b]', markup=True, font_size=sp(13), halign='left', size_hint_y=None, height=dp(20)))
        app.lbl_profil=Label(text='Merk: HONDA\nMotor: Beat / Vario / PCX / Civic 2021\nTahun: 2021\nSistem: PGM-FI Universal - Lama & Baru', font_size=sp(12), color=WHITE, halign='left', size_hint_y=None, height=dp(80)); c.add_widget(app.lbl_profil)
        row=BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
        for nm, br in [('HONDA','HONDA'),('YAMAHA','YAMAHA'),('SMART KEY','KEY')]:
            b=Button(text=nm, font_size=sp(11), bold=True, color=WHITE, background_normal='', background_color=(0.2,0.2,0.22,1))
            if br=='KEY': b.bind(on_release=lambda x: app.go_safe('key'))
            else: b.bind(on_release=lambda x, br2=br: app.set_brand(br2))
            row.add_widget(b)
        c.add_widget(row); main.add_widget(c)
        h=GoldCard(orientation='vertical', size_hint_y=None, height=dp(200)); h.add_widget(Label(text='[b][color=FFD700]HISTORY DTC - DARI DB[/color][/b]', markup=True, font_size=sp(12), halign='left', size_hint_y=None, height=dp(20)))
        app.lbl_hist_dtc=Label(text='Belum ada history - Scan dulu', font_size=sp(11), color=WHITE, halign='left', size_hint_y=None, height=dp(120)); h.add_widget(app.lbl_hist_dtc)
        b=Button(text='REFRESH HISTORY', font_size=sp(11), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD, size_hint_y=None, height=dp(40)); b.bind(on_release=lambda x: app.refresh_profil()); h.add_widget(b); main.add_widget(h)
        r=GoldCard(orientation='vertical', size_hint_y=None, height=dp(160)); r.add_widget(Label(text='[b][color=00BFFF]HISTORY REMAP[/color][/b]', markup=True, font_size=sp(12), halign='left', size_hint_y=None, height=dp(20)))
        app.lbl_hist_remap=Label(text='Belum ada remap', font_size=sp(11), color=WHITE, halign='left', size_hint_y=None, height=dp(100)); r.add_widget(app.lbl_hist_remap); main.add_widget(r)
        main.add_widget(Label(text='THAKTECH ULTIMATE V6.1 FINAL\nUniversal Honda + Yamaha PGM-FI\nSupport HP 32-bit & 64-bit', font_size=sp(10), color=GREY, halign='center', size_hint_y=None, height=dp(42)))
        self.add_widget(root)
class ThakApp(App):
    def __init__(self,**kwargs):
        super().__init__(**kwargs)
        self.lbl_dtc=None; self.lbl_dtc2=None; self.lbl_db=None; self.lbl_db2=None; self.lbl_brand=None; self.lbl_profil=None; self.lbl_hist_dtc=None; self.lbl_hist_remap=None
        self.lbl_mesin=None; self.lbl_baterai=None; self.lbl_listrik=None; self.lbl_g1=None; self.lbl_g2=None; self.lbl_tabel=None; self.lbl_map=None
        self.lbl_remap_info=None; self.lbl_key_status=None; self.lbl_key_info=None; self.lbl_scan_pct=None; self.scan_prog=None; self.bar_aki=None; self.bar_suhu=None; self.bar_rpm=None; self.bar_key_bat=None; self.bar_key_sig=None
        self.graph1=None; self.graph2=None; self.lbls={}; self.scan_labels={}; self.remap_graphs={}; self.status_labels={}
        self.db=None; self.brand="HONDA"; self.status_text='● HONDA PGM-FI - Belum konek ELM327'
        self.sock=None; self.stream_in=None; self.stream_out=None; self.connected=False; self.running=True; self.sim_mode=False
        self.thread_running=False; self.lock=threading.Lock()
        self.real_rpm=820; self.real_suhu=86; self.real_speed=0; self.real_volt=12.6; self.real_throttle=12; self.real_load=21; self.real_intake=34; self.real_timing=12
        self.hist={k:[] for k in ['rpm','suhu','volt','speed','throttle','load','intake','timing']}; self.map_mode='std'; self.key_locked=True; self._live_counter=0
        self.maps={'std': {'label':'STD - STANDAR','hp':110,'torsi':140,'0-100':12.5,'bbm':'1:14','timing':12,'idle':850},'eco': {'label':'ECO - Hemat BBM','hp':102,'torsi':132,'0-100':13.8,'bbm':'1:16','timing':10,'idle':800},'race':{'label':'RACE - +28 HP','hp':125,'torsi':165,'0-100':10.8,'bbm':'1:13.2','timing':18,'idle':900}}
    def build(self):
        try:
            db_path=os.path.join(self.user_data_dir, "thaktech.db"); self.db=DB(db_path)
        except Exception as e: print("DB init err",e); self.db=None
        self.sm=ScreenManager(transition=NoTransition())
        screens=[HomeScreen(name='home'),ScanScreen(name='scan'),GrafikScreen(name='grafik'),RemapScreen(name='remap'),KeyScreen(name='key'),ProfilScreen(name='profil')]
        for s in screens:
            self.sm.add_widget(s)
            try: s.build_ui(self)
            except Exception as e: print(f"Build {s.name} err", e)
        Clock.schedule_interval(self.update_ui, 0.5); Clock.schedule_interval(self.update_db_label, 2); return self.sm
    def go_safe(self, name):
        def _go(dt):
            try: self.sm.current=name
            except Exception as e: print("go err",e)
        Clock.schedule_once(_go, 0.05)
    def go(self, name): self.go_safe(name)
    def set_brand(self, brand):
        self.brand=brand
        if self.lbl_brand: self.lbl_brand.text=f'Merk: {brand} - PGM-FI Lama & Baru'
        if self.lbl_profil: self.lbl_profil.text=f'Merk: {brand}\nMotor: Beat / Vario / PCX / NMAX / Aerox\nTahun: 2021\nSistem: PGM-FI Universal - Lama & Baru'
        self.set_status(f'● Merk {brand} dipilih - PGM-FI Universal')
    def set_status(self, txt):
        self.status_text=txt
        def _upd(dt):
            for lbl in list(self.status_labels.values()):
                try: lbl.text=txt
                except: pass
        Clock.schedule_once(_upd, 0)
    def update_db_label(self, dt):
        if self.db is None: return
        try:
            txt=f"DB Valid: DTC {self.db.count('dtc_log')} | Live {self.db.count('live_log')} | Remap {self.db.count('remap_log')} tersimpan"
            if self.lbl_db: self.lbl_db.text=txt
            if self.lbl_db2: self.lbl_db2.text=f"DB DTC: {self.db.count('dtc_log')} tersimpan"
        except: pass
    def refresh_profil(self):
        if self.db is None: return
        try:
            dtcs=self.db.last_dtc(5)
            if dtcs: self.lbl_hist_dtc.text="\n".join([f"{c} - {d} ({b})" for c,d,b,ts in dtcs])
            else: self.lbl_hist_dtc.text='Belum ada history DTC'
            rems=self.db.last_remap(5)
            if rems: self.lbl_hist_remap.text="\n".join([f"{m} - {hp} HP ({b})" for m,hp,t,b,ts in rems])
            else: self.lbl_hist_remap.text='Belum ada remap'
        except Exception as e: print("profil err",e)
    def start_obd_thread(self):
        if self.thread_running: return
        self.thread_running=True; threading.Thread(target=self.obd_loop, daemon=True).start()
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
            except: return "ERR"
    def parse_obd(self, resp, pid):
        try:
            resp=resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip(); parts=[p for p in resp.split() if len(p)==2]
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
        codes=[]
        try:
            rc=resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip(); parts=[p for p in rc.split() if len(p)==2 and re.match(r'^[0-9A-Fa-f]{2}$', p)]
            for header in ["43","47","4A"]:
                if header not in parts: continue
                idx=parts.index(header); data=parts[idx+1:]
                if header=="43" and data:
                    try: cnt=int(data[0],16); data=data[1:1+cnt*2] if cnt>0 else data
                    except: pass
                for i in range(0,len(data)-1,2):
                    try: b1=int(data[i],16); b2=int(data[i+1],16)
                    except: continue
                    if b1==0 and b2==0: continue
                    code=decode_dtc(b1,b2); valid,_=validate_dtc_code(code)
                    if not valid: continue
                    if code not in codes: codes.append(code)
            return codes
        except: return []
    def obd_loop(self):
        while self.running and (self.connected or self.sim_mode):
            try:
                if self.sim_mode:
                    base=self.maps[self.map_mode]; self.real_rpm=random.randint(1200,2800)+(200 if self.map_mode=='race' else 0)
                    self.real_suhu=random.randint(72,92); self.real_speed=random.randint(0,45); self.real_volt=round(random.uniform(12.4,14.1),1)
                    self.real_throttle=random.randint(10,65); self.real_load=random.randint(20,70); self.real_intake=random.randint(30,38); self.real_timing=base['timing']+random.randint(-2,2)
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
                    self._live_counter=0; self.db.save_live(self.real_rpm,self.real_suhu,self.real_volt,self.real_speed,self.real_throttle,self.real_load,self.brand,"SIM" if self.sim_mode else "REAL")
            except Exception as e: print("OBD err",e)
            time.sleep(0.6)
        self.thread_running=False
    def update_ui(self, dt):
        if not self.connected and not self.sim_mode: return
        if not self.lbls: return
        vals={'rpm':f"{self.real_rpm} RPM",'suhu':f"{self.real_suhu}°C",'aki':f"{self.real_volt}V",'speed':f"{self.real_speed} km/h",'throttle':f"{self.real_throttle}%",'load':f"{self.real_load}%",'intake':f"{self.real_intake}°C",'timing':f"{self.real_timing}° BTDC"}
        for k in vals:
            if k in self.lbls:
                try: self.lbls[k].text=vals[k]
                except: pass
        try:
            if self.bar_aki: self.bar_aki.set_val(f"{self.real_volt}V • {'Normal' if 12.5<=self.real_volt<=14.5 else 'Cek!'}", self.real_volt/15)
            if self.bar_suhu: self.bar_suhu.set_val(f"{self.real_suhu}°C • {'Optimal' if 70<=self.real_suhu<=95 else 'Panas!'}", self.real_suhu/120)
            if self.bar_rpm: self.bar_rpm.set_val(f"{self.real_rpm} RPM • {'Idle' if self.real_rpm<1500 else 'Jalan'}", min(1,self.real_rpm/4000))
        except: pass
        if self.graph1 is not None:
            try:
                self.graph1.set_series([(self.hist['rpm'],(1,0.84,0,1),4000,False),(self.hist['suhu'],(1,0.55,0,1),120,True)])
                self.graph2.set_series([(self.hist['throttle'],(1,0,1,1),100,False),(self.hist['load'],(1,0.27,0,1),100,True)])
                if self.lbl_g1: self.lbl_g1.text=f'RPM {self.real_rpm} | SUHU {self.real_suhu}°C | AKI {self.real_volt}V'
                if self.lbl_g2: self.lbl_g2.text=f'THR {self.real_throttle}% | BEBAN {self.real_load}% | UDARA {self.real_intake}°C'
            except: pass
        if self.scan_labels:
            try:
                afr=13.8 if self.map_mode=='race' else 14.7 if self.map_mode=='std' else 15.2
                self.scan_labels['rpm'].text=f"{self.real_rpm:,}"; self.scan_labels['tps'].text=f"{self.real_throttle}%"; self.scan_labels['afr'].text=f"{afr}"; self.scan_labels['temp'].text=f"{self.real_suhu}°C"
                if self.scan_prog: self.scan_prog.value=min(100,self.scan_prog.value+1)
            except: pass
        self.refresh_remap()
    def refresh_remap(self):
        if self.lbl_remap_info is None: return
        m=self.maps[self.map_mode]; s=self.maps['std']
        try:
            if self.lbl_map: self.lbl_map.text=m['label']
            self.lbl_remap_info.text=f'Tenaga: {s["hp"]} HP → {m["hp"]} HP  +{m["hp"]-s["hp"]} HP\nTorsi: {s["torsi"]} Nm → {m["torsi"]} Nm  +{m["torsi"]-s["torsi"]} Nm\n0-100: {s["0-100"]}s → {m["0-100"]}s  {m["0-100"]-s["0-100"]:.1f}s\nBBM: {s["bbm"]} → {m["bbm"]}'
            if self.lbl_tabel: self.lbl_tabel.text=f'MAP {self.map_mode.upper()} - {self.brand} - HP {m["hp"]} - Torsi {m["torsi"]} Nm'
            if self.remap_graphs:
                for idx,g in self.remap_graphs.items():
                    base=[10,20,35,50,65,80,90,100,95,85]
                    if self.map_mode=='race': base=[x*1.25 for x in base]
                    if self.map_mode=='eco': base=[x*0.85 for x in base]
                    g.set_series([(base,(1,0.84,0,1),120,False),([x*0.8 for x in base],(0.7,0.7,0.75,1),120,True)])
        except Exception as e: print("remap err",e)
    def set_map(self, mode):
        self.map_mode=mode; self.refresh_remap(); self.set_status(f'● MAP {mode.upper()} dipilih - {self.brand} - {"SIM" if self.sim_mode else "REAL"}')
        if self.db:
            m=self.maps[mode]; self.db.save_remap(mode.upper(), m['hp'], m['torsi'], self.brand)
    def apply_remap(self, x):
        if self.sim_mode: self.set_status(f'● REMAP {self.map_mode.upper()} DITERAPKAN (SIM) + DB - {self.brand}')
        else: self.set_status('● REMAP SIM ONLY - Tidak dikirim ke ECU REAL demi keamanan')
    def simulasi(self, x):
        if self.sim_mode: self.sim_mode=False; self.set_status('● SIMULASI OFF'); return
        self.sim_mode=True; self.connected=False; self.set_status(f'● SIMULASI ON - {self.brand}'); self.start_obd_thread()
    def konek(self, x):
        self.sim_mode=False; self.set_status(f'● Mencari ELM327 - {self.brand} PGM-FI...'); threading.Thread(target=self._konek_thread, daemon=True).start()
    def _konek_thread(self):
        try:
            from jnius import autoclass
            BluetoothAdapter=autoclass('android.bluetooth.BluetoothAdapter'); UUID=autoclass('java.util.UUID')
            adapter=BluetoothAdapter.getDefaultAdapter()
            if adapter is None: Clock.schedule_once(lambda dt: self.set_status('● HP ini tidak ada Bluetooth')); return
            if not adapter.isEnabled(): adapter.enable(); time.sleep(1.5)
            target=None
            for d in adapter.getBondedDevices().toArray():
                name=d.getName()
                if name and any(k in name.upper() for k in ['ELM','OBD','VLINK','OBDII']): target=d; break
            if target is None: Clock.schedule_once(lambda dt: self.set_status('● ELM327 belum di-pairing! Pairing dulu di Setting > Bluetooth, PIN 1234')); return
            Clock.schedule_once(lambda dt: self.set_status(f'● Nyambung ke {target.getName()}...'))
            uuid=UUID.fromString("00001101-0000-1000-8000-00805F9B34FB"); self.sock=target.createRfcommSocketToServiceRecord(uuid); adapter.cancelDiscovery(); self.sock.connect()
            self.stream_in=self.sock.getInputStream(); self.stream_out=self.sock.getOutputStream()
            for cmd in ["ATZ","ATE0","ATL0","ATS0","ATH0","ATSP0"]: self.send_cmd(cmd); time.sleep(0.3)
            self.connected=True; Clock.schedule_once(lambda dt: self.set_status(f'● TERHUBUNG REAL ke {target.getName()} - {self.brand} PGM-FI!')); self.start_obd_thread()
        except Exception as e: Clock.schedule_once(lambda dt: self.set_status(f'● Gagal konek - {e} - Coba pairing ulang'))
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
            code="P0134" if self.brand=="HONDA" else "P0133" if self.brand=="YAMAHA" else "P0134"; valid, desc = validate_dtc_code(code)
            if self.lbl_dtc: self.lbl_dtc.text=f'DTC SIM: {code} - {desc} ({self.brand})'
            if self.lbl_dtc2: self.lbl_dtc2.text=f'⚠️  {code} - {desc}\n[WARNING] No Activity (Bank 1) - {self.brand}'
            if self.db: self.db.save_dtc(code, desc, self.brand, "SIM", 1)
            self.set_status(f'● SCAN SIM Selesai - {code} - {self.brand}'); return
        if not self.connected: self.set_status('● Belum konek! Konek ELM327 dulu baru SCAN'); return
        self.set_status('● SCAN DTC - Nanya ke ECU (Mode 03+07+0A)...'); threading.Thread(target=self._scan_thread, daemon=True).start()
    def _scan_thread(self):
        all_codes=[]
        for mode_cmd in ["03","07","0A"]:
            r=self.send_cmd(mode_cmd); codes=self.parse_dtc(r)
            for c in codes:
                if c not in all_codes: all_codes.append(c)
        if all_codes:
            lines=[]
            for c in all_codes:
                valid, desc = validate_dtc_code(c); lines.append(f"{c} - {desc}")
                if self.db: self.db.save_dtc(c, desc, self.brand, "REAL", 1 if valid else 0)
            txt=", ".join(all_codes); full="\n".join(lines)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc,'text',f'DTC REAL ({self.brand}): {txt}') if self.lbl_dtc else None)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2,'text',full) if self.lbl_dtc2 else None)
            Clock.schedule_once(lambda dt: self.set_status(f'● SCAN Selesai - {txt} - {self.brand} Tervalidasi'))
        else:
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc,'text',f'Tidak ada DTC - {self.brand} ECU Normal') if self.lbl_dtc else None)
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
            self.lbl_key_status.text='TERKUNCI' if locked else 'TERBUKA'; self.lbl_key_status.color=RED if locked else GREEN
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
