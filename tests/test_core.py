import math
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from kmd import config, radio
from kmd.dtmf import detect, Decoder, FRAME_SAMPLES, SAMPLE_RATE
from kmd.web import create_app


def configured():
    c=config.defaults()
    c.update(callsign='KE4KMD',dmr_id='1234567',must_change_password=False)
    c['profiles']=[{'id':'tgif','network':'TGIF','host':'tgif.network','port':62031,'password':'example-test', 'dtmf':'101','enabled':True},
                   {'id':'bm','network':'BrandMeister','host':'bm.example.org','port':62031,'password':'example-test2','dtmf':'102','enabled':True}]
    c['routes']=[{'profile_id':'tgif','rf_tg':'47502','network_tg':'47502','slot':2},
                 {'profile_id':'bm','rf_tg':'91','network_tg':'91','slot':2}]
    return c

class ConfigTests(unittest.TestCase):
    def test_valid_render(self):
        c=configured();config.validate(c)
        h=radio.render_host(c);g=radio.render_dmr(c)
        self.assertIn('UARTPort=/dev/ttyAMA0',h)
        self.assertIn('GatewayPort=62031',h)
        self.assertIn('TGRewrite0=2,47502,2,47502,1',g)
        self.assertIn('TGRewrite0=2,91,2,91,1',g)
        self.assertIn('Address=tgif.network',g)
    def test_network_hotspot_suffix(self):
        c = configured()
        c['profiles'][0]['ssid'] = '01'
        config.validate(c)
        self.assertIn('Id=123456701', radio.render_dmr(c))
        self.assertNotIn('Id=123456701', radio.render_host(c))
        c['profiles'][0]['ssid'] = '100'
        with self.assertRaises(config.Invalid):
            config.validate(c)

    def test_duplicate_tg_rejected(self):
        c=configured();c['routes'][1]['rf_tg']='47502'
        with self.assertRaises(config.Invalid):config.validate(c)
    def test_duplicate_dtmf_rejected(self):
        c=configured();c['profiles'][1]['dtmf']='101'
        with self.assertRaises(config.Invalid):config.validate(c)
    def test_password_not_public(self):
        c=configured();p=config.public(c)
        self.assertNotIn('password_hash',p)
        self.assertNotIn('password',p['profiles'][0])
    def test_activate_single_network(self):
        c=configured();config.activate(c,'bm')
        self.assertFalse(c['profiles'][0]['enabled'])
        self.assertTrue(c['profiles'][1]['enabled'])
    def test_reflector_render(self):
        c=configured();c['modes']=['DMR','YSF','P25','NXDN'];c['ysf_startup']='Alabama-Link'
        c['p25_static']=['10200'];c['nxdn_static']=['65000']
        allfiles=radio.render(c)
        self.assertIn('Startup=Alabama-Link',allfiles['YSFGateway.ini'])
        self.assertIn('Static=10200',allfiles['P25Gateway.ini'])
        self.assertIn('Static=65000',allfiles['NXDNGateway.ini'])

class DtmfTests(unittest.TestCase):
    def tone(self,low,high):
        return [int(8000*math.sin(2*math.pi*low*n/SAMPLE_RATE)+8000*math.sin(2*math.pi*high*n/SAMPLE_RATE)) for n in range(FRAME_SAMPLES)]
    def test_detect_1(self):self.assertEqual(detect(self.tone(697,1209)),'1')
    def test_detect_silence(self):self.assertIsNone(detect([0]*FRAME_SAMPLES))
    def test_three_digit_sequence(self):
        calls=[];d=Decoder(calls.append);t=100
        for f in [(697,1209),(941,1336),(697,1209)]:
            for i in range(3):d.feed(self.tone(*f),t);t+=.08
            d.feed([0]*FRAME_SAMPLES,t);t+=.08
        self.assertEqual(calls,['101'])

class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.orig=config.FILE
        config.FILE=Path(self.temp.name)/'settings.json'
        self.app=create_app(testing=True);self.client=self.app.test_client()
    def tearDown(self):config.FILE=self.orig;self.temp.cleanup()
    def csrf_from(self,response):
        return re.search(r'name="csrf" value="([^"]+)',response.get_data(as_text=True)).group(1)
    def login(self, change=True):
        page=self.client.get('/login');token=self.csrf_from(page)
        r=self.client.post('/login',data={'csrf':token,'username':'pi-star','password':'raspberry'})
        self.assertEqual(r.status_code,302)
        page=self.client.get('/setup-password')
        token=self.csrf_from(page)
        if not change:
            return token
        new='local-station-password'
        self.assertEqual(self.client.post('/setup-password',data={'csrf':token,'new':new,'confirm':new}).status_code,302)
        token=self.csrf_from(self.client.get('/login'))
        self.client.post('/login',data={'csrf':token,'username':'pi-star','password':new})
        page=self.client.get('/');self.assertEqual(page.status_code,200)
        return re.search(r'name="csrf-token" content="([^"]+)',page.get_data(as_text=True)).group(1)
    def test_login_and_protected_api(self):
        self.assertEqual(self.client.get('/api/status').status_code,401)
        token=self.login()
        self.assertEqual(self.client.post('/api/settings',json={},headers={'X-CSRF-Token':'bad'}).status_code,403)
        r=self.client.post('/api/settings',json={'callsign':'KE4KMD','dmr_id':'1234567'},headers={'X-CSRF-Token':token})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json['config']['callsign'],'KE4KMD')
    def test_password_change_required(self):
        token=self.login(change=False)
        self.assertEqual(self.client.get('/').location, '/setup-password')
        self.assertEqual(self.client.get('/api/status').status_code,403)
        r=self.client.post('/api/apply',json={},headers={'X-CSRF-Token':token})
        self.assertEqual(r.status_code,403)
    def test_custom_server_survives_reload(self):
        headers = {'X-CSRF-Token': self.login()}
        profile = dict(id='local-master', network='Custom DMR', host='master.example.org',
                       port=54555, ssid='02', enabled=True)
        result = self.client.post('/api/profiles', json=profile, headers=headers)
        self.assertEqual(result.status_code, 200)
        saved = config.load()['profiles'][0]
        for field, value in profile.items():
            self.assertEqual(saved[field], value)
        self.assertEqual(self.client.post('/api/apply', json={}, headers=headers).status_code, 400)
        self.assertEqual(config.load()['profiles'][0], saved)

    def test_invalid_profile(self):
        token=self.login()
        r=self.client.post('/api/profiles',json={'id':'bad id','network':'TGIF','host':'example.com','port':62031,'enabled':False},headers={'X-CSRF-Token':token})
        self.assertEqual(r.status_code,400)

if __name__=='__main__':unittest.main()
