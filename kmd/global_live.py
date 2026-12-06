"""Opt-in directory relay client and operator-provisioned HTTPS relay."""
import json, os, re, secrets, sqlite3, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from flask import Flask, request, jsonify
MODES={'DMR','D-Star','YSF','P25','NXDN','POCSAG','FM','Idle'}

def relay_request(action, payload):
    url=os.getenv('KMD_GLOBAL_URL','').rstrip('/')
    token=os.getenv('KMD_GLOBAL_TOKEN','')
    if urlsplit(url).scheme!='https' or not token: raise ValueError('Global Live relay not configured (HTTPS URL and station token required)')
    req=Request(url+'/v1/'+action,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
    with urlopen(req,timeout=5) as r: return json.loads(r.read(262144))

def create_relay(db_path, stations):
    app=Flask(__name__); app.config['MAX_CONTENT_LENGTH']=8192
    def db():
        c=sqlite3.connect(db_path,timeout=5); c.row_factory=sqlite3.Row
        c.executescript('CREATE TABLE IF NOT EXISTS presence(call TEXT PRIMARY KEY, mode TEXT, seen REAL); CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, sender TEXT, recipient TEXT, body TEXT, stamp REAL); CREATE TABLE IF NOT EXISTS limits(call TEXT PRIMARY KEY, stamp REAL);')
        return c
    @app.post('/v1/<action>')
    def handle(action):
        header=request.headers.get('Authorization',''); token=header[7:] if header.startswith('Bearer ') else ''
        st=next((s for s in stations if secrets.compare_digest(str(s['token']),token)),None)
        if not st: return jsonify(error='Unauthorized'),401
        p=request.get_json(silent=True) or {}; call=st['call']; now=time.time()
        if not isinstance(p,dict): return jsonify(error='Invalid payload'),400
        with db() as c:
            c.execute('DELETE FROM messages WHERE stamp<?',(now-86400*7,))
            if action=='poll':
                mode=p.get('mode','Idle'); mode=mode if isinstance(mode,str) and mode in MODES else 'Idle'
                c.execute('INSERT OR REPLACE INTO presence VALUES(?,?,?)',(call,mode,now))
                profiles={s['call']:s for s in stations}
                rows=[dict(call=r['call'],mode=r['mode'],country=profiles[r['call']]['country'],name=profiles[r['call']]['name']) for r in c.execute('SELECT * FROM presence WHERE seen>? ORDER BY call LIMIT 500',(now-90,)) if r['call'] in profiles]
                msgs=[dict(r) for r in c.execute('SELECT * FROM messages WHERE sender=? OR recipient=? ORDER BY id DESC LIMIT 100',(call,call))]
                return jsonify({'stations':rows,'messages':msgs,'self':call})
            if action=='send':
                dest=p.get('recipient'); body=p.get('body')
                if dest not in [s['call'] for s in stations] or dest==call or not isinstance(body,str) or not 1<=len(body.strip())<=500: return jsonify(error='Invalid recipient or message'),400
                c.execute('BEGIN IMMEDIATE') if not c.in_transaction else None
                last=c.execute('SELECT stamp FROM limits WHERE call=?',(call,)).fetchone()
                if last and now-last[0]<2: return jsonify(error='Wait before sending again'),429
                c.execute('INSERT OR REPLACE INTO limits VALUES(?,?)',(call,now))
                c.execute('INSERT INTO messages(sender,recipient,body,stamp) VALUES(?,?,?,?)',(call,dest,body.strip(),now)); return jsonify(ok=True)
            if action=='offline':
                c.execute('DELETE FROM presence WHERE call=?',(call,)); return jsonify(ok=True)
            return jsonify(error='Unknown action'),404
    return app

def relay_from_env():
    registry=json.loads(Path(os.environ['KMD_GLOBAL_REGISTRY']).read_text())
    if not isinstance(registry,list) or any(not re.fullmatch(r'[A-Z0-9/]{3,15}',s['call']) or not re.fullmatch(r'[A-Z]{2}',s['country']) or len(s['token'])<32 or not 1<=len(s['name'])<=60 for s in registry) or len({s['call'] for s in registry})!=len(registry) or len({s['token'] for s in registry})!=len(registry): raise ValueError('Invalid station registry')
    return create_relay(os.environ['KMD_GLOBAL_DB'],registry)
