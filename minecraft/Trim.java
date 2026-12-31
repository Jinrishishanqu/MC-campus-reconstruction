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
import org.joml.Vector3f;

/** Small non-colliding details on physical Mining Building blocks. The
 * windows and desks are still usable when display entities are hidden. */
final class Trim extends Campus {
    record Bar(AABB box, int material) {}
    static final Map<Long, List<Bar>> visible=new HashMap<>();
    static final List<Bar> bars=new ArrayList<>();
    record Sheet(double x,double y,double z,boolean wide) {}
    static final List<Sheet> sheets=new ArrayList<>();
    static void paper(double[] v,int n) {
        if(n%72!=0)throw new IllegalArgumentException("Expected six-sided paper meshes");
        for(int i=0;i<n;i+=72) {
            double x=0,y=0,z=0,x0=v[i],x1=x0,z0=v[i+2],z1=z0;
            for(int j=i;j<i+72;j+=3) {
                x+=v[j];y+=v[j+1];z+=v[j+2];
                x0=Math.min(x0,v[j]);x1=Math.max(x1,v[j]);
                z0=Math.min(z0,v[j+2]);z1=Math.max(z1,v[j+2]);
            }
            sheets.add(new Sheet(x/24,y/24,z/24,x1-x0>z1-z0));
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
            bar(u+.5,y+.502,v+.5,paper.wide?.66:.48,.023,paper.wide?.48:.66,"white_concrete");
            Architecture.stat("sheet_placed");
        }
    }
    static void bar(double x,double y,double z,double w,double h,double d,String material) {
        var a=new AABB(x-w/2,y,z-d/2,x+w/2,y+h,z+d/2);
        var b=new Bar(a,id(material));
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
        var pos=new Vec3(a.minX,a.minY,a.minZ);
        var scale=new Vector3f((float)a.getXsize(),(float)a.getYsize(),(float)a.getZsize());
        e.putString("id","minecraft:block_display");
        e.store("Pos",Vec3.CODEC,pos);
        e.store("Motion",Vec3.CODEC,Vec3.ZERO);
        var rot=new ListTag();
        rot.add(FloatTag.valueOf(0));rot.add(FloatTag.valueOf(0));
        e.put("Rotation",rot);
        e.store("UUID",UUIDUtil.CODEC,UUID.nameUUIDFromBytes(("csu/mining/"+b).getBytes(StandardCharsets.UTF_8)));
        e.store("transformation",Transformation.EXTENDED_CODEC,new Transformation(null,null,scale,null));
        e.store("block_state",BlockState.CODEC,Architecture.base(b.material));
        e.putFloat("view_range",.5f);
        e.putFloat("width",2*Math.max(scale.x,scale.z)+.1f);
        e.putFloat("height",scale.y+.1f);
        return e;
    }

    static void write(Path out) throws IOException {
        var dir=out.resolve("world/dimensions/minecraft/overworld/entities");
        var info=new RegionStorageInfo("csu", Level.OVERWORLD,"entities");
        var chunks=new LinkedHashMap<ChunkPos,ListTag>();
        for(var bar:bars) {
            AABB a=bar.box;
            var key=new ChunkPos((int)Math.floor(a.minX)>>4,(int)Math.floor(a.minZ)>>4);
            chunks.computeIfAbsent(key,c->new ListTag()).add(tag(bar));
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
                    if(!seen.add(e.read("UUID",UUIDUtil.CODEC).orElseThrow()))throw new IOException("Duplicate display");
                    e.read("Pos",Vec3.CODEC).orElseThrow();
                    e.read("transformation",Transformation.EXTENDED_CODEC).orElseThrow();
                    e.read("block_state",BlockState.CODEC).orElseThrow();
                }
            }
        }
        System.out.println("Verified "+seen.size()+" display records in "+chunks.size()+" entity chunks");
    }
}
