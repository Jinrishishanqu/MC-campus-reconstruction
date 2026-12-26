"""Bundle the model and Three.js r170 in a static offline viewer. No server required."""
from pathlib import Path
import io, gzip,base64,json,struct,tarfile,sys,urllib.request
HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'output'/'xiaoxiang'
def tag(data):
    return base64.b64encode(data).decode('ascii')
def check_model(glb):
    header=struct.unpack_from('<4sIII4s',glb)
    magic,version,total,n,j=header
    assert (magic,version,total,j)==(b'glTF',2,len(glb),b'JSON')
    data=json.loads(glb[20:20+n])
    size,kind=struct.unpack_from('<I4s',glb,20+n)
    assert kind==b'BIN\0' and size==total-28-n
    count=0
    for a in data['accessors']:
        v=data['bufferViews'][a['bufferView']]
        assert a['type'] in ('SCALAR','VEC3') and a['componentType'] in (5121,5123,5125,5126)
        assert 'byteStride' not in v and not a.get('sparse')
        elem={5121:1,5123:2,5125:4,5126:4}[a['componentType']]
        b=a.get('byteOffset',0)
        assert elem*a['count']*(3 if a['type']=='VEC3' else 1)+b<=v['byteLength']
        assert v.get('byteOffset',0)+v['byteLength']<=size
    for m in data['meshes']:
        for p in m['primitives']:
            assert p.get('mode',4)==4 and 'NORMAL' in p['attributes']
            count+=data['accessors'][p['indices']]['count']//3
    assert all(n['extras'].get('layer') and 'mesh' in n for n in data['nodes'])
    metrics=json.loads((OUT/'metrics.json').read_text())
    assert metrics['objects']==len(data['nodes'])
    print('GLB',len(data['nodes']),'meshes,',count,'triangles')
    assert metrics['triangles']==count
def bundle(archive):
    if archive is None:
        archive=io.BytesIO(urllib.request.urlopen('https://registry.npmjs.org/three/-/three-0.170.0.tgz',timeout=50).read())
    with tarfile.open(fileobj=archive,mode='r:gz') as tar:
        src={k:tar.extractfile('package/'+p).read() for k,p in dict(
               THREE='build/three.module.min.js',ORBIT='examples/jsm/controls/OrbitControls.js',LICENSE='LICENSE').items()}
    glb=(OUT/'Xiaoxiang.glb').read_bytes()
    check_model(glb)
    template=(HERE/'viewer.html').read_text('utf-8').replace('@@LICENSE@@',src.pop('LICENSE').decode('utf-8'))
    src['MODEL']=gzip.compress(glb,compresslevel=6,mtime=0)
    for k,v in src.items():template=template.replace('@@'+k+'@@',tag(v))
    (OUT/'Xiaoxiang.html').write_text(template,'utf-8')
    print('Viewer size',len(template))
if __name__=='__main__':
    if len(sys.argv)>1:
        with open(sys.argv[1],'rb') as f:bundle(f)
    else:bundle(None)
