#!/usr/bin/env python3
"""Opt-in, allowlisted diagnostics; never collect raw logs or credentials."""
import json, os, platform, sqlite3, subprocess, time, urllib.request
from pathlib import Path
ROOT=Path('/var/lib/kmd-diagnostics')
UNITS=('kmd-dashboard.service','nginx.service','NetworkManager.service','kmd-wifi-fallback.service','mmdvmhost.service','dmrgateway.service','ysfgateway.service','p25gateway.service','nxdngateway.service','kmd-audio.service','kmd-vocoder.service','alsa-restore.service','alsa-state.service')
AUDIO_UNITS=('kmd-audio.service','kmd-vocoder.service','alsa-restore.service','alsa-state.service')
def state(unit):
    p=subprocess.run(['systemctl','show',unit,'--property=LoadState,ActiveState,Result'],capture_output=True,text=True,timeout=5)
    return dict(line.split('=',1) for line in p.stdout.splitlines() if '=' in line)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    if not (Path('/etc/kmd-hotspot/diagnostics-opt-in').is_file()):
        (ROOT/'queue.sqlite').unlink(missing_ok=True)
        return
    os.umask(0o077)
    ROOT.mkdir(mode=0o700,exist_ok=True)
    with sqlite3.connect(ROOT/'queue.sqlite') as db:
        db.execute('CREATE TABLE IF NOT EXISTS reports (fingerprint TEXT PRIMARY KEY, payload TEXT, created INTEGER, sent INTEGER DEFAULT 0)')
        now=int(time.time())
        db.execute('DELETE FROM reports WHERE created < ?', (now-7*86400,))
        for unit in UNITS:
            s=state(unit)
            if s.get('LoadState')!='loaded' or s.get('ActiveState')!='failed': continue
            result=s.get('Result','unknown')
            if result not in ('exit-code','signal','timeout','watchdog','oom-kill','core-dump','resources','start-limit-hit'): result='unknown'
            arch=platform.machine()
            if arch not in ('armv6l','armv7l','aarch64'): arch='other'
            key=unit+':'+result+':'+arch
            payload=json.dumps({'schema':1,'category':'audio' if unit in AUDIO_UNITS else 'service','unit':unit,'result':result,'architecture':arch,'version':'6.0.7','timestamp':now})
            db.execute('INSERT OR IGNORE INTO reports(fingerprint,payload,created) VALUES(?,?,?)',(key,payload,now))
        db.commit()
        endpoint=Path('/etc/kmd-hotspot/diagnostics-endpoint')
        if not endpoint.is_file(): return
        url=endpoint.read_text().strip()
        if not url.startswith('https://'): return
        for key,payload in db.execute('SELECT fingerprint,payload FROM reports WHERE sent=0 LIMIT 5').fetchall():
            try:
                req=urllib.request.Request(url,data=payload.encode(),headers={'Content-Type':'application/json'},method='POST')
                with urllib.request.build_opener(NoRedirect()).open(req,timeout=10) as response:
                    if response.status not in (200,201,202,204): break
                db.execute('UPDATE reports SET sent=1 WHERE fingerprint=?',(key,))
                db.commit()
            except OSError: break
if __name__=='__main__': main()
