from kmd.compat import host_profile

def test_legacy(tmp_path):
    p=tmp_path/'proc/device-tree'; p.mkdir(parents=True)
    (p/'model').write_text('Raspberry Pi Zero W\x00')
    (p.parent/'meminfo').write_text('MemTotal: 450560 kB\n')
    d=host_profile(tmp_path)
    assert d['legacy'] and d['ram_mib']==440

def test_modern(tmp_path):
    p=tmp_path/'proc/device-tree'; p.mkdir(parents=True)
    (p/'model').write_text('Raspberry Pi 4 Model B')
    (p.parent/'meminfo').write_text('MemTotal: 2097152 kB\n')
    assert not host_profile(tmp_path)['legacy']

def test_serial_alias(tmp_path, monkeypatch):
    from kmd import monitor
    dev=tmp_path/'ttyAMA10'; dev.touch()
    alias=tmp_path/'serial0'; alias.symlink_to(dev)
    monkeypatch.setattr(monitor,'PORT_GLOBS',(str(alias),str(dev)))
    rows=monitor.detect_hardware()
    assert len(rows)==1 and rows[0]['port']==str(alias)
    assert rows[0]['resolved_port']==str(dev) and len(rows[0]['aliases'])==2
    assert not rows[0]['verified']
