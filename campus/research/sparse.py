"""Small, offline SfM experiments. Results live in ignored local directories.

Every file in the sets below comes from the source index. No network input,
no shared camera intrinsics assumption and no automatic scene replacement.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pycolmap as pc

SETS={
    'Fan':['xxp7-05','OFFICIAL26-11','teaching-02','teaching-11','teaching-12','teaching-13'],
    'Skywalk':['OFFICIAL25-45','teaching-35','teaching-36','teaching-37','teaching-38','teaching-39'],
    'Westfront':['OFFICIAL25-40','OFFICIAL25-83','xxp6-02','xxp6-03','xxp6-04','xxp7-09'],
    'Roof':['HF-073','HF-026','HFD-226'],
    'Arch':['HFD-065','HFD-146','HFD-214','YL1-08','YL5-09','PR1211-02','RESOURCE-01'],
    'Lotus':['LN1-09','LN2-01','LN2-03','LN2-02','LN2-09','LN3-01','LN3-02','LN1-06'],
    'Memorial':['YL1-08','YL5-09','PR1211-02','AUTO-03','RESOURCE-01'],
    'Peace':['YL2-06','YL5-06','PR1213-02','PR1213-03','PR1213-06'],
    'Gate':['YL1-01','YL4-01','QUIZ-03','NIGHT-03'],
    'Avenue':['YL1-04','YL3-08','FLAGMB-01','FLAGMB-02','FLAGM-01','FLAGE-01'],
    'Plaza':['SQUAREN-01','SQUAREV-01','SQUAREV-02','SQUAREV-03','SQUAREN-02'],
    'Hillside':['HILLS-01','HILLS-02','HILLS-03','HILLS-07','HILLS-08','HILLS-10','HILLS-12'],
    # Separate near-planar scenes. The two tiered rooms have different
    # seats and walls. Panoramas and thumbnails with white margins are out.
    'Mining':['ZMINH-04','ZMINH-05','ZMINH-06','ZMINH-08','ZMINH-15','PR1214-01','PR1214-02'],
    'MineWing':['ZMINH-10','ZMINH-11','ZMINH-13','ZMINH-14','ZMINH-16','ZMINH-17'],
    'MineBack':['ZMINH-19','ZMINH-20','ZMINH-21','ZMINH-22','ZMINH-23','ZMINH-24','ZMINH-30'],
    'RedHall':['ZMINY-01','RM2154-01','RM2301-02','RM2301-03'],
    'BlueHall':['RM2047-01','RM2040-01','RM2040-03','RM2030-03','RM2006-01','RM2006-07','RM2074-01'],
    'B214':['SM16367-02','YJC01-01','YJC02-01','YJC02-03','SM16367-03']
}


def photos(folder,scene):
    files={f.stem.upper():f.name for f in folder.glob('*.jpg')}
    seen=set()
    unique=[]
    for name in SETS[scene]:
        p=folder/files[name.upper()]
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if digest not in seen:
            unique.append(p.name)
            seen.add(digest)
    return unique


def summarize(model,files):
    # A low reprojection error alone does not guarantee a metrically sound
    # model, particularly for a planar wall and near-identical camera axes.
    images=[im for im in model.images.values() if im.has_pose]
    tracks=[p.track.length() for p in model.points3D.values()]
    views=[dict(name=im.name,position=im.projection_center().round(3).tolist(),
                f_ratio=round(im.camera.mean_focal_length()/max(im.camera.width,im.camera.height),3),
                points=im.num_points3D) for im in images]
    angles=[]
    for pt in model.points3D.values():
        if pt.track.length()<3:continue
        rays=np.array([model.images[e.image_id].projection_center()-pt.xyz for e in pt.track.elements])
        rays/=np.linalg.norm(rays,axis=1,keepdims=True)
        angles.append(float(np.degrees(np.arccos(np.clip((rays@rays.T).min(),-1,1)))))
    angle_stats=np.percentile(angles,[10,50,90]).round(2).tolist() if len(angles) else []
    return dict(triangulation_angle_percentiles=angle_stats,registered=len(images),total=len(files),points=len(tracks),
                three_or_more=sum(c>=3 for c in tracks),views=views,
                mean_reprojection_px=round(model.compute_mean_reprojection_error(),3))


def run(folder,out,scene,loose,prior=None,*,files=None):
    if files is None:
        files=photos(folder,scene)
    target=out/scene
    target.mkdir(exist_ok=True,parents=True)
    db=target/'features.db'
    if (target/'0'/'images.bin').exists():
        print('Reading',target,flush=True)
        models=sorted(p for p in target.iterdir() if (p/'images.bin').is_file())
        return dict(id=scene,photos=files,models=[summarize(pc.Reconstruction(p),files) for p in models])
    if db.exists():
        raise FileExistsError(f'{db}: use a fresh output folder to repeat a trial')
    print(scene,len(files),flush=True)
    ex=pc.FeatureExtractionOptions()
    ex.num_threads=4
    ex.max_image_size=2000
    reader=pc.ImageReaderOptions()
    reader.camera_model='SIMPLE_PINHOLE'
    reader.default_focal_length_factor=1.
    pc.extract_features(db,folder,image_names=files,camera_mode=pc.CameraMode.PER_IMAGE,
                        extraction_options=ex,reader_options=reader,device=pc.Device.cpu)
    if prior:
        # Separate constrained run. These are predictions, never EXIF.
        with np.load(prior/(scene+'.npz')) as a:
            K=dict(zip(a['names'],a['K_original']))
        with pc.Database.open(db) as store:
            for im in store.read_all_images():
                cam=store.read_camera(im.camera_id)
                k=K[im.name]
                cam.params=np.array([.5*(k[0,0]+k[1,1]),k[0,2],k[1,2]])
                cam.has_prior_focal_length=True
                store.update_camera(cam)
    matching=pc.FeatureMatchingOptions()
    matching.num_threads=4
    matching.guided_matching=True
    pc.match_exhaustive(db,matching_options=matching,device=pc.Device.cpu)
    opts=pc.IncrementalPipelineOptions()
    opts.min_model_size=3
    opts.num_threads=4
    opts.max_runtime_seconds=90
    opts.random_seed=917
    opts.ba_refine_extra_params=False
    opts.min_focal_length_ratio=.35
    opts.max_focal_length_ratio=3
    if prior:
        opts.ba_refine_focal_length=False
        opts.mapper.abs_pose_refine_focal_length=False
    if loose:
        opts.mapper.init_min_num_inliers=45
        opts.mapper.init_min_tri_angle=7
    models=pc.incremental_mapping(db,folder,target,opts)
    result=[summarize(v,files) for v in models.values()]
    print(scene,'models',[(r['registered'],r['points'],r['three_or_more']) for r in result],flush=True)
    return dict(id=scene,photos=files,models=result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('images',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--sets',nargs='+',choices=list(SETS),default=list(SETS))
    p.add_argument('--prior',type=Path)
    p.add_argument('--loose',action='store_true')
    args=p.parse_args()
    print('Process',os.getpid(),'PyCOLMAP',pc.__version__,'CPU',flush=True)
    data=dict(version=pc.__version__,scenes=[],loose=args.loose,fixed_DA3=bool(args.prior))
    for scene in args.sets:
        data['scenes'].append(run(args.images.resolve(),args.out.resolve(),scene,args.loose,args.prior))
        (args.out/'report.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
