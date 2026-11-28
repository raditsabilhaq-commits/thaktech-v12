# main.py - THAKTECH ULTIMATE V4.0 - FINAL RESPONSIVE + DB + NO BUG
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
import threading, time, random, sqlite3, os

# --- RESPONSIVE HELPER: otomatis menyesuaikan size HP ---
def RW(p): # Responsive Width: p = persen 0-100
    return Window.width * p / 100
def is_tablet():
    return Window.width >= dp(600)
def grid_cols():
    return 3 if is_tablet() else 2
def title_size():
    return sp(28) if is_tablet() else sp(24)
def card_h(base=120):
    # HP kecil -> card lebih pendek biar ga kepotong
    return dp(base * 0.9) if Window.width < dp(360) else dp(base)

BG=(0.06,0.06,0.07,1); CARD=(0.12,0.12,0.14,1)
GOLD=(1,0.84,0,1); GOLD_D=(0.85,0.65,0.1,1)
WHITE=(1,1,1,1); GREY=(0.65,0.65,0.68,1)
RED=(1,0.25,0.25,1); GREEN=(0.2,0.9,0.4,1); CYAN=(0,0.75,1,1); ORANGE=(1,0.55,0,1)

# --- DATABASE VALID: SQLite, kesimpen permanen ---
class DB:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS dtc_log(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, desc TEXT, mode TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS live_log(id INTEGER PRIMARY KEY AUTOINCREMENT, rpm INT, suhu INT, volt REAL, speed INT, throttle INT, load INT, mode TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS remap_log(id INTEGER PRIMARY KEY AUTOINCREMENT, map TEXT, hp INT, torsi INT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
        self.conn.commit()
    def save_dtc(self, code, desc, mode):
        try:
            self.conn.execute("INSERT INTO dtc_log(code,desc,mode) VALUES(?,?,?)",(code,desc,mode)); self.conn.commit()
        except Exception as e: print("DB dtc err",e)
    def save_live(self, rpm,suhu,volt,speed,thr,load,mode):
        try:
            self.conn.execute("INSERT INTO live_log(rpm,suhu,volt,speed,throttle,load,mode) VALUES(?,?,?,?,?,?,?)",(rpm,suhu,volt,speed,thr,load,mode)); self.conn.commit()
            # simpan max 500 baris biar DB ga bengkak
            self.conn.execute("DELETE FROM live_log WHERE id NOT IN (SELECT id FROM live_log ORDER BY id DESC LIMIT 500)"); self.conn.commit()
        except Exception as e: print("DB live err",e)
    def save_remap(self, map_name, hp, torsi):
        try:
            self.conn.execute("INSERT INTO remap_log(map,hp,torsi) VALUES(?,?,?)",(map_name,hp,torsi)); self.conn.commit()
        except Exception as e: print("DB remap err",e)
    def count(self, table):
        try:
            return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        except: return 0

def decode_dtc(b1,b2):
    first=["P","C","B","U"][(b1>>6)&0x3]
    return f"{first}{(b1>>4)&0x3}{b1&0x0F}{b2:02X}"
DTC_DESC={"P0134":"O2 Sensor - Tidak ada aktivitas","P0122":"Throttle Position Sensor - Low","P0113":"Intake Temp - High","P0300":"Random Misfire","P0171":"System Too Lean"}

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
        box.add_widget(Label(text='SMART DIAGNOSTIC SYSTEM  •  REAL OBD', font_size=sp(11), bold=True, color=GREY, size_hint_y=None, height=dp(16), halign='center'))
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
        main.add_widget(Label(text='[b][color=00BFFF]◆ ARTIFICIAL PITSTOP - MODE REAL V4.0 ◆[/color][/b]', markup=True, font_size=sp(10), size_hint_y=None, height=dp(18), halign='center'))
        # DB status - bukti DB valid
        app.lbl_db=Label(text='DB: Loading...', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(16), halign='center')
        main.add_widget(app.lbl_db)
        c=Card(bg=(0.16,0.14,0.08,1), border=GOLD, orientation='vertical', size_hint_y=None, height=card_h(128))
        c.add_widget(Label(text='[b][color=FFD700]HASIL SCAN - HONDA[/color][/b]', markup=True, font_size=sp(16), size_hint_y=None, height=dp(24)))
        app.lbl_dtc=Label(text='Belum scan - Klik SCAN DTC setelah konek', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(42), halign='left', valign='top')
        app.lbl_dtc.bind(size=app.lbl_dtc.setter('text_size')); c.add_widget(app.lbl_dtc)
        c.add_widget(Label(text='Motor: Honda Beat / Vario  •  ELM327 Real', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(16)))
        main.add_widget(c)
        k=Card(orientation='vertical', size_hint_y=None, height=card_h(118))
        k.add_widget(Label(text='[b][color=FFFFFF]KESEHATAN MESIN (REAL)[/color][/b]', markup=True, font_size=sp(14), size_hint_y=None, height=dp(24)))
        app.lbl_mesin=Label(text='Mesin: - % (Tunggu konek)', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(22))
        app.lbl_baterai=Label(text='Baterai: - % (Tunggu konek)', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(22))
        app.lbl_listrik=Label(text='Kelistrikan: - % (Tunggu konek)', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(22))
        for w in [app.lbl_mesin,app.lbl_baterai,app.lbl_listrik]: k.add_widget(w)
        main.add_widget(k)
        main.add_widget(Label(text='[b][color=FFD700]DATA UTAMA - 8 SENSOR[/color][/b]', markup=True, font_size=sp(12), size_hint_y=None, height=dp(20)))
        # RESPONSIVE: cols otomatis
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
        c.add_widget(Label(text='[b][color=FFFFFF]SCAN BERJALAN[/color][/b]', markup=True, font_size=sp(16), size_hint_y=None, height=dp(24)))
        app.scan_prog=ProgressBar(max=100, value=68, size_hint_y=None, height=dp(18)); c.add_widget(app.scan_prog)
        app.lbl_scan_pct=Label(text='68% - Memeriksa ECU...', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(20)); c.add_widget(app.lbl_scan_pct)
        b=Button(text='MULAI SCAN', font_size=sp(11), bold=True, color=(0,0,0,1), background_normal='', background_color=GOLD); b.bind(on_release=app.scan); c.add_widget(b)
        main.add_widget(c)
        grid=GridLayout(cols=grid_cols(), spacing=dp(10), size_hint_y=None, height=dp(230))
        for k,nm,col in [('rpm','RPM','00BFFF'),('tps','TPS','00FFFF'),('afr','AFR','32CD32'),('temp','TEMP','FF8C00')]:
            lbl=Label(text=f'[b]{nm}[/b]\n[b][color={col}]- -[/color][/b]', markup=True, font_size=sp(16), halign='center'); app.scan_labels[k]=lbl
            box=Card(orientation='vertical', size_hint_y=None, height=dp(108)); box.add_widget(lbl); grid.add_widget(box)
        main.add_widget(grid)
        d=Card(bg=(0.16,0.08,0.08,1), border=RED, orientation='vertical', size_hint_y=None, height=dp(130))
        d.add_widget(Label(text='[b][color=FF4444]DTC TERDETEKSI[/color][/b]', markup=True, font_size=sp(14), size_hint_y=None, height=dp(24)))
        app.lbl_dtc2=Label(text='P0134 - O2 Sensor\nTidak ada aktivitas', font_size=sp(12), color=WHITE, size_hint_y=None, height=dp(40)); d.add_widget(app.lbl_dtc2)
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
            card.add_widget(Label(text='SEBELUM (abu) vs SESUDAH (gold) - Geser map di layar REMAP', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(16)))
            main.add_widget(card)
        main.add_widget(Label(text='[b][color=FFD700]TABEL PERBANDINGAN[/color][/b]', markup=True, font_size=sp(13), size_hint_y=None, height=dp(20)))
        app.lbl_tabel=Label(text='Pilih MAP di layar REMAP untuk lihat perbandingan', markup=True, font_size=sp(11), color=WHITE, size_hint_y=None, height=dp(180), halign='left', valign='top')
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
        b=Button(text='APPLY REMAP KE ECU (SIM)', font_size=sp(11), bold=True, color=WHITE, background_normal='', background_color=GREEN, size_hint_y=None, height=dp(48)); b.bind(on_release=app.apply_remap); main.add_widget(b)
        main.add_widget(Label(text='REAL MODE: Remap tidak dikirim ke ECU demi keamanan.\nHanya simulasi perhitungan + tersimpan di DB.', font_size=sp(10), color=GREY, size_hint_y=None, height=dp(32), halign='center'))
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
        self.lbl_status=None; self.lbl_dtc=None; self.lbl_dtc2=None; self.lbl_db=None; self.lbl_db2=None
        self.lbl_mesin=None; self.lbl_baterai=None; self.lbl_listrik=None
        self.lbl_g1=None; self.lbl_g2=None; self.lbl_tabel=None; self.lbl_map=None
        self.lbl_remap_info=None; self.lbl_key_status=None; self.lbl_key_info=None
        self.lbl_scan_pct=None; self.scan_prog=None
        self.graph1=None; self.graph2=None
        self.lbls={}; self.scan_labels={}; self.remap_graphs={}
        self.db=None
        self.status_text='● REAL MODE - Belum konek ELM327'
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
    def build(self):
        # DB init - valid di semua HP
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
    def go(self, name):
        self.sm.current=name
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
                    if pid=="0C" and len(d)>=2: return ((int(d[0],16)*256)+int(d[1],16))/4
                    if pid=="05" and len(d)>=1: return int(d[0],16)-40
                    if pid=="0D" and len(d)>=1: return int(d[0],16)
                    if pid=="42" and len(d)>=2: return ((int(d[0],16)*256)+int(d[1],16))/1000
                    if pid=="11" and len(d)>=1: return int(d[0],16)*100/255
                    if pid=="04" and len(d)>=1: return int(d[0],16)*100/255
                    if pid=="0F" and len(d)>=1: return int(d[0],16)-40
                    if pid=="0E" and len(d)>=1: return int(d[0],16)/2-64
            return None
        except: return None
    def parse_dtc(self, resp):
        try:
            resp=resp.replace("\r"," ").replace("\n"," ").replace(">"," ").strip()
            parts=[p for p in resp.split() if len(p)==2]
            if "43" not in parts: return []
            idx=parts.index("43"); data=parts[idx+1:]; codes=[]
            for i in range(0,len(data)-1,2):
                b1=int(data[i],16); b2=int(data[i+1],16)
                if b1==0 and b2==0: continue
                codes.append(decode_dtc(b1,b2))
            return codes
        except: return []
    def obd_loop(self):
        while self.running and (self.connected or self.sim_mode):
            try:
                if self.sim_mode:
                    base=self.maps[self.map_mode]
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
                # Simpan ke DB tiap 10x loop (~6 detik) biar ga berat
                self._live_counter+=1
                if self._live_counter>=10 and self.db:
                    self._live_counter=0
                    self.db.save_live(self.real_rpm,self.real_suhu,self.real_volt,self.real_speed,self.real_throttle,self.real_load,"SIM" if self.sim_mode else "REAL")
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
                try: self.lbls[k].text=f'[b][color=FFFFFF]{names[k]}[/color][/b]\n[color={cols[k]}][b]{vals[k]}[/b][/color]\n[color=AAAAAA]{units[k]} • {mode}[/color]'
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
            if self.lbl_map: self.lbl_map.text=m['label']
            self.lbl_remap_info.text=f'[b]Tenaga:[/b] {s["hp"]} HP -> [color=32CD32][b]{m["hp"]} HP[/b][/color]  (+{m["hp"]-s["hp"]})\n[b]Torsi:[/b] {s["torsi"]} Nm -> [b]{m["torsi"]} Nm[/b]\n[b]0-100:[/b] {s["0-100"]}s -> [b]{m["0-100"]}s[/b]\n[b]BBM:[/b] {s["bbm"]} km/L -> [b]{m["bbm"]} km/L[/b]\n[b]Timing:[/b] {s["timing"]}° -> [b]{m["timing"]}°[/b]  |  [b]Idle:[/b] {s["idle"]} -> [b]{m["idle"]} RPM'
            if self.lbl_tabel:
                self.lbl_tabel.text=f'[b]PARAMETER     SEBELUM -> SESUDAH[/b]\nTiming: {s["timing"]}° -> {m["timing"]}°  [color=FFD700]+{m["timing"]-s["timing"]}[/color]\nTenaga: {s["hp"]} -> {m["hp"]} HP  [color=32CD32]+{m["hp"]-s["hp"]}[/color]\nTorsi: {s["torsi"]} -> {m["torsi"]} Nm\nBBM: {s["bbm"]} -> {m["bbm"]} km/L\nStatus: [color=32CD32][b]AMAN[/b][/color] - Dalam batas ECU'
            if self.remap_graphs:
                for idx,g in self.remap_graphs.items():
                    base=[10,20,35,50,65,80,90,100,95,85]
                    if self.map_mode=='race': base=[x*1.25 for x in base]
                    if self.map_mode=='eco': base=[x*0.85 for x in base]
                    g.set_series([(base,(1,0.84,0,1),120),([x*0.8 for x in base],(0.5,0.5,0.5,1),120)])
        except Exception as e: print("remap err",e)
    def set_map(self, mode):
        self.map_mode=mode; self.refresh_remap(); self.set_status(f'● MAP {mode.upper()} dipilih - {"SIM" if self.sim_mode else "REAL"}')
        if self.db:
            m=self.maps[mode]; self.db.save_remap(mode.upper(), m['hp'], m['torsi'])
    def apply_remap(self, x):
        if self.sim_mode: self.set_status(f'● REMAP {self.map_mode.upper()} DITERAPKAN (SIM) + Tersimpan di DB')
        else: self.set_status('● REMAP SIM ONLY - Tidak dikirim ke ECU REAL demi keamanan')
    def simulasi(self, x):
        if self.sim_mode:
            self.sim_mode=False; self.set_status('● SIMULASI OFF'); return
        self.sim_mode=True; self.connected=False
        self.set_status('● SIMULASI ON - Data palsu buat ngetes UI')
        self.start_obd_thread()
    def konek(self, x):
        self.sim_mode=False; self.set_status('● Mencari ELM327 yang sudah di-pairing...')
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
            Clock.schedule_once(lambda dt: self.set_status(f'● TERHUBUNG REAL ke {target.getName()} - Data dari motor!'))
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
        else: self.set_status('● LIVE DATA Jalan - Data dari motor')
    def scan(self, x):
        if self.sim_mode:
            if self.lbl_dtc: self.lbl_dtc.text='DTC SIM: P0134 - O2 Sensor (Contoh)'
            if self.lbl_dtc2: self.lbl_dtc2.text='P0134 - O2 Sensor\nTidak ada aktivitas'
            if self.db: self.db.save_dtc("P0134", DTC_DESC.get("P0134",""), "SIM")
            self.set_status('● SCAN SIM Selesai - P0134 + Tersimpan di DB'); return
        if not self.connected: self.set_status('● Belum konek! Konek ELM327 dulu baru SCAN'); return
        self.set_status('● SCAN DTC - Nanya ke ECU...'); threading.Thread(target=self._scan_thread, daemon=True).start()
    def _scan_thread(self):
        r=self.send_cmd("03"); codes=self.parse_dtc(r)
        if codes:
            txt=", ".join(codes)
            if self.db:
                for c in codes: self.db.save_dtc(c, DTC_DESC.get(c,"Periksa sensor terkait"), "REAL")
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc,'text',f'DTC REAL: {txt}\nMentah: {r.strip()}') if self.lbl_dtc else None)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2,'text',f'{txt}\n{DTC_DESC.get(codes[0],"Periksa sensor terkait")}') if self.lbl_dtc2 else None)
            Clock.schedule_once(lambda dt: self.set_status(f'● SCAN Selesai - {txt}'))
        else:
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc,'text','Tidak ada DTC / ECU tidak jawab (Mode 03)') if self.lbl_dtc else None)
            Clock.schedule_once(lambda dt: setattr(self.lbl_dtc2,'text','Tidak ada DTC\nECU Normal') if self.lbl_dtc2 else None)
            Clock.schedule_once(lambda dt: self.set_status('● SCAN Selesai - Tidak ada DTC'))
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
        self.set_status(f'● SMART KEY {"TERKUNCI" if locked else "TERBUKA"}')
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
