"""Build a new offline world and validate it with the owner's installed Java 26.3."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from scene import ROOT, write_scene
from world import VERSION, FOLDER, create

HERE = Path(__file__).resolve().parent


def classpath(instance):
    jar = instance/(instance.name+'.jar')
    with ZipFile(jar) as z:
        version=json.loads(z.read('version.json'))
    if (version['id'],version['world_version'])!=('26.3',VERSION):
        raise ValueError('Use the Java 26.3 instance with DataVersion 5023.')
    config=json.loads((instance/(instance.name+'.json')).read_text(encoding='utf-8-sig'))
    libraries=instance.parents[1]/'libraries'
    paths=[str(jar)]
    for entry in config['libraries']:
        path=entry.get('downloads',{}).get('artifact',{}).get('path')
        if path and 'natives-' not in path and (libraries/path).is_file():
            paths.append(str(libraries/path))
    return os.pathsep.join(paths)


def archive(result, output):
    world=result/'world'
    output.mkdir(parents=True,exist_ok=False)
    target=output/(FOLDER+'.zip')
    with ZipFile(target,'x',ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(world.rglob('*')):
            if file.is_file():
                z.write(file,FOLDER+'/'+file.relative_to(world).as_posix())
    with ZipFile(target) as z:
        if z.testzip() or FOLDER+'/level.dat' not in z.namelist():
            raise ValueError('Bad archive')
        print(target,len(z.namelist()),'files, CRC OK')
    shutil.copytree(result/'previews',output/'previews')
    shutil.copyfile(world/'校园导览.md',output/'校园导览.md')
    for k in ['blocks.tsv','routes.tsv','walks.tsv','miss.tsv','states.tsv','assembly.tsv','details.tsv','spots.tsv',
              'rooms.tsv','itinerary.tsv','footsteps.tsv','profiles.tsv','risers.tsv','room-risers.tsv','furniture.tsv',
              'classrooms.tsv','class-paths.tsv','class-clearance.tsv','teaching-sections.tsv','signs.tsv',
              'underpass.tsv','windows.tsv','landings.tsv','detours.tsv','north.tsv','clearance.tsv','slices.tsv']:
        shutil.copyfile(result/k,output/k)
    for k in ['manifest.json','materials.json','fittings.json','portals.tsv','landmarks.tsv','trusses.tsv','railings.tsv','teaching-levels.tsv',
              'members.tsv','lecture-walls.tsv']:
        shutil.copyfile(result.parent/k,output/k)


def build(args):
    work=args.work.resolve()
    output=args.out.resolve()
    if work.exists() or output.exists():
        raise FileExistsError('Use new work and output directories')
    cp=classpath(args.instance.resolve())
    jdk=args.jdk.resolve()/'bin'
    java=str(jdk/'java')
    javac=str(jdk/'javac')
    work.mkdir(parents=True)
    result=work/'result'
    views=ROOT/'docs/assets/views.json'
    write_scene(args.glb, work, views, args.instance.resolve())
    subprocess.run([javac,'-encoding','UTF-8','-cp',cp,'-d','.',
                    *map(str,sorted(HERE.glob('*.java')))],cwd=work,check=True)
    subprocess.run([java,'-Xmx8G','-cp','.'+os.pathsep+cp, 'Campus','.',result.name],cwd=work,check=True)
    create(result,json.loads(views.read_bytes()))
    subprocess.run([java,'-Xmx4G','-cp','.'+os.pathsep+cp,'Check',result.name,'--audit'],cwd=work,check=True)
    archive(result,output)
    from review import find_renders, publish
    publish(output,find_renders(args.glb.resolve().parent, json.loads((work/'manifest.json').read_bytes())['source']))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--instance',type=Path,required=True,help='PCL 26.3 instance directory')
    parser.add_argument('--jdk',type=Path,required=True,help='JDK 25 home')
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--glb',type=Path,default=ROOT/'output/campus/CSU.glb')
    build(parser.parse_args())
