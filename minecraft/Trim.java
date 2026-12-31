import com.mojang.math.Transformation;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.nbt.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.storage.*;
import net.minecraft.world.phys.*;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/** Fine details on real campus blocks. Windows, doors and furniture stay
 * usable with display entities hidden. */
final class Trim extends Campus {
    // Box is the shape before rotation about its centre. Bounds determines
    // culling, the block cells touched, and the home chunk of the entity.
    record Bar(AABB box,int material,char axis,double angle,AABB bounds) {}
    static final Map<Long, List<Bar>> visible=new HashMap<>();
    static final List<Bar> bars=new ArrayList<>();
    static int x0=Integer.MAX_VALUE,x1=Integer.MIN_VALUE,z0=x0,z1=x1;
    static List<Bar> inCell(int x,int y,int z) {
        if(x<x0 || x>x1 || z<z0 || z>z1)return null;
        return visible.get(BlockPos.asLong(x,y,z));
    }
    record Sheet(double x,double y,double z,boolean wide,boolean pad) {}
    static final List<Sheet> sheets=new ArrayList<>();
    static void paper(double[] v,int n,boolean pad) {
        if(n%72!=0)throw new IllegalArgumentException("Expected six-sided paper meshes");
        for(int i=0;i<n;i+=72) {
            double x=0,y=0,z=0,x0=v[i],x1=x0,z0=v[i+2],z1=z0;
            for(int j=i;j<i+72;j+=3) {
                x+=v[j];y+=v[j+1];z+=v[j+2];
                x0=Math.min(x0,v[j]);x1=Math.max(x1,v[j]);
                z0=Math.min(z0,v[j+2]);z1=Math.max(z1,v[j+2]);
            }
            sheets.add(new Sheet(x/24,y/24,z/24,x1-x0>z1-z0,pad));
        }
    }
    static void desks() {
        var occupied=new HashSet<Long>();
        for(var paper:sheets) {
            int x=(int)Math.floor(paper.x),y=(int)Math.floor(paper.y),z=(int)Math.floor(paper.z);
            double best=1.51;
            int u=x,v=z;
            for(int a=x-1;a<=x+1;a++)for(int b=z-1;b<=z+1;b++) {
                String material=blocks.get(get(a,y,b));
                if(!(material.equals("birch_slab") || material.equals("spruce_slab")) ||
                   !Walking.slab(a,y,b) || occupied.contains(BlockPos.asLong(a,y,b)))continue;
                double distance=Math.hypot(a+.5-paper.x,b+.5-paper.z);
                if(distance<best) { best=distance;u=a;v=b; }
            }
            if(best==1.51) { Architecture.stat("sheet_skipped"); continue; }
            occupied.add(BlockPos.asLong(u,y,v));
            if(paper.pad)bar(u+.5,y+.502,v+.5,.90,.02,.82,"dark_prismarine");
            bar(u+.5,y+(paper.pad?.524:.502),v+.5,paper.wide?.66:.48,.023,paper.wide?.48:.66,"white_concrete");
            Architecture.stat("sheet_placed");
        }
    }
    static void bar(double x,double y,double z,double w,double h,double d,String material) {
        var box=new AABB(x-w/2,y,z-d/2,x+w/2,y+h,z+d/2);
        index(new Bar(box,id(material),'-',0,box));
    }
    static void panel(double x,double y,double z,double width,double height,double depth,
                      double angle,String material) {
        double w=width*.5,h=height*.5,d=depth*.5;
        double c=Math.abs(Math.cos(angle)),s=Math.abs(Math.sin(angle));
        double a=w*c+d*s,b=w*s+d*c;
        var shape=new AABB(x-w,y-h,z-d,x+w,y+h,z+d);
        index(new Bar(shape,id(material),'y',angle,new AABB(x-a,y-h,z-b,x+a,y+h,z+b)));
    }
    static void board(int x,int y,int z,int r,String style) {
        int a=Architecture.NX[r],b=Architecture.NZ[r];
        double u=x+.5-.5*b+.54*a,v=z+.5+.5*a+.54*b,angle=-r*Math.PI/2;
        // Double-track writing surface, lower chalk tray and projection screen.
        panel(u,y+4.95,v,10.08,.095,.103,angle,"polished_andesite");
        panel(u,y+1.12,v,10.08,.137,.26,angle,"iron_block");
        if(style.equals("chalk")) {
            panel(u,y+3.01,v,10,.064,.09,angle,"polished_andesite");
            panel(u,y+3,v,.057,3.76,.085,angle,"iron_block");
        } else {
            panel(u,y+1.3,v,6.18,.119,.115,angle,"gray_concrete");
            if(style.equals("chart")) {
                for(int i=0;i<4;i++) {
                    double p=-1.6+i*.86,h=.48+i*.46;
                    panel(u+p*b,y+1.65+h/2,v-p*a,.51,h,.10,angle,"light_blue_concrete");
                }
                for(int i=0;i<3;i++)
                    panel(u+2*b,y+4.29-.295*i,v-2*a,.78,.061,.098,angle,"smooth_quartz");
            }
        }
    }
    static void line(double x,double y,double z,double dx,double dy,double dz,double t,String material) {
        if((dx==0)==(dz==0))throw new IllegalArgumentException("Horizontal projection must be axial");
        char axis=dz==0?'z':'x';
        double len=Math.hypot(dx+dz,dy)+.012;
        double angle=dz==0?Math.atan2(dy,dx):Math.atan2(-dy,dz);
        double w=(dz==0?len:t)*.5,d=(dz==0?t:len)*.5,h=t*.5;
        var box=new AABB(x-w,y-h,z-d,x+w,y+h,z+d);
        double c=Math.abs(Math.cos(angle)),s=Math.abs(Math.sin(angle));
        double u=dz==0?w*c+h*s:w, v=dz==0?d:d*c+h*s, r=h*c+len*.5*s;
        index(new Bar(box,id(material),axis,angle,new AABB(x-u,y-r,z-v,x+u,y+r,z+v)));
    }
    static void index(Bar b) {
        var a=b.bounds;
        x0=Math.min(x0,(int)Math.floor(a.minX));x1=Math.max(x1,(int)Math.floor(a.maxX));
        z0=Math.min(z0,(int)Math.floor(a.minZ));z1=Math.max(z1,(int)Math.floor(a.maxZ));
        bars.add(b);
        for(int i=(int)Math.floor(a.minX);i<a.maxX;i++)
        for(int j=(int)Math.floor(a.minY);j<a.maxY;j++)
        for(int k=(int)Math.floor(a.minZ);k<a.maxZ;k++)
            visible.computeIfAbsent(BlockPos.asLong(i,j,k),v->new ArrayList<>()).add(b);
    }

    static void frame(int x,int y,int z,int r,int width,int height,int floor) {
        if(width<3 || height<3)return;
        int nx=Architecture.NX[r],nz=Architecture.NZ[r];
        for(int t=0;t<width;t++)for(int j=0;j<height;j++)
            if(!blocks.get(get(x+t*nz,y+j,z-t*nx)).endsWith("_pane")) return;
        double u=x+.5+(width-1)*.5*nz+.15*nx,v=z+.5-(width-1)*.5*nx+.15*nz;
        double transom=height-1.36;
        bar(u,y+.02,v,.12,height-.04,.12,"iron_block");
        bar(u,y+transom,v,nx==0?width-.04:.165,.132,nz==0?width-.04:.165,"iron_block");
        if(floor<=2)for(int s:new int[]{-1,1})
            bar(u+s*width*.36*nz,y+.02,v-s*width*.36*nx,.068,transom,.068,"polished_andesite");
    }

    static CompoundTag tag(Bar b) {
        AABB a=b.box;
        CompoundTag e=new CompoundTag();
        var box=b.bounds;
        var pos=new Vec3(box.minX,box.minY,box.minZ);
        var scale=new Vector3f((float)a.getXsize(),(float)a.getYsize(),(float)a.getZsize());
        Quaternionf turn=switch(b.axis) {
            case 'z' -> new Quaternionf().rotationZ((float)b.angle);
            case 'x' -> new Quaternionf().rotationX((float)b.angle);
            case 'y' -> new Quaternionf().rotationY((float)b.angle);
            default -> null;
        };
        Vector3f shift=null;
        if(turn!=null) {
            shift=new Vector3f((float)box.getXsize(),(float)box.getYsize(),(float)box.getZsize());
            shift.sub(turn.transform(new Vector3f(scale))).mul(.5f);
        }
        e.putString("id","minecraft:block_display");
        e.store("Pos",Vec3.CODEC,pos);
        e.store("Motion",Vec3.CODEC,Vec3.ZERO);
        var rot=new ListTag();
        rot.add(FloatTag.valueOf(0));rot.add(FloatTag.valueOf(0));
        e.put("Rotation",rot);
        String group=b.axis=='y'?"csu/sign/":"csu/mining/";
        e.store("UUID",UUIDUtil.CODEC,UUID.nameUUIDFromBytes((group+b).getBytes(StandardCharsets.UTF_8)));
        e.store("transformation",Transformation.EXTENDED_CODEC,new Transformation(shift,turn,scale,null));
        e.store("block_state",BlockState.CODEC,Architecture.base(b.material));
        boolean distant=switch(blocks.get(b.material)) {
            case "black_concrete","gold_block" -> true;
            default -> false;
        };
        e.putFloat("view_range",b.axis=='y'?1.55f:distant?1.35f:.8f);
        e.putFloat("width",(float)(2*Math.max(box.getXsize(),box.getZsize())+.1));
        e.putFloat("height",(float)box.getYsize()+.1f);
        return e;
    }

    // Check the serialized rotation and origin against the same bounds
    // used for culling and ray intersections, including tilted strokes.
    static void checkTransform(Bar b,Vec3 pos,Transformation transform)throws IOException {
        var lo=new Vector3f(Float.POSITIVE_INFINITY);
        var hi=new Vector3f(Float.NEGATIVE_INFINITY);
        var matrix=transform.getMatrix();
        for(int i=0;i<8;i++) {
            var corner=new Vector3f(i&1,(i>>1)&1,i>>2);
            matrix.transformPosition(corner);
            lo.min(corner);hi.max(corner);
        }
        var q=b.bounds;
        if(pos.add(lo.x,lo.y,lo.z).distanceTo(new Vec3(q.minX,q.minY,q.minZ))>1.e-4 ||
           pos.add(hi.x,hi.y,hi.z).distanceTo(new Vec3(q.maxX,q.maxY,q.maxZ))>1.e-4)
            throw new IOException("Misplaced displayed detail "+b);
    }

    static void write(Path out) throws IOException {
        var dir=out.resolve("world/dimensions/minecraft/overworld/entities");
        var info=new RegionStorageInfo("csu", Level.OVERWORLD,"entities");
        var chunks=new LinkedHashMap<ChunkPos,ListTag>();
        var expected=new HashMap<UUID,Bar>();
        for(var bar:bars) {
            AABB a=bar.bounds;
            var key=new ChunkPos((int)Math.floor(a.minX)>>4,(int)Math.floor(a.minZ)>>4);
            var saved=tag(bar);
            expected.put(saved.read("UUID",UUIDUtil.CODEC).orElseThrow(),bar);
            chunks.computeIfAbsent(key,c->new ListTag()).add(saved);
        }
        try(var store=new RegionFileStorage(info,dir,false)) {
            for(var entry:chunks.entrySet()) {
                var root=new CompoundTag();
                root.putInt("DataVersion", Region.VERSION);
                root.store("Position", ChunkPos.CODEC,entry.getKey());
                root.put("Entities",entry.getValue());
                store.write(entry.getKey(),root);
            }
        }
        Set<UUID> seen=new HashSet<>();
        try(var store=new RegionFileStorage(info,dir,false)) {
            for(var entry:chunks.entrySet()) {
                var root=store.read(entry.getKey());
                if(!root.read("Position",ChunkPos.CODEC).orElseThrow().equals(entry.getKey()) ||
                   !root.getList("Entities").orElseThrow().equals(entry.getValue())) throw new IOException("Bad display chunk");
                for(var item:root.getList("Entities").orElseThrow()) {
                    var e=item.asCompound().orElseThrow();
                    var id=e.read("UUID",UUIDUtil.CODEC).orElseThrow();
                    if(!seen.add(id))throw new IOException("Duplicate display");
                    var bar=Objects.requireNonNull(expected.remove(id));
                    checkTransform(bar,e.read("Pos",Vec3.CODEC).orElseThrow(),
                            e.read("transformation",Transformation.EXTENDED_CODEC).orElseThrow());
                    if(e.read("block_state",BlockState.CODEC).orElseThrow()!=Architecture.base(bar.material))
                        throw new IOException("Display material changed");
                }
            }
        }
        if(!expected.isEmpty())throw new IOException("Missing details on readback");
        System.out.println("Verified "+seen.size()+" display records in "+chunks.size()+" entity chunks");
    }
}
