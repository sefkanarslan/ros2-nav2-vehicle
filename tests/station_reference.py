"""Render labeled signs through a Gazebo Classic RGB sensor; print only the model inputs."""
import base64
import itertools
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zlib

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "stations"))
from panel import panel_xml
from vision import crop_digit
import cv2
from PIL import Image, ImageDraw, ImageFont

def box(link, name, xyz, size, color):
    v = ET.SubElement(link, 'visual', name=name)
    ET.SubElement(v, 'pose').text = ' '.join(map(str, xyz)) + ' 0 0 0'
    ET.SubElement(ET.SubElement(ET.SubElement(v,'geometry'),'box'),'size').text = ' '.join(map(str,size))
    m = ET.SubElement(v,'material')
    for tag in ('ambient','diffuse','emissive'):
        ET.SubElement(m,tag).text = f'{color} {color} {color} 1'

def link(world, name):
    model = ET.SubElement(world, 'model', name=name)
    ET.SubElement(model, 'static').text = 'true'
    return ET.SubElement(model,'link',name='body')

def capture(root, distance, side):
    sdf = ET.Element('sdf',version='1.6')
    world = ET.SubElement(sdf,'world',name='signs')
    scene = ET.SubElement(world,'scene')
    ET.SubElement(scene,'background').text='0.38 0.40 0.42 1'
    ET.SubElement(scene,'ambient').text='0.4 0.4 0.4 1'
    box(link(world,'floor'),'surface',(0,18,-.05),(15,55,.1),.24)
    box(link(world,'wall'),'wall',(3,18,1),(0.05,55,2),.35)
    cases=[]
    for idx,(label,polarity) in enumerate(itertools.product(['1','2','blank'],['light_ink','dark_ink'])):
        y=idx*7
        z=.32
        panel = ET.fromstring(panel_xml(label, polarity, reference_font=True)).find('model')
        panel.set('name', f'sign{idx}')
        ET.SubElement(panel,'pose').text = f'{distance} {y+side} {z} 0 0 0'
        world.append(panel)
        camera=ET.SubElement(link(world,f'camera{idx}'),'sensor',name=f'eye{idx}',type='camera')
        ET.SubElement(camera,'pose').text=f'0 {y} {z} 0 0 0'
        ET.SubElement(camera,'always_on').text='true'
        ET.SubElement(camera,'update_rate').text='4'
        c=ET.SubElement(camera,'camera')
        ET.SubElement(c,'horizontal_fov').text='1.047'
        im=ET.SubElement(c,'image')
        for k,v in [('width','320'),('height','240'),('format','R8G8B8')]:ET.SubElement(im,k).text=v
        save=ET.SubElement(c,'save',enabled='true')
        dest=root/str(idx); dest.mkdir()
        ET.SubElement(save,'path').text=str(dest)
        cases.append((label,polarity,dest))
    path=root/'scene.world';ET.ElementTree(sdf).write(path)
    proc=subprocess.Popen(['gzserver',str(path)],start_new_session=True)
    try:
        deadline=time.monotonic()+50
        while time.monotonic()<deadline:
            if all(len(list(d.glob('*.jpg'))+list(d.glob('*.png')))>=3 for _,_,d in cases):break
            if proc.poll() is not None:raise RuntimeError('gzserver exited')
            time.sleep(.25)
        frames={}
        for label,polarity,d in cases:
            files=sorted([*d.glob('*.jpg'),*d.glob('*.png')])
            if len(files)<3:raise RuntimeError(f'No frames: {list(d.iterdir())}')
            frame=cv2.imread(str(files[1]))
            gray=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(28,28))
            frames[label,polarity]=gray
            payload=base64.b64encode(zlib.compress(gray.tobytes())).decode()
            rect, crop = crop_digit(frame)
            inp = base64.b64encode(zlib.compress(crop.tobytes())).decode() if crop is not None else '-'
            print('REFERENCE', label, polarity, distance, side, bool(rect), payload, inp, flush=True)
        for polarity in ['light_ink','dark_ink']:
            for a,b in [('1','2'),('1','blank'),('2','blank')]:
                if (frames[a,polarity]!=frames[b,polarity]).sum()<3:
                    raise RuntimeError('Rendered labels indistinguishable')
    finally:
        if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait()

for distance,side in itertools.product([.65,1.05,1.55],[0,.12]):
    with tempfile.TemporaryDirectory() as folder:
        capture(Path(folder),distance,side)
