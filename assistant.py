import asyncio, ctypes, os, re, sys, webbrowser
from pathlib import Path
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtCore import Qt, QTimer, QSettings, QPoint, QBuffer, QIODevice
from PySide6.QtGui import QCursor, QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QSystemTrayIcon, QMenu, QFormLayout, QMessageBox, QPlainTextEdit)
from arena_hotkeys import ArenaHotkeys
from shortcuts import DEFAULT, KEYS, MODIFIERS, load_keys, held_action
from core import Arena, SETS, rows, heat

ROOT='https://github.com/NMaass/levi907-mtga-draft-assistant'
LOG=Path(os.getenv('USERPROFILE',''))/'AppData/LocalLow/Wizards Of The Coast/MTGA/Player.log'
user=ctypes.windll.user32
user.GetForegroundWindow.restype=ctypes.c_void_p
user.GetWindowTextW.argtypes=[ctypes.c_void_p,ctypes.c_wchar_p,ctypes.c_int]
kernel=ctypes.windll.kernel32
user.GetWindowThreadProcessId.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
kernel.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
kernel.OpenProcess.restype=ctypes.c_void_p
kernel.QueryFullProcessImageNameW.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_ulong)]
kernel.CloseHandle.argtypes=[ctypes.c_void_p]

def foreground():
    hwnd=user.GetForegroundWindow()
    if not hwnd:
        return False
    pid=ctypes.c_ulong()
    user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
    handle=kernel.OpenProcess(0x1000,False,pid.value)  # query limited information
    if handle:
        try:
            path=ctypes.create_unicode_buffer(1024)
            size=ctypes.c_ulong(len(path))
            if kernel.QueryFullProcessImageNameW(handle,0,path,ctypes.byref(size)):
                return Path(path.value).name.lower()=='mtga.exe'
        finally:
            kernel.CloseHandle(handle)
    # Some installations restrict process queries.
    title=ctypes.create_unicode_buffer(512)
    user.GetWindowTextW(hwnd,title,512)
    return title.value.lower().strip() in ('mtga','mtg arena','magic: the gathering arena','mtgarena')

async def read_image(data):
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage.streams import InMemoryRandomAccessStream, DataWriter
    from winsdk.windows.globalization import Language
    stream=InMemoryRandomAccessStream()
    writer=DataWriter(stream)
    writer.write_bytes(data)
    await writer.store_async()
    writer.detach_stream()
    stream.seek(0)
    decoder=await BitmapDecoder.create_async(stream)
    bitmap=await decoder.get_software_bitmap_async()
    engine=OcrEngine.try_create_from_language(Language('en-US'))
    if not engine:
        raise RuntimeError('Install English OCR in Windows language settings.')
    result=await engine.recognize_async(bitmap)
    return [(line.text,line.words[0].bounding_rect.x,line.words[0].bounding_rect.y)
            for line in result.lines if line.words]

def identify(data,x,y,db):
    def clean(s):
        return re.sub('[^a-z0-9]','',s.lower())
    hits=[]
    for line,left,top in asyncio.run(read_image(data)):
        text=clean(line)
        for id,c in db.items():
            name=clean(c['name'])
            if not name or not text:
                continue
            score=SequenceMatcher(None,name,text[:len(name)]).ratio()
            if score>=.84 and len(text)<=len(name)+6:
                hits.append(((left-x)**2*.22+(top-y)**2+50000*(1-score),id))
    return min(hits)[1] if hits else None

class Panel(QWidget):
    def __init__(self):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus|Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedWidth(382)
        self.box=QVBoxLayout(self)
        self.box.setContentsMargins(21,17,21,17)
        self.box.setSpacing(9)
        self.setStyleSheet('background:#151c20;color:#f5f1e6')
    def clear(self):
        while self.box.count():
            self.box.takeAt(0).widget().deleteLater()
    def row(self,*cells,size=14,color='#f5f1e6',bold=False):
        w=QWidget()
        layout=QHBoxLayout(w)
        layout.setContentsMargins(0,0,0,0)
        for i,cell in enumerate(cells):
            label=QLabel(str(cell))
            label.setTextFormat(Qt.PlainText)
            label.setStyleSheet(f'color:{color};font-size:{size}px;font-weight:{600 if bold else 400}')
            if i:
                label.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
                label.setFixedWidth(91)
            else:
                label.setWordWrap(True)
            layout.addWidget(label,0 if i else 1)
        self.box.addWidget(w)
    def note(self,*texts):
        self.row(*texts,size=12,color='#afbfbd')
    def rule(self):
        line=QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet('background:#38454a')
        self.box.addWidget(line)
    def place(self,pos):
        self.adjustSize()
        screen=app.screenAt(pos) or app.primaryScreen()
        rect=screen.availableGeometry()
        x=pos.x()+48
        if x+self.width()>rect.right():
            x=pos.x()-self.width()-48
        self.move(max(rect.left(),x),max(rect.top(),min(rect.bottom()-self.height(),pos.y()-75)))
        self.show()

def summary(panel,arena,pair):
    _,nums,unknown=arena.pool(pair)
    panel.rule()
    panel.note('TWO-DROPS','REMOVAL','CHEAP')
    panel.row(f'{nums[0]} / 5',nums[1],nums[2],size=19,bold=True)
    if unknown:
        panel.note(f'{unknown} unrecognized picks excluded')

def card_view(panel,arena,card,pair):
    panel.clear()
    panel.note(f'{arena.mode.upper()}    /    {arena.code}   ·   17Lands',pair or 'Open')
    panel.row(card['name'],size=21,bold=True)
    panel.rule()
    panel.note('COLOR PAIR','GAMES','GIH WIN')
    for key,g,n,w in rows(card,pair):
        panel.row(key+('   •   Yours' if key==pair else ''),f'{g:,}',f'{w/n:.1%}' if n>=100 else '—',
                  color='#9de8ca' if key==pair else '#f5f1e6',bold=key==pair)
    if not card['stats']:
        panel.note('No game data for this card')
    panel.note('Win rate hidden below 100 games in hand')
    if arena.mode=='Draft':
        summary(panel,arena,pair)

def icon():
    pix=QPixmap(64,64)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor('#151c20'))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(2,2,60,60,14,14)
    p.setPen(QColor('#9de8ca'))
    p.setFont(QFont('Segoe UI',25,QFont.Bold))
    p.drawText(pix.rect(),Qt.AlignCenter,'7')
    p.end()
    return QIcon(pix)

class Controller:
    def __init__(self):
        self.arena=Arena()
        self.panel=Panel()
        self.dots=[]
        self.held=None
        self.future=None
        self.worker=ThreadPoolExecutor(1)
        self.file=None
        self.opponent=''
        self.settings=QSettings('Levi907','Draft Assistant')
        self.keys,self.modifier=load_keys(self.settings)
        self.colors=self.settings.value('colors','')
        self.tray=QSystemTrayIcon(icon())
        self.tray.setToolTip("Levi907's MTGA Draft Assistant")
        self.menu=QMenu()
        self.menu.addAction('Colors and shortcuts',self.options)
        self.menu.addAction('Paste open decklist',self.decklist)
        self.menu.addAction('Send public feedback',lambda:webbrowser.open(ROOT+'/issues/new?template=feedback.yml'))
        self.menu.addAction('17Lands public datasets',lambda:webbrowser.open('https://www.17lands.com/public_datasets'))
        self.menu.addAction('Quit',app.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.show()
        self.hotkeys=ArenaHotkeys()
        self.hotkeys.activated.connect(self.on_alt)
        app.aboutToQuit.connect(self.hotkeys.clear)
        self.tick=QTimer()
        self.tick.timeout.connect(self.poll)
        self.tick.start(35)
        self.tail=QTimer()
        self.tail.timeout.connect(self.read)
        self.tail.start(400)
        self.read()

    def decklist(self):
        self.deckwin=QWidget()
        self.deckwin.setWindowTitle("Opponent's open decklist")
        layout=QVBoxLayout(self.deckwin)
        layout.addWidget(QLabel('Paste a public list. Clear the text and save to remove it.'))
        editor=QPlainTextEdit()
        editor.setPlainText(self.opponent)
        editor.setPlaceholderText('4 Card name')
        layout.addWidget(editor)
        save=QPushButton('Keep until exit')
        def apply():
            self.opponent=editor.toPlainText().strip()
            self.deckwin.close()
        save.clicked.connect(apply)
        layout.addWidget(save)
        self.deckwin.show()

    def options(self):
        self.win=QWidget()
        self.win.setWindowTitle("Levi907  /  Draft preferences")
        form=QFormLayout(self.win)
        combo=QComboBox()
        combo.addItems(['Auto','WU','WB','WR','WG','UB','UR','UG','BR','BG','RG'])
        combo.setCurrentText(self.colors or 'Auto')
        form.addRow('Count cards in',combo)
        modifier=QComboBox()
        modifier.addItems(list(MODIFIERS))
        modifier.setCurrentText(self.modifier)
        form.addRow('Hold with',modifier)
        fields=[]
        for name,k in zip(('Inspect','Pack heat','Pool','Wheel / opponent'),self.keys):
            field=QComboBox()
            field.addItems(list(KEYS))
            field.setCurrentText(k)
            fields.append(field)
            form.addRow(name,field)
        reset=QPushButton('Restore Alt+A / S / B / D')
        def defaults():
            modifier.setCurrentText('Alt')
            for field,k in zip(fields,DEFAULT):
                field.setCurrentText(k)
        reset.clicked.connect(defaults)
        form.addRow(reset)
        save=QPushButton('Save')
        def apply():
            keys=tuple(f.currentText() for f in fields)
            if len(set(keys))!=4:
                QMessageBox.warning(self.win,'Shortcuts','Choose four different keys.')
                return
            self.keys=keys
            self.modifier=modifier.currentText()
            self.colors=combo.currentText() if combo.currentIndex() else ''
            self.settings.setValue('shortcutsV2',','.join(keys))
            self.settings.setValue('modifier',self.modifier)
            self.settings.setValue('colors',self.colors)
            self.win.close()
        save.clicked.connect(apply)
        form.addRow(save)
        self.win.show()

    def read(self):
        try:
            st=LOG.stat()
            if not self.file or self.file.tell()>st.st_size or os.fstat(self.file.fileno()).st_ino!=st.st_ino:
                if self.file:
                    self.file.close()
                self.file=LOG.open('rb')
                self.arena=Arena()
            for _ in range(4000):
                pos=self.file.tell()
                line=self.file.readline()
                if not line.endswith(b'\n'):
                    self.file.seek(pos)
                    break
                self.arena.line(line.decode('utf8','replace'))
        except OSError:
            self.file=None

    def on_alt(self, action):
        # A queued notification can arrive just after switching windows.
        if self.modifier=='Alt' and foreground():
            self.set_action(action)

    def set_action(self, key):
        if key!=self.held:
            self.decktext=None
            self.held=key
            self.panel.hide()
            for dot in self.dots:
                dot.close()
            self.dots=[]
            self.future=None
            if key is not None:
                self.open(key)

    def poll(self):
        pressed=lambda k:user.GetAsyncKeyState(k)&0x8000
        if self.modifier=='Alt':
            active=foreground()
            requested=self.keys if active else ()
            if requested!=self.hotkeys.requested:
                self.hotkeys.configure(requested)
                conflicts=[k for k in requested if KEYS[k] not in self.hotkeys.bound.values()]
                hint="Levi907's MTGA Draft Assistant"
                if conflicts:
                    hint+=' — Windows could not reserve '+', '.join('Alt+'+k for k in conflicts)
                self.tray.setToolTip(hint)
            # Also handle held keys on focus change or a registration conflict.
            key=held_action(self.keys,self.modifier,pressed,lambda:active)
        else:
            if self.hotkeys.requested:
                self.hotkeys.clear()
            key=held_action(self.keys,self.modifier,pressed,foreground)
        self.set_action(key)
        if key==3 and self.arena.mode=='Match' and getattr(self,'decktext',None) and self.opponent and self.panel.isVisible():
            scroll=self.decktext.verticalScrollBar()
            scroll.setValue(scroll.value()+int(bool(pressed(40)))-int(bool(pressed(38))))
        if self.future and self.future.done():
            job,self.future=self.future,None
            try:
                result=job.result()
            except Exception:
                self.message('Windows OCR unavailable','Check the English language pack.')
                return
            if key==1:
                for x,y,c in result:
                    dot=QLabel(None, self.panel.windowFlags())
                    dot.setAttribute(Qt.WA_ShowWithoutActivating)
                    dot.setAttribute(Qt.WA_TranslucentBackground)
                    dot.setFixedSize(18,18)
                    pm=QPixmap(18,18)
                    pm.fill(Qt.transparent)
                    p=QPainter(pm)
                    p.setRenderHint(QPainter.Antialiasing)
                    p.setBrush(QColor(c))
                    p.drawEllipse(1,1,15,15)
                    p.end()
                    dot.setPixmap(pm)
                    dot.move(x-9,y-9)
                    dot.show()
                    self.dots.append(dot)
                if not result:
                    self.message('No titles recognized','Wait for the pack to settle and try again.')
            elif result and self.arena.code in SETS and result in SETS[self.arena.code]:
                card_view(self.panel,self.arena,SETS[self.arena.code][result],self.pair)
                self.panel.place(self.pos)
            else:
                self.message('No card recognized','Hover until the enlarged title appears.')

    def message(self,title,note):
        self.panel.clear()
        self.panel.row(title,size=18,bold=True)
        self.panel.note(note)
        self.panel.place(self.pos)

    def open(self,key):
        a=self.arena
        self.pos=QCursor.pos()
        self.pair=a.pool(self.colors)[0]
        if a.mode=='Match' and key==3:
            if not self.opponent:
                self.message('No open decklist','Right-click the tray icon to paste a public list.')
                return
            self.panel.clear()
            self.panel.row('Opponent', 'Pasted list',size=18,bold=True)
            text=QPlainTextEdit()
            text.setReadOnly(True)
            text.setPlainText(self.opponent)
            text.setStyleSheet('border:0;font-size:14px')
            text.setFixedHeight(min(510,(app.screenAt(self.pos) or app.primaryScreen()).availableGeometry().height()-150))
            self.panel.box.addWidget(text)
            self.panel.place(self.pos)
            self.decktext=text
            return
        if a.mode=='Idle' or not a.code:
            self.message('Waiting for a supported draft','Enable Detailed Logs in Arena. Supports FRA and TRK.')
            return
        if a.mode=='Match' and key!=0:
            prefix='' if self.modifier=='None' else self.modifier+' + '
            self.message('In game','Hold '+prefix+self.keys[0]+' to inspect a card from the last draft.')
            return
        db=SETS[a.code]
        if key==2:
            self.panel.clear()
            self.panel.row('Draft pool',self.pair or 'Open',size=20,bold=True)
            summary(self.panel,a,self.pair)
            self.panel.note('Pinned colors' if self.colors else 'Estimated colors   ·   Change in tray')
            self.panel.place(self.pos)
        elif key==3:
            self.panel.clear()
            self.panel.row('Gone since last pass',size=19,bold=True)
            if not a.missing:
                self.panel.note('No returning pack to compare yet.')
            for id in a.missing:
                card=db.get(id,{})
                self.panel.row(card.get('name','Unknown'),card.get('colors',''),card.get('rarity',''))
            self.panel.place(self.pos)
        else:
            screen=app.screenAt(self.pos) or app.primaryScreen()
            origin=screen.geometry().topLeft()
            local=self.pos-origin
            pix=screen.grabWindow(0)
            scale=pix.width()/screen.geometry().width()
            buffer=QBuffer()
            buffer.open(QIODevice.WriteOnly)
            pix.save(buffer,'PNG')
            data=bytes(buffer.data())
            if key==0:
                self.future=self.worker.submit(identify,data,local.x()*scale,local.y()*scale,db)
            else:
                pack={id:db[id] for id in a.pack if id in db}
                def locate():
                    dots=[]
                    for line,x,y in asyncio.run(read_image(data)):
                        for c in pack.values():
                            if line.casefold().startswith(c['name'].casefold()):
                                dots.append((origin.x()+int(x/scale)-9,origin.y()+int(y/scale)+7,heat(c,db)))
                                break
                    return dots
                self.future=self.worker.submit(locate)

if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setFont(QFont('Segoe UI',10))
    if '--test' in sys.argv:
        a=Arena()
        a.mode='Draft'
        a.code='FRA'
        a.picks={(1,1):['106226']}
        p=Panel()
        card_view(p,a,SETS['FRA']['106226'],'WU')
        p.adjustSize()
        assert p.grab().save('preview.png')
        test=QPixmap(420,100)
        test.fill(Qt.white)
        painter=QPainter(test)
        painter.setFont(QFont('Arial',22))
        painter.drawText(test.rect(),Qt.AlignCenter,'Academic Ascent')
        painter.end()
        buf=QBuffer()
        buf.open(QIODevice.WriteOnly)
        test.save(buf,'PNG')
        control=Controller()
        # Exercise Windows registration, native Qt dispatch and cleanup without Arena.
        from arena_hotkeys import BASE_ID, MOD_ALT, WM_HOTKEY
        from ctypes import wintypes
        control.tick.stop()
        control.hotkeys.configure(DEFAULT)
        assert len(control.hotkeys.bound)==4
        received=[]
        control.hotkeys.activated.connect(received.append)
        user.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        for index,key in enumerate(DEFAULT):
            user.SendMessageW(control.hotkeys.hwnd,WM_HOTKEY,BASE_ID+index,(KEYS[key]<<16)|MOD_ALT)
        assert received==[0,1,2,3], received
        control.hotkeys.clear()
        assert not control.hotkeys.bound
        control.options()
        assert [f.currentText() for f in control.win.findChildren(QComboBox)][-4:]==list(control.keys)
        control.win.close()
        foreground()
        assert control.worker.submit(identify,bytes(buf.data()),80,60,SETS['FRA']).result()=='106226'
        control.arena=a
        control.open(2)
        control.panel.hide()
        a.mode='Match'
        control.opponent='4 Academic Ascent'
        control.open(3)
        assert control.decktext.toPlainText()==control.opponent
        control.tray.hide()
    else:
        control=Controller()
        sys.exit(app.exec())
