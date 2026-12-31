import java.io.*;
import java.nio.file.*;
import java.util.*;
import static java.lang.Math.*;

/** Anchor the small details to solid blocks. Geometry comes from the
 * same georeferenced mesh as the campus and is checked again on export. */
final class Landmarks extends Campus {
    record Part(String type,String name,double x,double y,double z,double a,double b,double c) {
        Part(String[] p) {
            this(p[0],p[1],Double.parseDouble(p[2]),Double.parseDouble(p[3]),Double.parseDouble(p[4]),
                    Double.parseDouble(p[5]),Double.parseDouble(p[6]),Double.parseDouble(p[7]));
        }
        double midX(){return (x+a)/2;}
        double midY(){return (y+b)/2;}
        double midZ(){return (z+c)/2;}
        void show(double dx,double dz) {
            Trim.bar(midX()+dx,y,midZ()+dz,a-x,b-y,c-z,name);
            Architecture.stat("north_"+type);
        }
    }
    static Part globe,inscription;
    static double signX,signZ;
    static final List<Part> arches=new ArrayList<>();
    static void core(Part p,BufferedWriter log)throws IOException {
        int x=(int)floor(p.midX()),z=(int)round(p.midZ());
        int bottom=(int)floor(p.y),top=(int)floor(p.midY());
        if(!(p.midZ()< -2850 && p.midX()< -2170 && top>bottom))
            throw new IOException("Check forecourt orientation");
        // The surrounding stone body was a hollow mesh. Add a structural
        // spine that remains in the world when displays are disabled.
        for(int j=z-1;j<=z;j++)for(int y=bottom-1;y>=bottom-8;y--) {
            if(get(x,y,j)==0)Architecture.put(x,y,j,Architecture.spec("bone_block",""),105);
            if(!Architecture.state(x,y,j).isSolidRender())throw new IOException("Unstable pedestal");
        }
        for(int y=bottom;y<=top;y++)for(int j=z-1;j<=z;j++) {
            if(get(x,y,j)!=0 && Architecture.grade(x,y,j)!=105)
                throw new IOException("Sculpture collision at "+x+" "+y+" "+j);
            Architecture.put(x,y,j,Architecture.spec(p.name,""),105);
            log.write("core\t"+p.name+"\t"+x+"\t"+y+"\t"+j+"\n");
            Architecture.stat("north_core");
        }
    }
    static void backing(Part p)throws IOException {
        // Snap the lettering as a unit onto the nearest uninterrupted
        // north-facing pair of exposed brick columns, without mirroring it.
        double best=Double.POSITIVE_INFINITY;
        for(int x=(int)floor(p.midX())-1;x<=ceil(p.midX())+1;x++)
            search:for(int z=(int)floor(p.z)-1;z<=ceil(p.z)+1;z++) {
                for(int i=x-1;i<=x;i++)for(int h=(int)floor(p.y);h<p.b;h++)
                    if(!blocks.get(get(i,h,z)).equals("bricks") || get(i,h,z-1)!=0)continue search;
                double distance=hypot(x-p.midX(),z-p.z);
                if(distance<best){best=distance;signX=x;signZ=z;}
            }
        if(best>1.2)throw new IOException("Unable to locate north facade for inscription");
    }
    static void cap(Part p,BufferedWriter log)throws IOException {
        int y=(int)floor(p.y);
        int cover=Architecture.spec(p.name,"type=bottom");
        int fascia=Architecture.spec("polished_diorite","");
        // An almost horizontal 11.5 cm cornice otherwise appears as
        // discontinuous black full blocks punched through the pale fascia.
        for(int x=(int)floor(p.x);x<p.a;x++)for(int z=(int)floor(p.z);z<p.c;z++) {
            if(get(x,y,z)!=0 || Architecture.grade(x,y-2,z)!=105 ||
               get(x,y-2,z)!=fascia || Architecture.grade(x,y-1,z)!=105)continue;
            Architecture.put(x,y-1,z,fascia,105);
            Architecture.put(x,y,z,cover,105);
            log.write("cap\t"+p.name+"\t"+x+"\t"+y+"\t"+z+"\n");
            Architecture.stat("north_cap");
        }
        if(Architecture.stats.getOrDefault("north_cap",0)<20)
            throw new IOException("Incomplete portico fascia");
    }
    static void arch(Part p,BufferedWriter log)throws IOException {
        if(round(p.a-p.x)!=4 || round(p.b-p.y)!=6)
            throw new IOException("Recheck central arch dimensions");
        int x=(int)round(p.midX()),z=(int)floor(p.midZ()),y=(int)round(p.y);
        int face=p.type.equals("arch_north")?-1:1;
        int glass=Architecture.spec(p.name,""),stone=Architecture.spec("polished_andesite","");
        for(int j=0;j<6;j++)for(int i=-2;i<=1;i++) {
            int h=y+j,u=x+i;
            boolean shoulder=j==5 && (i==-2 || i==1);
            if(Architecture.grade(u,h,z)>155)throw new IOException("Arch over another assembly");
            for(int v:new int[]{z-1,z+1}) {
                int rank=Architecture.grade(u,h,v);
                // Clear only the second skin at the glass. Do not cut a
                // room partition, another assembly, or the tiled roof.
                if((rank==110 || rank==145) && !shoulder)
                    Architecture.put(u,h,v,0,0);
            }
            Architecture.put(u,h,z,shoulder?stone:glass,200);
        }
        // The arched rim is mounted over the face of the reveal, outside
        // the two stepped stone shoulders. Otherwise the shoulders occlude it.
        double front=z+.5+face*.565;
        Trim.bar(x,y,front,.103,5.95,.11,"iron_block");
        Trim.bar(x,y+3.74,front,3.99,.116,.114,"iron_block");
        for(int s:new int[]{-1,1}) {
            Trim.bar(x+1.93*s,y,front,.112,4.8,.114,"polished_andesite");
            Trim.line(x+s*.72,y+4.44,front,1.44,1.36*s,0,.1,"iron_block");
        }
        for(int i=0;i<10;i++) {
            double a=PI*i/10,b=PI*(i+1)/10;
            Trim.line(x+.95*(cos(a)+cos(b)),y+3.8+.95*(sin(a)+sin(b)),front,
                    1.9*(cos(b)-cos(a)),1.9*(sin(b)-sin(a)),0,.11,"polished_andesite");
        }
        arches.add(p);
        log.write(p.type+"\t"+p.name+"\t"+x+"\t"+y+"\t"+z+"\n");
        Architecture.stat(p.type);
    }
    static void verify()throws IOException {
        for(var p:arches) {
            int x=(int)round(p.midX()),z=(int)floor(p.midZ()),y=(int)round(p.y);
            for(int h=0;h<6;h++)for(int i=-2;i<=1;i++) {
                if(h==5 && (i==-2 || i==1))continue;
                var state=Architecture.state(x+i,y+h,z);
                if(!blocks.get(get(x+i,y+h,z)).equals(p.name) ||
                   !state.getValue(i<0 ? net.minecraft.world.level.block.IronBarsBlock.EAST :
                                      net.minecraft.world.level.block.IronBarsBlock.WEST))
                    throw new IOException("Disconnected fanlight at "+x+","+y+","+z);
            }
            Architecture.stat("arch_checked");
        }
    }
    static void screen(Part panel,List<Part> parts,BufferedWriter log)throws IOException {
        // The two fitted rooms face east. Retain a physical six-by-three
        // screen. The small height diagram sits on its exposed west face.
        int x=(int)floor(panel.midX()),z=(int)round(panel.midZ()),y=(int)round(panel.y);
        int board=Architecture.spec(panel.name,"");
        for(int j=y;j<y+3;j++)for(int k=z-3;k<z+3;k++) {
            if(Architecture.grade(x,j,k)>155 || get(x-1,j,k)!=0)
                throw new IOException("Check "+panel.type+" at "+x+","+j+","+k+" "+blocks.get(get(x-1,j,k)));
            Architecture.put(x,j,k,board,160);
        }
        log.write(panel.type+"\t"+panel.name+"\t"+x+"\t"+y+"\t"+z+"\n");
        for(double j:new double[]{y-.085,y+3})
            Trim.bar(x-.044,j,z,.088,.085,6.16,"gray_concrete");
        for(double k:new double[]{z-3.04,z+3.04})
            Trim.bar(x-.044,y,k,.088,3,.08,"gray_concrete");
        String key=panel.type.replace("screen","curve");
        for(var p:parts)if(p.type.equals(key)) {
            Trim.line(x-.032,p.midY(),p.midZ()+z-panel.midZ(),0,p.b-p.y,p.c-p.z,.062,p.name);
            Architecture.stat("screen_strokes");
        }
    }

    static void apply(Path input,Path out)throws IOException {
        ArrayList<Part> parts=new ArrayList<>();
        var rows=Files.readAllLines(input.resolve("landmarks.tsv"));
        for(var row:rows.subList(1,rows.size()))parts.add(new Part(row.split("\t")));
        globe=parts.stream().filter(p->p.type.equals("core")).findFirst().orElseThrow();
        inscription=parts.stream().filter(p->p.type.equals("backing")).findFirst().orElseThrow();
        backing(inscription);
        try(var log=Files.newBufferedWriter(out.resolve("north.tsv"))) {
            log.write("detail\tmaterial\tx\ty\tz\n");
            core(globe,log);
            log.write("backing\tbricks\t"+(int)signX+"\t"+(int)floor(inscription.midY())+"\t"+(int)signZ+"\n");
            for(var p:parts)switch(p.type) {
                case "orb" -> p.show(0,0);
                case "stroke" -> p.show(signX-inscription.midX(),signZ-inscription.z-.01);
                case "rib" -> {
                    int x=(int)floor(p.midX()),z=(int)floor(p.z);
                    if(!Architecture.state(x,(int)floor(p.midY()),z).isSolidRender())
                        throw new IOException("No pedestal facing");
                    Trim.bar(p.midX(),p.y,z-.06,p.a-p.x,p.b-p.y,.145,p.name);
                    Architecture.stat("north_rib");
                }
                case "cap" -> cap(p,log);
                case "arch_north","arch_south" -> arch(p,log);
                case "screen218","screen223" -> screen(p,parts,log);
                case "core","backing","curve218","curve223" -> {}
                default -> throw new IOException("Unknown foreground detail "+p.type);
            }
        }
    }
}
