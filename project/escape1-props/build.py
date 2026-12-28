"""Build the Escape-only prop pack from the original meshes in hardware and prison."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo
from hashlib import sha256
import json
import re
import struct
import runpy
import sys

sys.dont_write_bytecode = True
import numpy as np
import hardware
import prison

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
ROOT=PROJECT.parent
BUILDS=(hardware.typewriter, hardware.handle, hardware.board, hardware.desk,
        hardware.bank, hardware.radio, hardware.small, hardware.key, hardware.mic,
        prison.skull, prison.chains, prison.chest, prison.cell,
        prison.skull_far, prison.chains_far)
OUT=PROJECT/'test-runtime/field-journal/main/sp_z_escape1_props.pk3'


def verify_map():
    # Pin the placement list to the audited retail BSP. Never include the BSP
    # or a retail model in the output. Preserve all scripts and brush solids.
    with ZipFile(ROOT/'game-sp/main/pak0.pk3') as pak:
        bsp=pak.read('maps/escape1.bsp')
    expected='85c901378af6415ecbf854863cc904b3c7b886f103459f00057ad0d2ea55b8c7'
    if sha256(bsp).hexdigest()!=expected:
        raise ValueError("Review Escape placements on the installed version of the map")
    def lump(n):
        offset,size=struct.unpack_from('<ii',bsp,8+n*8)
        return bsp[offset:offset+size]

    entities=[dict(re.findall(r'"([^"]+)"\s+"([^"]*)"',block))
              for block in re.findall(r'\{[^}]+\}',lump(0).decode('latin1'))]
    brushes={e['model']:e for e in entities if e.get('model','').startswith('*')}
    assert brushes['*31']['scriptname']=='handle'
    attachments={86,88,89,*range(197,203)}
    assert all(brushes['*'+str(i)]['classname']=='func_explosive' for i in attachments)
    code=(ROOT/'iortcw-master/SP/code/cgame/cg_escapeprops.c').read_text()
    names_block=code.split('modelNames[MODEL_COUNT] = {')[1].split('};')[0]
    assert re.findall(r'"(\w+)"',names_block)==[
        s.strip().lower() for s in code.split('enum {')[1].split(', MODEL_COUNT')[0].split(',')
    ]
    placements={int(brush) for brush in re.findall(r'\}, [-\d]+, [\.\df]+, (\d+) \}',code)}
    assert placements == attachments
    typewriter=next(e for e in entities if e.get('model2','').endswith('furniture/type.md3'))
    assert typewriter['origin']=='280 -56 488' and typewriter['angle']=='190'
    for key,model in [('SKULL','skull_tilt1.md3'),('CHAINS','manacles.md3')]:
        expected={(tuple(map(float,e['origin'].split())),int(e['angle'])%360,float(e.get('modelscale',1)))
                  for e in entities if e.get('model','').endswith(model)}
        actual={(tuple(map(float,xyz.split(','))),int(a),float(s.rstrip('f')))
                for xyz,a,s in re.findall(r'\{ '+key+r', \{([^}]+)\}, (\d+), ([\d.f]+)',code)}
        assert actual==expected
    names=[s.split(b'\0')[0].decode('ascii').lower() for s, in struct.iter_unpack('<64s8x',lump(1))]
    faces=[(names[i],first,n) for i,first,n in struct.iter_unpack('<i8xii84x',lump(13))]
    assert sum(name.endswith('/skull/skull') for name,_,_ in faces)==7
    assert sum(name.endswith('/ametal_m03man') for name,_,_ in faces)==9
    coords=np.frombuffer(lump(10),dtype='<f4').reshape(-1,11)[:,:3]
    lids={tuple(coords[i:i+n].mean(0).round()) for name,i,n in faces if name.endswith('/sho_box_c03')}
    assert len(lids)==10 and lids=={tuple(map(float,xyz.split(',')))
                                    for xyz in re.findall(r'\{ CHEST, \{([^}]+)\}',code)}
    return set(re.findall(r'"(\w+)"',names_block))


def build():
    references=verify_map()
    parse=runpy.run_path(str(PROJECT/'model-review/tools/rtcw_models.py'))['parse_md3']
    files={'scripts/zz_escapeprops.shader':(HERE/'props.shader').read_bytes(),
           'models/e1props/bone.png':(HERE/'bone.png').read_bytes(),
           'models/e1props/atlas.png':(HERE/'metals.png').read_bytes()}
    report={}
    for factory in BUILDS:
        name=factory.__name__
        blob=factory().encode(name)
        mod=parse(blob)
        assert mod['numFrames']==1
        total=0
        for surf in mod['surfaces']:
            v=surf['numVerts']
            assert 0 < v < 4000 and 0 < surf['numTris'] < 8000
            assert 0 <= surf['indices'].min() and surf['indices'].max()<v
            assert surf['shaders'][0] in ('e1props/finish','e1props/shade','e1props/bone')
            assert np.isfinite(surf['pos']).all() and np.all((surf['uv']>=0)&(surf['uv']<=1))
            total+=surf['numTris']
        f=mod['frames'][0]
        report[name]=dict(triangles=total,parts=len(mod['surfaces']),mins=f['mins'],maxs=f['maxs'])
        if name=='typewriter':
            assert np.all(np.array(f['mins']) >= [-7.18,-7.5,0])
            assert np.all(np.array(f['maxs']) <= [9.55,9.35,10.68])
        files['models/e1props/'+name+'.md3']=blob
    assert references==set(report)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    tmp=OUT.with_suffix('.tmp')
    with ZipFile(tmp,'w') as archive:
        for key,data in sorted(files.items()):
            archive.writestr(ZipInfo(key),data)
    with ZipFile(tmp) as z:
        assert z.testzip() is None and {k:z.read(k) for k in z.namelist()}==files
    tmp.replace(OUT)
    (HERE/'models.json').write_text(json.dumps(report,indent=2)+'\n',encoding='ascii')
    print(OUT.name, len(files), 'files', sha256(OUT.read_bytes()).hexdigest())
    print({k:v['triangles'] for k,v in report.items()})


if __name__=='__main__':
    build()
