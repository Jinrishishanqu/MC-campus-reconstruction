import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.chunk.LevelChunkSection;

/** Horizontal plans sampled from the decoded world, one at each floor datum.
 * Above-floor furniture, doors and glazing are distinct from an empty stairwell. */
final class TeachingSections {
    record Slice(String wing,int level,int feet,int x,int z,int w,int h,char[] pixels) {
        char sample(LevelChunkSection[] parts,int i,int k) {
            var chest=PassageAudit.at(parts,i,feet+1,k);
            var leg=PassageAudit.at(parts,i,feet,k);
            var base=PassageAudit.at(parts,i,feet-1,k);
            if(chest.getBlock() instanceof DoorBlock)return 'D';
            if(chest.getBlock() instanceof TrapDoorBlock ||
               (chest.getBlock() instanceof SlabBlock &&
                (leg.getBlock() instanceof IronBarsBlock || leg.isAir())))return 'F';
            if(chest.getBlock() instanceof IronBarsBlock)
                return chest.getBlock()==Blocks.IRON_BARS?'R':'G';
            if(leg.getBlock() instanceof StairBlock || base.getBlock() instanceof StairBlock)return 'S';
            if(!chest.isAir())return PassageAudit.symbol(chest);
            if(!leg.isAir())return PassageAudit.symbol(leg);
            return base.isAir()?' ':'·';
        }
        void read(int x0,int z0,LevelChunkSection[] parts) {
            if(x0>=x+w || z0>=z+h || x0+16<=x || z0+16<=z)return;
            for(int k=Math.max(z,z0);k<Math.min(z+h,z0+16);k++)
                for(int i=Math.max(x,x0);i<Math.min(x+w,x0+16);i++)
                    pixels[(k-z)*w+i-x]=sample(parts,i,k);
        }
    }

    final List<Slice> views=new ArrayList<>();
    TeachingSections(Path base)throws IOException {
        for(String row:Files.readAllLines(base.resolveSibling("teaching-levels.tsv"))) {
            String[] p=row.split("\t");
            int x=Integer.parseInt(p[3]),z=Integer.parseInt(p[4]);
            int w=Integer.parseInt(p[5])-x,h=Integer.parseInt(p[6])-z;
            char[] src=new char[w*h];
            // Some outer rows extend past the edge of the saved campus.
            Arrays.fill(src,' ');
            views.add(new Slice(p[0],Integer.parseInt(p[1]),Integer.parseInt(p[2]),x,z,w,h,src));
        }
    }
    void capture(int cx,int cz,LevelChunkSection[] parts) {
        for(var v:views)v.read(cx*16,cz*16,parts);
    }
    void write(Path base)throws IOException {
        try(var f=Files.newBufferedWriter(base.resolve("teaching-sections.tsv"))) {
            f.write("wing\tlevel\tfeet\tx\tz\tcells\n");
            for(var v:views)for(int j=0;j<v.h;j++)
                f.write(v.wing+"\t"+v.level+"\t"+v.feet+"\t"+v.x+"\t"+(v.z+j)+"\t"+
                        new String(v.pixels,j*v.w,v.w)+"\n");
        }
    }
}
