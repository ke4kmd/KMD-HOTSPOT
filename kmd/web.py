"""Authenticated LAN dashboard for KMD HOTSPOT SOFTWARE."""
import copy
import json
import os
import re
import secrets
import subprocess
import time
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .config import (load, save, validate, public, activate, Invalid, MODES, DMR_NETWORKS,
                     PROFILE_ID)

ROOT=Path(__file__).resolve().parent.parent
FAILED={}

def create_app(testing=False):
    app=Flask(__name__,template_folder=str(ROOT/'templates'),static_folder=str(ROOT/'static'))
    keyfile=Path(os.getenv('KMD_SECRET_FILE','/var/lib/kmd-hotspot/session.key'))
    if keyfile.exists(): key=keyfile.read_text().strip()
    elif testing: key='test-secret-key-do-not-use'
    else: raise RuntimeError(f'Missing {keyfile}; run install.sh to generate a persistent secret')
    app.secret_key=key
    app.config.update(TESTING=testing,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict',
                      MAX_CONTENT_LENGTH=32768,SESSION_COOKIE_SECURE=os.getenv('KMD_HTTPS')=='1')

    from .recovery import Recovery
    recovery=Recovery()

    def csrf():
        if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(32)
        return session['csrf']

    @app.before_request
    def protect():
        if request.method in ('POST','PUT','PATCH','DELETE'):
            token=request.headers.get('X-CSRF-Token') or request.form.get('csrf','')
            if not secrets.compare_digest(token, csrf()):
                return jsonify(error='CSRF token missing or invalid'),403

    def auth_version(c):
        import hmac
        return hmac.new(key.encode(),c['password_hash'].encode(),'sha256').hexdigest()

    def require_auth(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            config = load() if session.get('auth') else None
            if config is None or session.get('auth_version') != auth_version(config):
                if request.path.startswith('/api/'): return jsonify(error='Sign in required'),401
                return redirect(url_for('login'))
            if config.get('must_change_password', True) and request.endpoint not in ('setup_password', 'password', 'logout'):
                if request.path.startswith('/api/'):
                    return jsonify(error='Set a new dashboard password before using the hotspot'), 403
                return redirect(url_for('setup_password'))
            return fn(*args,**kwargs)
        return wrapped

    def command(*args):
        binary=os.getenv('KMD_CTL','/usr/local/sbin/kmd-radioctl')
        try:
            r=subprocess.run(['sudo','-n',binary,*args],capture_output=True,text=True,timeout=120,check=False)
            payload=json.loads(r.stdout)
            if r.returncode: return {'ok':False,'error':payload.get('error','Radio command failed')}
            return payload
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
            return {'ok':False,'error':'Radio helper unavailable: '+str(exc)[:150]}

    def json_data():
        data=request.get_json(silent=True)
        if not isinstance(data,dict): raise Invalid('Expected JSON object')
        return data

    def update(fn):
        original=load(); c=copy.deepcopy(original)
        result=fn(c)
        validate(c,strict=False)
        c['updated']=datetime.now(timezone.utc).isoformat()
        save(c)
        return jsonify(ok=True,config=public(c),message=result or 'Saved; press Apply to update radio services')

    @app.errorhandler(Invalid)
    @app.errorhandler(ValueError)
    @app.errorhandler(TypeError)
    def invalid(exc): return jsonify(error=str(exc)[:200]),400

    @app.route('/login',methods=['GET','POST'])
    def login():
        token=csrf(); error=''
        if request.method=='POST':
            ip=request.remote_addr or 'unknown'; now=time.monotonic()
            failures=[t for t in FAILED.get(ip,[]) if now-t < 300]
            if len(failures)>=8: return render_template('login.html',error='Too many attempts. Try again in 5 minutes.',csrf=token),429
            c=load()
            if request.form.get('username')=='pi-star' and check_password_hash(c['password_hash'],request.form.get('password','')):
                FAILED.pop(ip,None)
                session.clear(); session['auth']=True; session['auth_version']=auth_version(c); csrf()
                return redirect('/')
            failures.append(now);FAILED[ip]=failures
            error='Incorrect username or password'
        return render_template('login.html',error=error,csrf=token)

    @app.route('/setup-password', methods=['GET', 'POST'])
    @require_auth
    def setup_password():
        config = load()
        if not config.get('must_change_password', True):
            return redirect(url_for('index'))
        error = ''
        if request.method == 'POST':
            new = request.form.get('new', '')
            if not 12 <= len(new) <= 256 or new != request.form.get('confirm'):
                error = 'Enter matching passwords of 12 to 256 characters.'
            elif check_password_hash(config['password_hash'], new):
                error = 'Choose a different password.'
            else:
                config['password_hash'] = generate_password_hash(new)
                config['must_change_password'] = False
                save(config)
                session.clear()
                return redirect(url_for('login'))
        return render_template('setup-password.html', csrf=csrf(), error=error)

    @app.route('/forgot-password',methods=['GET','POST'])
    def forgot_password():
        message=''
        if request.method=='POST':
            if request.is_secure or os.getenv('KMD_HTTPS')=='1':
                recovery.request(request.form.get('email',''),load()['password_hash'])
            message='If recovery is configured and the email matches, instructions will be sent. Use the configured HTTPS address.'
        return render_template('recovery.html',csrf=csrf(),message=message,reset=False)

    @app.route('/reset-password',methods=['GET','POST'])
    def reset_password():
        message=''
        if request.method=='POST':
            if not (request.is_secure or os.getenv('KMD_HTTPS')=='1'):
                message='Use the configured HTTPS address.'
            else:
                new=request.form.get('password',''); c=load()
                if not 12<=len(new)<=256 or new!=request.form.get('confirm',''):
                    message='Use matching passwords of 12 to 256 characters.'
                else:
                    def change():
                        latest=load()
                        if latest['password_hash']!=c['password_hash']: raise Invalid('Password changed; request a new code')
                        latest['password_hash']=generate_password_hash(new); latest['must_change_password']=False; save(latest)
                    if recovery.consume(request.form.get('code',''),c['password_hash'],change):
                        session.clear(); return redirect(url_for('login'))
                    message='Invalid or expired code. Request a new code.'
        return render_template('recovery.html',csrf=csrf(),message=message,reset=True)

    @app.route('/logout',methods=['POST'])
    @require_auth
    def logout(): session.clear(); return redirect('/login')

    @app.route('/')
    @require_auth
    def index(): return render_template('index.html',csrf=csrf(),initial=public(load()),modes=MODES,networks=DMR_NETWORKS)

    @app.get('/api/global-live/local')
    @require_auth
    def local_presence():
        from urllib.request import urlopen
        settings=load()
        if not settings.get('callsign'):
            return jsonify(message='Enter your callsign in Configuration to list this hotspot.')
        try:
            with urlopen('https://deb.debian.org/',timeout=3) as response:
                online=response.status==200
        except OSError:
            online=False
        if not online:
            return jsonify(message='Internet connection unconfirmed.')
        return jsonify(call=settings['callsign'], mode='Idle', message='Internet connected. Local preview lists this hotspot. Go online to use a configured shared relay.')

    @app.route('/api/global-live/<action>',methods=['POST'])
    @require_auth
    def global_live(action):
        from .global_live import relay_request
        if action not in ('poll','send','offline'): return jsonify(error='Unknown action'),404
        data=json_data()
        if action=='poll':
            mode=data.get('mode','Idle')
            if mode not in ['Idle']+load()['modes']: raise Invalid('Choose a configured mode')
            data={'mode':mode}
        try: return jsonify(relay_request(action,data))
        except (OSError,ValueError) as exc: return jsonify(error='Global Live unavailable: '+str(exc)[:150]),503

    @app.route('/api/weather-audio',methods=['GET','POST'])
    @require_auth
    def weather_audio():
        from . import weather_audio as w
        if request.method=='POST': w.atomic_json(w.SETTINGS,w.validate(json_data()))
        return jsonify(rooms=w.settings()['rooms'],catalog=[{'id':r['id'],'name':r['name']} for r in w.catalog()],status=json.loads(w.STATUS.read_text()) if w.STATUS.exists() else {'state':'Service not started'})

    @app.route('/api/user-announcements',methods=['GET','POST'])
    @require_auth
    def user_announcements():
        from . import announcements as a
        rows=a.read(a.RULES,[])
        profiles={r['profile']:r for r in load().get('multicast_destinations',[])}
        if request.method=='POST':
            if load().get('must_change_password'): return jsonify(error='Change password first'),403
            d=json_data(); action=d.get('action')
            if action=='add':
                if len(rows)>=50: raise ValueError('Remove old announcements first (limit 50)')
                rows.append(a.validate(d,profiles))
            elif action=='remove': rows=[r for r in rows if r['id']!=d.get('id')]
            elif action=='toggle':
                for r in rows:
                    if r['id']==d.get('id') and r['kind']!='manual': r['enabled']=not r['enabled']
            else: raise ValueError('Unknown action')
            a.atomic_json(a.RULES,rows)
        return jsonify(rules=rows,profiles=list(profiles.values()),history=a.read(a.HISTORY,{}))

    @app.route('/api/ethernet')
    @require_auth
    def ethernet():
        from .ethernet import ethernet_status
        return jsonify(ethernet_status())

    @app.route('/api/hardware')
    @require_auth
    def hardware():
        from .monitor import detect_hardware
        from .compat import host_profile
        return jsonify(host=host_profile(),boards=detect_hardware(),configured_port=load().get('modem_port',''))

    @app.route('/api/monitor')
    @require_auth
    def monitor():
        from .monitor import activity
        return jsonify(activity(load().get("rssi_reference")))

    @app.route('/api/autocal',methods=['GET','POST'])
    @require_auth
    def auto_calibration():
        if request.method=='GET': return jsonify(command('cal-status'))
        if load().get('must_change_password'): return jsonify(error='Change password first'),403
        d=json_data()
        if d.get('action')=='stop': result=command('cal-stop')
        elif d.get('action')=='tx-start': result=command('tx-auto-start')
        elif d.get('action')=='start': result=command('cal-start',str(d.get('station','')).upper(),str(d.get('slot','')))
        else: raise Invalid('Unknown calibration action')
        return jsonify(result),200 if result.get('ok') else 502

    @app.route('/api/txcal',methods=['POST'])
    @require_auth
    def tx_calibration():
        from .txcal import select
        d=json_data(); samples={}
        for line in str(d.get('samples','')).splitlines():
            if not line.strip(): continue
            parts=line.split(','); samples[int(parts[0])]=[float(x) for x in parts[1:]]
        baseline=int(d.get('baseline',0)); result=select(samples,baseline)
        if d.get('apply') is True:
            result=command('tx-measured',json.dumps({'samples':samples,'baseline':baseline}))
        return jsonify(result)

    @app.route('/api/calibration',methods=['POST'])
    @require_auth
    def calibration():
        from .calibration import recommend
        d=json_data(); samples={}
        for line in str(d.get('samples','')).splitlines():
            if not line.strip(): continue
            parts=line.split(','); offset=int(parts[0]); samples[offset]=[float(x) for x in parts[1:]]
        if len(samples)>100: raise Invalid('Too many offsets')
        return jsonify(ok=True,**recommend(samples,load().get('rx_offset',0)))

    @app.route('/api/status')
    @require_auth
    def status(): return jsonify(command('status'))

    @app.route('/api/logs/<service>')
    @require_auth
    def logs(service): return jsonify(command('logs',service))

    @app.route('/api/settings',methods=['POST'])
    @require_auth
    def settings():
        d=json_data()
        def mut(c):
            for k in ('callsign','dmr_id','rx_mhz','tx_mhz','modem_port','ysf_startup','ysf_type','dstar_module','dstar_gateway_host','dtmf_device','p25_prefix','nxdn_prefix'):
                if k in d: c[k]=str(d[k]).strip()[:100]
            from .config import EXTRA_GATEWAY_DEFAULTS
            for k in EXTRA_GATEWAY_DEFAULTS:
                if k in d and (k != 'dapnet_key' or d[k]): c[k]=str(d[k]).strip()[:100]
            for k in ('color_code','nac','ran'):
                if k in d: c[k]=int(d[k])
            if 'duplex' in d: c['duplex']=d['duplex']
            if 'display_enabled' in d: c['display_enabled']=d['display_enabled']
            if 'display_driver' in d: c['display_driver']=d['display_driver']
            if 'display_rotation' in d: c['display_rotation']=d['display_rotation']
            for k in ('rx_offset','tx_offset'):
                if k in d: c[k]=int(d[k])
            if 'rssi_reference' in d: c['rssi_reference']=None if d['rssi_reference'] in ('',None) else float(d['rssi_reference'])
            if 'modes' in d: c['modes']=d['modes']
            if 'dtmf_enabled' in d: c['dtmf_enabled']=bool(d['dtmf_enabled'])
            for k in ('analog_device','vocoder_type','id_signal','id_wav_path','id_when','analog_target'):
                if k in d: c[k]=str(d[k]).strip()[:120]
            if 'analog_enabled' in d: c['analog_enabled']=bool(d['analog_enabled'])
            if 'analog_gain' in d: c['analog_gain']=float(d['analog_gain'])
            if 'id_delay_ms' in d: c['id_delay_ms']=int(d['id_delay_ms'])
            for k in ('p25_static','nxdn_static'):
                if k in d: c[k]=[str(n) for n in d[k]]
        return update(mut)

    @app.route('/api/server-key/generate',methods=['POST'])
    @require_auth
    def generate_server_key():
        if load().get('must_change_password'):
            raise Invalid('Change initial dashboard password first')
        response=jsonify(ok=True,key=secrets.token_urlsafe(32))
        response.headers['Cache-Control']='no-store'
        return response

    @app.route('/api/profiles',methods=['POST'])
    @require_auth
    def profiles():
        d=json_data()
        def mut(c):
            if c.get('must_change_password'): raise Invalid('Change initial dashboard password first')
            pid=str(d.get('id','')).lower().strip()
            if not PROFILE_ID.fullmatch(pid): raise Invalid('Profile ID: lowercase letters, numbers, hyphens (1–40)')
            old=next((p for p in c['profiles'] if p['id']==pid),None)
            p={'id':pid,'network':str(d.get('network','')).strip(),'host':str(d.get('host','')).strip(),
               'ssid':str(d.get('ssid',(old or {}).get('ssid',''))).strip(),
               'port':int(d.get('port',62031)),'password':str(d.get('password') or (old or {}).get('password','')),
               'rf_prefix':str(d.get('rf_prefix',(old or {}).get('rf_prefix',''))).strip(), 'network_prefix':str(d.get('network_prefix',(old or {}).get('network_prefix',''))).strip(), 'dtmf':str(d.get('dtmf','')).strip(),'enabled':bool(d.get('enabled',False))}
            from .config import secret_value
            p['api_key']=secret_value(d.get('api_key') or (old or {}).get('api_key',''))
            for field in ('password','api_key'):
                if d.get('clear_'+field) is True: p[field]=''
            if old: c['profiles'][c['profiles'].index(old)]=p
            else: c['profiles'].append(p)
            return 'DMR server saved; add talkgroup routes, then Apply'
        return update(mut)

    @app.route('/api/gateway-credentials',methods=['POST'])
    @require_auth
    def gateway_credentials():
        from .config import GATEWAY_CREDENTIALS, secret_value
        d=json_data()
        def mut(c):
            if c.get('must_change_password'): raise Invalid('Change initial dashboard password first')
            key=d.get('gateway')
            if key not in GATEWAY_CREDENTIALS: raise Invalid('Unknown gateway')
            entry=c.setdefault('gateway_credentials',{}).setdefault(key,{})
            for field in ('password','api_key'):
                if d.get('clear_'+field) is True: entry[field]=''
                elif d.get(field): entry[field]=secret_value(d[field])
            return 'Gateway credentials saved; external adapter integration required'
        return update(mut)

    @app.route('/api/profiles/<pid>',methods=['DELETE'])
    @require_auth
    def delete_profile(pid):
        def mut(c):
            c['profiles']=[p for p in c['profiles'] if p['id']!=pid]
            c['routes']=[r for r in c['routes'] if r['profile_id']!=pid]
        return update(mut)

    @app.route('/api/activate/<pid>',methods=['POST'])
    @require_auth
    def activate_profile(pid):
        c=load()
        if c['must_change_password']: return jsonify(error='Change the default password first'),403
        original=copy.deepcopy(c)
        activate(c,pid)
        validate(c)
        save(c)
        result=command('apply')
        if not result.get('ok'):
            save(original)
            return jsonify(error='Switch failed; saved selection restored. '+result.get('error','')),502
        return jsonify(ok=True,config=public(c),message='Network switched and MMDVM services restarted')

    @app.route('/api/routes',methods=['POST'])
    @require_auth
    def routes():
        d=json_data()
        def mut(c):
            r={'profile_id':str(d.get('profile_id','')),'rf_tg':str(d.get('rf_tg','')),
               'network_tg':str(d.get('network_tg','')),'slot':int(d.get('slot',2))}
            if d.get('automatic_prefix') is True:
                r['automatic_prefix']=True
                r['rf_tg']=r['network_tg']
            if r not in c['routes']: c['routes'].append(r)
            return 'DMRGateway routing rule saved; Apply to activate'
        return update(mut)

    @app.route('/api/routes/<int:idx>',methods=['DELETE'])
    @require_auth
    def delete_route(idx):
        def mut(c):
            if not 0<=idx<len(c['routes']): raise Invalid('Route not found')
            c['routes'].pop(idx)
        return update(mut)

    @app.route('/api/livebridge/status')
    @require_auth
    def livebridge_status():
        from .livebridge import STATUS
        try:
            data=json.loads(STATUS.read_text())
            if time.time()-data['updated']>5: data={'state':'offline or stale'}
        except (OSError,ValueError,KeyError): data={'state':'not running'}
        return jsonify(data)

    @app.route('/api/multicast',methods=['POST'])
    @require_auth
    def multicast():
        from .multicast import destinations
        d=json_data()
        def mut(c):
            c['multicast_destinations']=destinations(d.get('destinations'))
            return 'Destination plan saved; adapters must be configured separately. No RF started.'
        return update(mut)

    @app.route('/api/apply',methods=['POST'])
    @require_auth
    def apply():
        c=load()
        if c['must_change_password']: return jsonify(error='Change the default password before applying'),403
        validate(c)
        result=command('apply')
        return (jsonify(result),200 if result.get('ok') else 502)

    @app.route('/api/password',methods=['POST'])
    @require_auth
    def password():
        d=json_data(); c=load()
        if not check_password_hash(c['password_hash'],str(d.get('old',''))): return jsonify(error='Current password incorrect'),400
        new=str(d.get('new',''))
        if len(new)<12 or new=='raspberry': return jsonify(error='Use a new password with at least 12 characters'),400
        c['password_hash']=generate_password_hash(new);c['must_change_password']=False;save(c)
        session.clear()
        return jsonify(ok=True,message='Password changed. Please sign in again.')

    @app.after_request
    def headers(response):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['X-Frame-Options']='DENY'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        return response
    return app

if __name__=='__main__':
    create_app().run(host='127.0.0.1',port=8080)
