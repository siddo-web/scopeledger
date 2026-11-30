"""Domain validation and transactional persistence. Monetary amounts are integer cents."""
import sqlite3
from pathlib import Path
from decimal import Decimal, InvalidOperation
from contextlib import contextmanager

class Invalid(ValueError): pass
class Missing(ValueError): pass
class Conflict(ValueError): pass

TRANSITIONS={'draft':{'submitted'},'submitted':{'approved','rejected'},'approved':set(),'rejected':set()}

def clean(value, name, limit=120, required=True):
    if not isinstance(value,str): raise Invalid(f'{name} must be text.')
    value=value.strip()
    if (required and not value) or len(value)>limit: raise Invalid(f'{name} must contain {1 if required else 0}–{limit} characters.')
    return value

def money(value, name):
    if isinstance(value,bool) or not isinstance(value,(str,int,float)): raise Invalid(f'{name} must be a decimal amount.')
    try:
        n=Decimal(str(value))
        if not n.is_finite() or n<0 or n>10000000 or n*100 != (n*100).to_integral_value(): raise Invalid(f'{name} must be between 0 and 10,000,000 with at most two decimal places.')
        return int(n*100)
    except InvalidOperation: raise Invalid(f'{name} is not a valid amount.')

def hours(value):
    if isinstance(value,bool) or not isinstance(value,int) or not 1<=value<=10000: raise Invalid('Hours must be a whole number between 1 and 10,000.')
    return value

class Store:
    def __init__(self,path): self.path=str(path)
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=5); db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA foreign_keys=ON')
            with db: yield db
        finally: db.close()
    def init(self,seed=False):
        with self.connect() as db:
            db.executescript(Path(__file__).with_name('schema.sql').read_text())
            if seed and not db.execute('SELECT 1 FROM projects LIMIT 1').fetchone():
                db.execute("INSERT INTO projects(name,client,budget) VALUES ('Harbor Commerce','Harbor & Co.',840000),('Northline website','Northline Studio',520000)")
                for title,desc,h,r,s in [('Product comparison module','Add a comparison table to product detail pages.',12,7500,'approved'),('Wholesale pricing rules','Introduce account-level pricing tiers.',18,7500,'submitted'),('Checkout copy revisions','Update checkout messaging and validation copy.',4,7500,'draft'),('Custom returns portal','Separate portal for managing returns.',20,7500,'rejected')]:
                    cur=db.execute('INSERT INTO requests(project_id,title,description,hours,rate,status) VALUES (1,?,?,?,?,?)',(title,desc,h,r,s))
                    db.execute('INSERT INTO events(request_id,action,note) VALUES (?,?,?)',(cur.lastrowid,'draft','Sample request created.'))
                    if s!='draft': db.execute('INSERT INTO events(request_id,action,note) VALUES (?,?,?)',(cur.lastrowid,'submitted','Sample submission.'))
                    if s in ('approved','rejected'): db.execute('INSERT INTO events(request_id,action,note) VALUES (?,?,?)',(cur.lastrowid,s,'Sample decision.'))
    def projects(self):
        with self.connect() as db:
            return [dict(x) for x in db.execute('SELECT * FROM projects ORDER BY id')]
    def create_project(self,data):
        vals=(clean(data.get('name'),'Project name'),clean(data.get('client'),'Client'),money(data.get('budget'),'Budget'))
        with self.connect() as db:
            i=db.execute('INSERT INTO projects(name,client,budget) VALUES (?,?,?)',vals).lastrowid
            return dict(db.execute('SELECT * FROM projects WHERE id=?',(i,)).fetchone())
    def project(self,i):
        with self.connect() as db:
            p=db.execute('SELECT * FROM projects WHERE id=?',(i,)).fetchone()
            if not p: raise Missing('Project not found.')
            rs=[dict(x) for x in db.execute('SELECT *, hours*rate AS cost FROM requests WHERE project_id=? ORDER BY id DESC',(i,))]
            for r in rs: r['events']=[dict(x) for x in db.execute('SELECT action,note,created FROM events WHERE request_id=? ORDER BY id',(r['id'],))]
            return {'project':dict(p),'requests':rs,'summary':{'approved':sum(r['cost'] for r in rs if r['status']=='approved'),'pending':sum(r['cost'] for r in rs if r['status']=='submitted'),'draft':sum(r['cost'] for r in rs if r['status']=='draft')}}
    def create_request(self,i,data):
        vals=(clean(data.get('title'),'Title'),clean(data.get('description',''),'Description',2000),hours(data.get('hours')),money(data.get('rate'),'Hourly rate'))
        with self.connect() as db:
            if not db.execute('SELECT 1 FROM projects WHERE id=?',(i,)).fetchone(): raise Missing('Project not found.')
            rid=db.execute('INSERT INTO requests(project_id,title,description,hours,rate) VALUES (?,?,?,?,?)',(i,*vals)).lastrowid
            db.execute('INSERT INTO events(request_id,action) VALUES (?,?)',(rid,'draft'))
            return {'id':rid}
    def transition(self,i,data):
        status=clean(data.get('status'),'Status',20); note=clean(data.get('note',''),'Note',500,False)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            r=db.execute('SELECT status FROM requests WHERE id=?',(i,)).fetchone()
            if not r: raise Missing('Request not found.')
            if status not in TRANSITIONS[r['status']]: raise Conflict('This status transition is not allowed.')
            db.execute('UPDATE requests SET status=? WHERE id=?',(status,i))
            db.execute('INSERT INTO events(request_id,action,note) VALUES (?,?,?)',(i,status,note))
            return {'id':i,'status':status}
