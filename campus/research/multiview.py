"""One-shot, offline relative-depth and camera tests on a single GPU.

Inputs and outputs stay in the ignored local workspace. There is no listener
or worker pool. Camera, geometry and depth are unconstrained predictions and
must be checked against physical landmarks before any model changes.
"""
import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np
from PIL import Image
import torch
from safetensors.torch import load_file
from sparse import photos, SETS

CHECK={
    'config.json':'a486e29e82b7ab4a7d4cefc1ea4526cfe2ae438a572c8ca98917cfbcde7447d2',
    'model.safetensors':'364492e38a3a06d221ac75da7f6621ada3f2361cd24fde11ba79091e9f40efcf'
}


def network(path):
    from omegaconf import OmegaConf
    from depth_anything_3.cfg import create_object
    for name,digest in CHECK.items():
        with (path/name).open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==digest,name
    cfg=json.loads((path/'config.json').read_bytes())
    assert cfg['model_name']=='da3-small'
    net=create_object(OmegaConf.create(cfg['config']))
    parameters=load_file(str(path/'model.safetensors'),device='cpu')
    # The checkpoint stores shared prediction heads once. Only resolve the
    # aliases in its own verified metadata, retaining strict key checking.
    from safetensors import safe_open
    with safe_open(str(path/'model.safetensors'),framework='pt',device='cpu') as f:
        for alias,source in f.metadata().items():
            assert alias not in parameters and source in parameters
            parameters[alias]=parameters[source]
    net.load_state_dict({k.removeprefix('model.'):v for k,v in parameters.items()},strict=True)
    return net.eval()


def prepare(path,w,h):
    with Image.open(path) as raw:
        frame=raw.convert('RGB')
    x,y=frame.size
    s=max(w/x,h/y)
    a,b=round(s*x),round(s*y)
    i,j=(a-w)//2,(b-h)//2
    box=(i,j,i+w,j+h)
    arr=np.asarray(frame.resize((a,b),Image.Resampling.LANCZOS).crop(box))
    scale=np.array([[a/x,0,-i],[0,b/y,-j],[0,0,1.]],dtype=np.float64)
    return arr,scale,(x,y)


@torch.inference_mode()
def experiment(net,folder,out,scene,w,h,*,files=None):
    if files is None:
        files=photos(folder,scene)
    frames,scale,original=zip(*(prepare(folder/f,w,h) for f in files))
    x=torch.tensor(np.stack(frames),dtype=torch.float32,device='cuda')/255.
    x=(x-x.new_tensor([.485,.456,.406]))/x.new_tensor([.229,.224,.225])
    batch=x.permute(0,3,1,2).contiguous().unsqueeze(0)
    start=time.perf_counter()
    pred=net(batch)
    values={key:pred[key].detach().float().cpu().numpy()[0]
            for key in ('depth','depth_conf','intrinsics','extrinsics','sky') if key in pred}
    assert all(np.isfinite(v).all() for v in values.values())
    assert values['depth'].min()>0
    seconds=time.perf_counter()-start
    # Invert the centre crop before comparing with the original pictures.
    k=np.linalg.inv(np.stack(scale))@values['intrinsics']
    ratio=np.mean(k[:,[0,1],[0,1]],axis=1)/np.max(original,axis=1)
    np.savez_compressed(out/(scene+'.npz'),names=files,input_scale=scale,original=original,
                        K_original=k,**values)
    record=dict(id=scene,images=files,size=[w,h],seconds=round(seconds,3),
                focal_ratios=ratio.round(3).tolist(),depth_shape=list(values['depth'].shape))
    print(scene,record['seconds'],'seconds',record['focal_ratios'],flush=True)
    return record


def main(args,*,files=None):
    torch.manual_seed(20261227)
    torch.set_num_threads(4)
    assert torch.cuda.is_available(),'CUDA not available'
    torch.cuda.set_device(0)
    # A hard upper bound for our own allocations. Other applications stay untouched.
    torch.cuda.set_per_process_memory_fraction(.55,0)
    torch.cuda.reset_peak_memory_stats(0)
    meta=dict(model='depth-anything/DA3-SMALL',gpu=torch.cuda.get_device_name(0),
              torch=str(torch.__version__),cuda=str(torch.version.cuda),pid=os.getpid(),
              weights=CHECK['model.safetensors'],scenes=[])
    print('Process',meta['pid'],meta['gpu'],torch.__version__,flush=True)
    net=None
    try:
        net=network(args.weights).cuda()
        args.out.mkdir(parents=True,exist_ok=True)
        for s in args.sets:
            meta['scenes'].append(experiment(net,args.images,args.out,s,*args.size,files=files))
            meta['peak_allocated_mib']=round(torch.cuda.max_memory_allocated()/2**20,1)
            meta['peak_reserved_mib']=round(torch.cuda.max_memory_reserved()/2**20,1)
            (args.out/'summary.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
            print('Peak',meta['peak_allocated_mib'],'MiB',flush=True)
    finally:
        del net
        gc.collect()
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
        print('Releasing CUDA context on process exit',os.getpid(),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('images',type=Path)
    p.add_argument('weights',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--sets',nargs='+',choices=list(SETS),default=list(SETS))
    p.add_argument('--size',type=int,nargs=2,default=[728,490])
    a=p.parse_args()
    assert all(280<=d<=1008 and d%14==0 for d in a.size)
    main(a)
