import java.io.*;
import java.nio.file.*;
import java.util.*;

/** A centreline is a colour on an existing lane. It must never introduce
 * its own elevation. Keep the deck, low road and ground as separate layers. */
final class Paving extends Campus {
    static final int DECK=71,UNDER=72;
    record Mark(int x,int y,int z,int colour) {}
    static final Set<Mark> lines=new HashSet<>();
    static void line(int x,int y,int z,int colour) { lines.add(new Mark(x,y,z,colour)); }
    static int family(int rank) {
        if(rank==DECK || rank==UNDER)return rank;
        if(rank>=24 && rank<=32)return GROUND;
        if(rank==111 || rank==113)return rank;
        return 0;
    }
    static void paint() {
        int painted=0;
        for(var m:lines) {
            for(int h:new int[]{m.y,m.y-1,m.y+1}) {
                int rank=Architecture.grade(m.x,h,m.z);
                if(family(rank)==0 || get(m.x,h+1,m.z)!=0)continue;
                ensure(m.x,m.z).set(column(m.x,m.z),h,(rank<<8)|m.colour);
                painted++;
                break;
            }
        }
        System.out.printf("Road paint: %d/%d samples on existing surfaces%n",painted,lines.size());
        Architecture.stats.put("line_painted",painted);
        Architecture.stats.put("line_unattached",lines.size()-painted);
        lines.clear();
    }

    // The vertical skirt of an adjacent terrain mesh can cross a tunnel
    // mouth even where the terrain heightmap itself has an opening.
    static void portals() {
        for(Chunk c:chunks)for(int j=0;j<256;j++)if(c.lower[j]!=0) {
            int y=c.lower[j]-64;
            if(c.get(j,y)>>8!=UNDER)continue;
            // Only remove continuous skirts that start in the travel lane.
            // Stop at the first separate layer, including a real soil ceiling.
            for(int h=1;h<=8 && c.get(j,y+h)==((2<<8)|DIRT);h++) {
                c.sections[(y+h+64)>>4][(((y+h)&15)<<8)+j]=0;
                Architecture.stat("underpass_soil_removed");
            }
        }
    }

    // Report edge walls and piers independently. A raised road surface
    // must have at least two clear blocks above the new slab.
    static void clearance(Path out)throws IOException {
        Map<String,Integer> classes=new TreeMap<>();
        for(Chunk c:chunks)for(int j=0;j<256;j++)if(c.lower[j]!=0) {
            int y=c.lower[j]-64,x=16*c.x+(j&15),z=16*c.z+(j>>4);
            boolean raised=Walking.slab(x,y+1,z) && Architecture.grade(x,y+1,z)==UNDER;
            int base=y+(raised?1:0),h=0;
            while(h<8 && get(x,base+1+h,z)==0)h++;
            int b=get(x,base+1+h,z);
            if((raised && h<2) || (h<4 && b==DIRT))
                throw new IOException("Underpass obstruction at "+x+" "+y+" "+z);
            String surface=raised?"slab":"road";
            String hit=h>=8?"-":blocks.get(b);
            classes.merge(surface+"\t"+(h+(raised?.5:0))+"\t"+hit,1,Integer::sum);
        }
        try(var log=Files.newBufferedWriter(out.resolve("underpass.tsv"))) {
            log.write("surface\tclearance_capped_at_8_cells\tceiling\tcolumns\n");
            for(var row:classes.entrySet())log.write(row.getKey()+"\t"+row.getValue()+"\n");
        }
    }

    static String slab(String material) {
        return switch(material) {
            case "stone_bricks" -> "stone_brick_slab";
            case "smooth_stone","polished_tuff","polished_andesite","andesite","stone","polished_diorite"
                -> material+"_slab";
            case "white_concrete","smooth_quartz","quartz_bricks","white_terracotta","bone_block" -> "smooth_quartz_slab";
            case "bricks" -> "brick_slab";
            case "pale_oak_planks" -> "pale_oak_slab";
            default -> null;
        };
    }

    // Support a half step on the LOWER side of a shallow rise. Do not cut
    // away a bridge, fill a lower carriageway, pave the verge, or leave a
    // slab outside its original road. Keep consecutive steep risers for
    // the directed stair pass. Candidate selection is order independent.
    static void gradeBreaks() {
        var candidates=new ArrayList<Mark>();
        int[] slab=new int[256];
        int count=blocks.size();
        for(int b=1;b<count;b++) {
            var name=slab(blocks.get(b));
            if(name!=null)slab[b]=Architecture.spec(name,"type=bottom");
        }
        for(var c:chunks)for(int s=0;s<24;s++) {
            var a=c.sections[s];
            if(a==null)continue;
            for(int i=0;i<4096;i++) {
                int type=family(a[i]>>8);
                if(type==0 || slab[a[i]&255]==0)continue;
                int x=16*c.x+(i&15),y=16*s-64+(i>>8),z=16*c.z+((i>>4)&15);
                if(c.get(i&255,y+1)!=0 || c.get(i&255,y+2)!=0 || c.get(i&255,y+3)!=0)continue;
                boolean slope=false,drop=false;
                for(int d=0;d<4;d++) {
                    int u=x+DX[d],v=z+DZ[d];
                    int high=Architecture.grade(u,y+1,v);
                    int other=family(high);
                    int next=Architecture.grade(u+DX[d],y+1,v+DZ[d]);
                    boolean joinsFootpath=(type==113 && high==28) || (other==113 && a[i]>>8==28);
                    // At the pool the apron meets a tiled floor. At the
                    // library the outdoor reading garden meets an oak floor.
                    boolean porch=(a[i]>>8==24 && other==113 && next==113 &&
                            blocks.get(get(u,y+1,v)).equals("polished_diorite")) ||
                        (type==113 && high==110 && next==110 && blocks.get(a[i]&255).equals("stone_bricks") &&
                            blocks.get(get(u,y+1,v)).equals("pale_oak_planks"));
                    boolean seam=type==113 && high==2 && get(u,y+1,v)==DIRT && (next==113 || next==28);
                    if((seam || ((other==type || joinsFootpath || porch) && slab[get(u,y+1,v)]!=0)) &&
                       get(u,y+2,v)==0 && get(u,y+3,v)==0) slope=true;
                    if(get(u,y,v)==0 && family(Architecture.grade(u,y-1,v))==type)drop=true;
                }
                if(slope && !drop)candidates.add(new Mark(x,y+1,z,slab[a[i]&255]));
            }
        }
        for(var p:candidates) {
            int rank=Architecture.grade(p.x,p.y-1,p.z);
            Architecture.put(p.x,p.y,p.z,p.colour,rank);
            Architecture.stat(switch(family(rank)) {
                case DECK -> "deck_slabs";
                case UNDER -> "underpass_slabs";
                case 111 -> "garage_slabs";
                case 113 -> "exterior_slabs";
                default -> "street_slabs";
            });
        }
    }
}
