"""Explicit local editing. Procedures only encode triggers and an ordered list of built-in opens."""
from windows_tools import plan,TOOLS,norm,banned,private,Denied
import re,json
def validate(title,text):
    title=norm(title)
    if not re.fullmatch(r'start [a-z][a-z0-9 -]{1,40}',title) or banned(title):raise ValueError('Use a trigger such as start writing.')
    if title[6:] in ('chrome','edge','calculator','notepad','file explorer','downloads','pictures','desktop','documents'):raise ValueError('Use a distinct workflow name.')
    steps=tuple(norm(s) for s in text.splitlines() if s.strip())
    if not 1<=len(steps)<=4:raise ValueError('Use one to four approved Open steps.')
    for line in steps:
        if not line.startswith('open '):raise ValueError('Use one Open action per line.')
        if banned(line) or not re.fullmatch(r'open [\w .()+-]{1,64}',line):raise ValueError('Use one local app or library name per line.')
    return steps

def open_book(parent,a):
    from widgets import QDialog,QVBoxLayout,button,label,row,QPlainTextEdit,QLineEdit,QComboBox,QMessageBox,note,Qt
    from PySide6.QtWidgets import QListWidget,QFileDialog
    d=QDialog(parent);d.setWindowTitle('JUDAS   ·   Saved memory');d.setFixedWidth(510)
    v=QVBoxLayout(d);v.setSpacing(9)
    v.addWidget(label('My notebook','section'))
    v.addWidget(note('Select a record to review or change it. Use Knowledge for a short excerpt you choose to paste. Keep secrets and private information out.'))
    items=QListWidget();items.setFixedHeight(115);v.addWidget(items)
    kind=QComboBox()
    for k in ('personal','project','episode','knowledge','procedure'):kind.addItem(k.title(),k)
    title=QLineEdit();title.setMaxLength(90);title.setPlaceholderText('Title or alias')
    v.addLayout(row(kind,title))
    body=QPlainTextEdit();body.setMaximumHeight(110);v.addWidget(body)
    help=note('');v.addWidget(help);records=[]
    def tips():
        help.setText('Use a title like start writing. Put one command per line, such as open Chrome and open Notepad on separate lines. Each run requires approval. If a step fails, the sequence stops.' if kind.currentData()=='procedure' else 'Use a project name or usual development project as title. Paste the full local folder path below.' if kind.currentData()=='project' else 'Use the same title and category to replace an entry. Export writes the selected entry in plain text. Recent summaries are read-only.')
    kind.currentIndexChanged.connect(tips);tips()
    def load(n):
        if n<0:return
        r=records[n];kind.setCurrentIndex(max(0,kind.findData(r['kind'])));title.setText(r['title']);body.setPlainText(r['text'])
        if r['kind']=='procedure':help.setText(f"Verified runs this revision   {r.get('runs',0)}    ·    Open actions only. Failures stop the sequence.")
    items.currentRowChanged.connect(load)
    def refresh():
        items.clear();records[:]=a.db.listing()
        for r in records:items.addItem(r['kind'].title()+'    /    '+r['title'])
        title.clear();body.clear();tips()
    def save():
        if a.perm.locked:return
        k=kind.currentData();n=title.text().strip();b=body.toPlainText().strip()
        try:
            if k=='procedure':
                n=norm(n);lines=validate(n,b);a.routine(lines);b='\n'.join(lines)
            if k=='project' and re.match('(?i)^c:',b):
                from files20 import allowed,Path
                if not allowed(Path(b)).is_dir():raise ValueError('Choose an existing project folder.')
            if not n or not b:raise ValueError('Include a title and content.')
            if QMessageBox.question(d,'Save on this PC?',f'Save or replace this {k} entry?\n\n{n}\n{b[:600]}',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            a.db.put(k,n,b);refresh()
        except Exception as e:QMessageBox.warning(d,'Could not save',str(e)[:160])
    def remove():
        if items.currentRow()<0:return
        if QMessageBox.question(d,'Delete memory','Forget this entry?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            a.db.forget(records[items.currentRow()]['id']);refresh()
    def export():
        if items.currentRow()<0 or a.perm.locked:return
        r=records[items.currentRow()]
        if QMessageBox.question(d,'Export this entry?', 'Save a readable JSON file in the local JUDAS data folder? Anyone with file access can read it.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        import uuid,bootstrap
        p=bootstrap.ROOT/'data'/('memory-'+uuid.uuid4().hex[:10]+'.json')
        with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,ensure_ascii=False)
        QMessageBox.information(d,'Saved',str(p))
    v.addLayout(row(button('New',refresh),button('Save',save,'mint'),button('Export',export),button('Delete',remove),None,button('Done',d.accept)))
    refresh();d.exec()
