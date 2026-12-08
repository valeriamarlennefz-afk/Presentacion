"""Vivi Live: server-rendered, code-based multiplayer quiz. No client scripts."""
import os, json, sqlite3, secrets, time, re, io
import qrcode
from pathlib import Path
from contextlib import contextmanager
from flask import Flask, request, session, redirect, url_for, render_template, abort, send_file, send_from_directory

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)
# Enable only behind a single trusted hosting proxy (configured in render.yaml).
if os.environ.get('TRUST_PROXY','false').lower() == 'true':
 from werkzeug.middleware.proxy_fix import ProxyFix
 app.wsgi_app = ProxyFix(app.wsgi_app, x_for=0, x_proto=1, x_host=0, x_port=0, x_prefix=0)
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
 SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
 SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE','false').lower() == 'true',
 MAX_CONTENT_LENGTH=16*1024)
DATABASE = os.environ.get('DATABASE_PATH', str(ROOT/'rooms.sqlite3'))
QUESTIONS = json.loads((ROOT/'questions.json').read_text(encoding='utf-8'))
TTL = 3*60*60
MAX_PLAYERS = 50

def init_db():
 Path(DATABASE).parent.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(DATABASE) as db:
  db.execute('PRAGMA journal_mode=WAL')
  db.executescript('''
  CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, host TEXT NOT NULL, created REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'lobby', q INTEGER NOT NULL DEFAULT -1, deadline REAL, duration INTEGER NOT NULL DEFAULT 30);
  CREATE TABLE IF NOT EXISTS players(id TEXT PRIMARY KEY, room TEXT NOT NULL, name TEXT NOT NULL,
    score INTEGER NOT NULL DEFAULT 0, joined REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS answers(room TEXT NOT NULL, player TEXT NOT NULL, q INTEGER NOT NULL,
    choice INTEGER NOT NULL, points INTEGER NOT NULL, received REAL NOT NULL,
    PRIMARY KEY(room,player,q));
  CREATE INDEX IF NOT EXISTS player_room ON players(room);
  ''')

@contextmanager
def database():
 db=sqlite3.connect(DATABASE,timeout=15,isolation_level=None)
 db.row_factory=sqlite3.Row
 try:
  db.execute('BEGIN IMMEDIATE')
  yield db
  db.commit()
 except Exception:
  db.rollback();raise
 finally:db.close()

@app.before_request
def identity_and_csrf():
 if 'sid' not in session:session['sid']=secrets.token_urlsafe(24)
 if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(24)
 if request.method=='POST':
  token=request.form.get('csrf','')
  if not secrets.compare_digest(token,session['csrf']):abort(400,'Recarga la página e inténtalo de nuevo.')

@app.after_request
def security_headers(response):
 response.headers['Cache-Control']='no-store'
 response.headers['X-Content-Type-Options']='nosniff'
 response.headers['Referrer-Policy']='same-origin'
 response.headers['Content-Security-Policy']="default-src 'self'; script-src 'none'; style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
 return response

def page(template,**kw):
 return render_template(template,csrf=session['csrf'],**kw)

def room_state(db,code):
 room=db.execute('SELECT * FROM rooms WHERE code=?',(code,)).fetchone()
 if room is None:abort(404,'La sala no existe. Revisa el código.')
 if time.time()-room['created']>TTL:abort(410,'La sala caducó. Crea otra para volver a jugar.')
 if room['status']=='question' and time.time()>=room['deadline']:
  db.execute("UPDATE rooms SET status='reveal' WHERE code=?",(code,))
  room=db.execute('SELECT * FROM rooms WHERE code=?',(code,)).fetchone()
 return room

def player_id(code):return session.get('players',{}).get(code)

def counts(db,code,q):
 return [db.execute('SELECT count(*) FROM answers WHERE room=? AND q=? AND choice=?',(code,q,j)).fetchone()[0] for j in range(4)]

@app.route('/')
def home():
 code=request.args.get('code','')
 if not re.fullmatch(r'\d{6}',code):code=''
 return page('home.html',error=None,code=code)

@app.route('/presentacion/')
def presentation():return send_from_directory(ROOT/'presentation','index.html')

@app.route('/presentacion/assets/<path:filename>')
def presentation_asset(filename):return send_from_directory(ROOT/'presentation/assets',filename)

@app.route('/host/<code>/qr.png')
def room_qr(code):
 with database() as db:
  room=room_state(db,code)
  if room['host']!=session['sid']:abort(403)
 payload=url_for('home',code=code,_external=True)
 qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=9,border=4)
 qr.add_data(payload);qr.make(fit=True)
 image=qr.make_image(fill_color='black',back_color='white')
 buffer=io.BytesIO();image.save(buffer,format='PNG');buffer.seek(0)
 return send_file(buffer,mimetype='image/png',download_name=f'sala-{code}.png')

@app.route('/create',methods=['POST'])
def create():
 try:duration=int(request.form.get('duration','30'))
 except ValueError:duration=30
 if duration not in [15,30,45,60]:duration=30
 with database() as db:
  expired=[r[0] for r in db.execute('SELECT code FROM rooms WHERE created<?',(time.time()-TTL,))]
  for code in expired:
   db.execute('DELETE FROM answers WHERE room=?',(code,));db.execute('DELETE FROM players WHERE room=?',(code,));db.execute('DELETE FROM rooms WHERE code=?',(code,))
  if db.execute('SELECT count(*) FROM rooms').fetchone()[0]>=200:abort(429,'Hay demasiadas salas activas. Inténtalo más tarde.')
  for _ in range(20):
   code=f'{secrets.randbelow(1000000):06d}'
   if not db.execute('SELECT 1 FROM rooms WHERE code=?',(code,)).fetchone():break
  else:abort(503)
  db.execute('INSERT INTO rooms(code,host,created,duration) VALUES(?,?,?,?)',(code,session['sid'],time.time(),duration))
 return redirect(url_for('host',code=code))

@app.route('/join',methods=['POST'])
def join():
 code=request.form.get('code','').strip();name=request.form.get('name','').strip()
 if not re.fullmatch(r'\d{6}',code):return page('home.html',error='El código tiene 6 números.',code=code),400
 if not 1<=len(name)<=24 or any(ord(c)<32 for c in name):return page('home.html',error='Usa un apodo de 1 a 24 caracteres.',code=code),400
 with database() as db:
  room=room_state(db,code)
  pid=player_id(code)
  if pid and db.execute('SELECT 1 FROM players WHERE id=? AND room=?',(pid,code)).fetchone():return redirect(url_for('play',code=code))
  if room['status']!='lobby':return page('home.html',error='La partida ya comenzó. Pide al anfitrión que cree otra sala.',code=code),409
  if db.execute('SELECT count(*) FROM players WHERE room=?',(code,)).fetchone()[0]>=MAX_PLAYERS:return page('home.html',error='La sala llegó a 50 participantes.',code=code),409
  if db.execute('SELECT 1 FROM players WHERE room=? AND name=? COLLATE NOCASE',(code,name)).fetchone():return page('home.html',error='Ese apodo ya existe en la sala. Elige otro.',code=code),409
  pid=secrets.token_urlsafe(24)
  db.execute('INSERT INTO players(id,room,name,joined) VALUES(?,?,?,?)',(pid,code,name,time.time()))
  mapping=dict(session.get('players',{}));mapping[code]=pid;session['players']=mapping
 return redirect(url_for('play',code=code))

@app.route('/host/<code>')
def host(code):
 with database() as db:
  room=room_state(db,code)
  if room['host']!=session['sid']:abort(403,'Esta pantalla pertenece al anfitrión.')
  players=[dict(p) for p in db.execute('SELECT name,score FROM players WHERE room=? ORDER BY score DESC,joined ASC',(code,))]
  question=QUESTIONS[room['q']] if room['q']>=0 else None
  answer_count=db.execute('SELECT count(*) FROM answers WHERE room=? AND q=?',(code,room['q'])).fetchone()[0]
  tally=counts(db,code,room['q'])
  remaining=max(0,int(room['deadline']-time.time()+.99)) if room['deadline'] else 0
 return page('host.html',room=dict(room),players=players,question=question,answer_count=answer_count,
             tally=tally,remaining=remaining,total=len(QUESTIONS),refresh=room['status']!='finished',join_url=request.url_root)

@app.route('/host/<code>/control',methods=['POST'])
def control(code):
 action=request.form.get('action','')
 with database() as db:
  room=room_state(db,code)
  if room['host']!=session['sid']:abort(403)
  if action=='start' and room['status']=='lobby':
   if db.execute('SELECT count(*) FROM players WHERE room=?',(code,)).fetchone()[0]==0:abort(409,'Espera a que se una al menos una persona.')
   db.execute("UPDATE rooms SET status='question',q=0,deadline=? WHERE code=?",(time.time()+room['duration'],code))
  elif action=='reveal' and room['status']=='question':db.execute("UPDATE rooms SET status='reveal' WHERE code=?",(code,))
  elif action=='next' and room['status']=='reveal':
   if room['q']+1>=len(QUESTIONS):db.execute("UPDATE rooms SET status='finished',deadline=NULL WHERE code=?",(code,))
   else:db.execute("UPDATE rooms SET status='question',q=q+1,deadline=? WHERE code=?",(time.time()+room['duration'],code))
  elif action=='finish' and room['status'] in ['question','reveal']:db.execute("UPDATE rooms SET status='finished',deadline=NULL WHERE code=?",(code,))
 return redirect(url_for('host',code=code))

@app.route('/play/<code>')
def play(code):
 with database() as db:
  room=room_state(db,code);pid=player_id(code)
  if not pid:return redirect(url_for('home'))
  player=db.execute('SELECT * FROM players WHERE id=? AND room=?',(pid,code)).fetchone()
  if not player:return redirect(url_for('home'))
  question=QUESTIONS[room['q']] if room['q']>=0 else None
  answer=db.execute('SELECT * FROM answers WHERE room=? AND player=? AND q=?',(code,pid,room['q'])).fetchone()
  leaders=[dict(p) for p in db.execute('SELECT name,score FROM players WHERE room=? ORDER BY score DESC,joined ASC',(code,))]
  remaining=max(0,int(room['deadline']-time.time()+.99)) if room['deadline'] else 0
  rank=next((i+1 for i,p in enumerate(leaders) if p['name']==player['name']),None)
 return page('play.html',room=dict(room),player=dict(player),question=question,answer=dict(answer) if answer else None,
             leaders=leaders,remaining=remaining,total=len(QUESTIONS),rank=rank,refresh=room['status']!='finished')

@app.route('/play/<code>/answer',methods=['POST'])
def answer(code):
 try:choice=int(request.form.get('choice','-1'));q=int(request.form.get('q','-1'))
 except ValueError:abort(400)
 if choice not in range(4):abort(400)
 with database() as db:
  room=room_state(db,code);pid=player_id(code)
  if not pid or not db.execute('SELECT 1 FROM players WHERE id=? AND room=?',(pid,code)).fetchone():abort(403)
  if room['status']!='question' or room['q']!=q:return redirect(url_for('play',code=code))
  now=time.time()
  correct=choice==QUESTIONS[q]['correct']
  points=500+int(500*max(0,min(1,(room['deadline']-now)/room['duration']))) if correct else 0
  cur=db.execute('INSERT OR IGNORE INTO answers(room,player,q,choice,points,received) VALUES(?,?,?,?,?,?)',(code,pid,q,choice,points,now))
  if cur.rowcount:db.execute('UPDATE players SET score=score+? WHERE id=?',(points,pid))
 return redirect(url_for('play',code=code))

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(410)
@app.errorhandler(429)
def friendly_error(error):return page('error.html',message=error.description,refresh=False),error.code

init_db()
if __name__=='__main__':
 app.run(host='127.0.0.1',port=int(os.environ.get('PORT','5000')),debug=False)
