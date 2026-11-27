"""Single-account recovery; SMTP configuration is administrator-controlled."""
import os, secrets, hashlib, hmac, smtplib, ssl, time, threading
from email.message import EmailMessage
from urllib.parse import urlsplit

class Recovery:
    def __init__(self):
        self.lock=threading.Lock(); self.pending=None; self.last=None
    def request(self,email,password_hash):
        with self.lock:
            now=time.monotonic()
            if self.last is not None and now-self.last<60: return
            self.last=now
            recipient=os.getenv('KMD_RECOVERY_EMAIL','').strip()
            host=os.getenv('KMD_SMTP_HOST',''); base=os.getenv('KMD_RECOVERY_URL','').rstrip('/')
            if not recipient or not host or email.strip().casefold()!=recipient.casefold(): return
            url=urlsplit(base)
            if url.scheme!='https' or not url.hostname or url.username or url.password or url.query or url.fragment: return
            code=secrets.token_urlsafe(24)
            msg=EmailMessage(); msg['To']=recipient; msg['From']=os.getenv('KMD_SMTP_FROM',recipient); msg['Subject']='KMD Hotspot password recovery'
            msg.set_content('Open '+base+'/reset-password and enter this one-time recovery code:\n'+code+'\nExpires in 15 minutes. Ignore if not requested.')
            try:
                port=int(os.getenv('KMD_SMTP_PORT','587'))
                client=smtplib.SMTP_SSL(host,port,timeout=8,context=ssl.create_default_context()) if port==465 else smtplib.SMTP(host,port,timeout=8)
                with client as smtp:
                    if port!=465: smtp.starttls(context=ssl.create_default_context())
                    user=os.getenv('KMD_SMTP_USER','')
                    if user: smtp.login(user,os.getenv('KMD_SMTP_PASSWORD',''))
                    smtp.send_message(msg)
            except (OSError,ValueError,smtplib.SMTPException): return
            self.pending=(hashlib.sha256(code.encode()).digest(),password_hash,time.monotonic()+900)
    def consume(self,code,password_hash,change):
        with self.lock:
            p=self.pending
            if not p or time.monotonic()>p[2] or p[1]!=password_hash or not hmac.compare_digest(p[0],hashlib.sha256(code.encode()).digest()): return False
            change(); self.pending=None; return True
