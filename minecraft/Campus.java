import java.io.*;
import java.nio.file.*;
import java.util.*;
import static java.lang.Math.*;

/** Rasterise the campus in world coordinates, preserving rooms and layered roads. */
public class Campus {
    static final int ORIGIN = 16;
    static final double SCALE = 2;
    static double height(double relative) {
        return ORIGIN + SCALE * min(relative,100) + .60 * max(relative-100,0);
    }

    // High byte = material precedence, low byte = world palette index.
    static final List<String> blocks = new ArrayList<>(List.of("air"));
    static int id(String name) {
        int k = blocks.indexOf(name);
        if (k >= 0) return k;
        if (blocks.size() >= 256) throw new IllegalStateException(name);
        blocks.add(name);
        return blocks.size()-1;
    }
    static final int WATER=id("water"), STONE=id("stone"), DIRT=id("dirt"), BANK=id("andesite"),
        POST=id("iron_bars"), LEAF=id("oak_leaves"), LIGHT=id("sea_lantern");
    static final int[] DX={-1,1,0,0}, DZ={0,0,-1,1};
    static final class Chunk {
        final int x,z;
        final char[][] sections = new char[24][];
        // Optional exact states per section, separate from material and priority.
        char[][] states;
        int state(int section, int index) {
            if (states==null || states[section]==null) return 0;
            return states[section][index];
        }
        // Store one grade per column separately. Never fill a building to its roof.
        final int[] terrain = new int[256];
        final short[] lower = new short[256];
        final short[] inside = new short[256];
        Chunk(int cx,int cz) { x=cx; z=cz; }
        int get(int col,int y) {
            if (y < -64 || y >= 320) return 0;
            char[] s=sections[(y+64)>>4];
            return s==null ? 0 : s[((y&15)<<8)+col];
        }
        void set(int col,int y,int code) {
            int sy=(y+64)>>4;
            if (sy<0 || sy>=24) throw new IllegalArgumentException("Outside build height "+y);
            char[] s=sections[sy];
            if (s==null) sections[sy]=s=new char[4096];
            int j=((y&15)<<8)+col;
            if ((s[j]>>8) <= (code>>8)) s[j]=(char)code;
        }
    }
    static final Chunk[][] grid = new Chunk[2048][2048];
    static final ArrayList<Chunk> chunks = new ArrayList<>();
    static int column(int x,int z) { return (x&15)+((z&15)<<4); }
    static Chunk at(int x,int z) { return grid[(x>>4)+1024][(z>>4)+1024]; }
    static Chunk ensure(int x,int z) {
        Chunk c=at(x,z);
        if (c==null) {
            c=new Chunk(x>>4,z>>4);
            grid[c.x+1024][c.z+1024]=c;
            chunks.add(c);
        }
        return c;
    }
    static int get(int x,int y,int z) {
        Chunk c=at(x,z);
        return c==null ? 0 : c.get(column(x,z),y)&255;
    }

    static final int NORMAL=0, GROUND=1, TUNNEL=2, INTERIOR=3, WINDOW=4, STRIPE=5;
    static final Details details=new Details();
    record Paint(int code, int mode, boolean narrow) {}
    static Paint material(String role,String family,String name,String block) {
        boolean line=name.equals("lane") || name.equals("cycleedge") || name.equals("markwhite")
            || (role.equals("pitch") && name.equals("white")) || name.equals("volleyline");
        int b=id(block), mode=NORMAL;
        int p=switch(role) {
            case "land","ridge" -> 15;
            case "ground" -> 35;
            case "canopy","trees","planting" -> 42;
            case "pitch","works" -> 51;
            case "building" -> 90;
            case "inside" -> 110;
            case "fenestration" -> 120;
            case "fitting" -> 105;
            default -> 70;
        };
        if (role.equals("canopy")) b=name.equals("fir2") ? LEAF : id("spruce_leaves");
        if (name.equals("ballmesh") || name.equals("netting")) b=id("gray_stained_glass");
        if (role.equals("ridge") || role.equals("land") || role.equals("ground")) {
            p=switch(name) {
                case "soil","talus" -> 2;
                case "lawn","bank" -> 10;
                case "lime","field" -> 16;
                case "water" -> 23;
                case "plaza","gravel","base" -> 24;
                case "path","stone" -> 26;
                case "paver","redpath" -> 28;
                case "road" -> 30;
                case "lane","cycleedge" -> 32;
                default -> role.equals("ridge") ? 10 : 36;
            };
            if (p<=32) mode=GROUND;
        }
        if (family.equals("deck") && (name.equals("paver") || name.equals("road")))p=Paving.DECK;
        if (role.equals("underpass") && name.equals("road")) { mode=TUNNEL; p=Paving.UNDER; }
        if (role.equals("inside") && switch(family) {
            case "","flight","tribune","garage","entry","minelecture","meeting","minereport","auditorium" -> true;
            default -> false;
        }) mode=INTERIOR;
        if (family.equals("garage") && name.equals("parkfloor")) p=111;
        if (role.equals("inside") && name.equals("pooldeck")) p=113;
        if (family.equals("tribune") && (name.equals("arenaedge") || name.equals("gymapron")))p=112;
        if (family.equals("auditorium") && switch(name) {
            case "base","tile","courtwood","geogrey","framegrey","creamfloor","nonslip" -> true;
            default -> false;
        })p=112;
        if (family.equals("scissor") && (name.equals("nonslip") || name.equals("stone"))) p=112;
        if (family.equals("flight") && switch(name) {
            case "creamfloor","nonslip","btile","bmarble","stone","paver","linoleum","alcove","woodfloor" -> true;
            default -> false;
        }) p=112;
        if ((family.equals("outdoorsteps") || family.equals("entry")) && switch(name) {
            case "stone","paver","tile","creamfloor","nonslip","mineplinth","gymapron","pewter","metal",
                 "plaza","bmarble","ylstone","yljoint","ylbase","base" -> true;
            default -> false;
        }) p=113;
        if (b==WATER && mode!=GROUND) p=68;
        if (block.endsWith("glass")) p=145;
        if (line && mode!=GROUND) p=125;
        if (name.equals("lane") && (mode==GROUND || family.equals("deck") || role.equals("underpass")))
            mode=STRIPE;
        if (family.equals("crosswalk") && (name.equals("white") || name.equals("lane")))mode=STRIPE;
        if (block.equals("sea_lantern") || block.endsWith("froglight")) p=155;
        if (block.endsWith("_log")) p=50;
        if (switch(name) {
            case "roof","ylroof","roofgrey","minetile","oiltile","darktile","tealtile" -> true;
            default -> false;
        }) p=114;
        boolean trace=line || block.endsWith("_log") || p==155
                || name.equals("netpost") || name.equals("steelrod") || name.equals("bamboostem");
        return new Paint((p<<8)|b,mode,trace);
    }

    static void draw(int x,int y,int z,Paint mat,boolean horizontal) {
        if(mat.mode==STRIPE) {
            Paving.line(x,y,z,mat.code&255);
            return;
        }
        Chunk c=ensure(x,z);
        int col=column(x,z),code=mat.code;
        if (mat.mode==GROUND && horizontal) {
            int old=c.terrain[col];
            if (code>>8 >= (old&65535)>>8)
                c.terrain[col]=((y+64)<<16)|code;
            return;
        }
        if (mat.mode==TUNNEL && horizontal) c.lower[col]=(short)(y+64);
        if (mat.mode==INTERIOR && horizontal && (c.inside[col]==0 || y+64<c.inside[col]))
            c.inside[col]=(short)(y+64);
        c.set(col,y,code);
    }

    // Project on the dominant plane to keep vertical walls, roof slopes and thin
    // floor plates. Long narrow painted lines use a centre line as a fallback.
    static void face(double[] v,int a,int b,int c,Paint mat) {
        double ux=v[b]-v[a], uy=v[b+1]-v[a+1], uz=v[b+2]-v[a+2];
        double vx=v[c]-v[a], vy=v[c+1]-v[a+1], vz=v[c+2]-v[a+2];
        double nx=abs(uy*vz-uz*vy), ny=abs(uz*vx-ux*vz), nz=abs(ux*vy-uy*vx);
        int k=ny>=nx && ny>=nz ? 1 : nx>=nz ? 0 : 2;
        if (mat.mode==GROUND && (mat.code>>8)>2 && ny>1.e-7) k=1;
        int i=(k+1)%3,j=(k+2)%3;
        double ax=v[a+i],ay=v[a+j],az=v[a+k];
        double bx=v[b+i],by=v[b+j],cx=v[c+i],cy=v[c+j];
        double dx=bx-ax,dy=by-ay,ex=cx-ax,ey=cy-ay;
        double det=dx*ey-dy*ex;
        if (abs(det)<1.e-9) return;
        if (mat.mode==WINDOW) {
            details.raster(v,a,b,c,k,i,j,1./det);
            return;
        }
        double iz=v[b+k]-az,jz=v[c+k]-az;
        int left=(int)ceil(min(ax,min(bx,cx))-.500001);
        int right=(int)floor(max(ax,max(bx,cx))-.499999);
        int lo=(int)ceil(min(ay,min(by,cy))-.500001);
        int hi=(int)floor(max(ay,max(by,cy))-.499999);
        double inv=1.0/det;
        for (int r=lo;r<=hi;r++) {
            double ry=r+.5-ay;
            for (int s=left;s<=right;s++) {
                double rx=s+.5-ax;
                double u=(rx*ey-ry*ex)*inv,w=(dx*ry-dy*rx)*inv;
                if (u<-.000001 || w<-.000001 || u+w>1.000001) continue;
                int depth=(int)floor(az+iz*u+jz*w-(k==1?.5:0));
                if (k==1) draw(r,depth,s,mat,true);
                else if (k==0) draw(depth,s,r,mat,false);
                else draw(s,r,depth,mat,false);
            }
        }
        if (mat.narrow) {
            double d1=ux*ux+uy*uy+uz*uz,d2=vx*vx+vy*vy+vz*vz;
            double d3=(ux-vx)*(ux-vx)+(uy-vy)*(uy-vy)+(uz-vz)*(uz-vz);
            double len=sqrt(max(d1,max(d2,d3)));
            if (len<.26 || abs(det)>.92*len) return;
            int start=d3>d1 && d3>d2 ? b : a, end=d1>=d2 && d1>=d3 ? b : c;
            int n=(int)ceil(len*1.75);
            for (int t=0;t<=n;t++) {
                double f=t/(double)n;
                int x=(int)floor(v[start]+(v[end]-v[start])*f);
                int y=(int)floor(v[start+1]+(v[end+1]-v[start+1])*f-(k==1?.5:0));
                int z=(int)floor(v[start+2]+(v[end+2]-v[start+2])*f);
                draw(x,y,z,mat,k==1);
            }
        }
    }

    record Part(String key,String block,float[] pos,int[] index) {}

    // A pole is narrower than a cell. Sample its axis, then hang the light
    // at the fitted optical centre. This avoids detached clusters in the sky.
    static void lamp(Part[] mesh,double[] m) {
        int x=(int)floor(SCALE*m[3]),z=(int)floor(SCALE*m[11]),y=(int)round(height(m[7]));
        Part lit=Arrays.stream(mesh).filter(p->p.key.equals("lit")).findFirst().orElseThrow();
        double cx=0,cy=0,cz=0;
        for(int j=0;j<lit.pos.length;j+=3) {
            cx+=lit.pos[j]; cy+=lit.pos[j+1]; cz+=lit.pos[j+2];
        }
        double n=lit.pos.length/3.0;
        int u=(int)floor(SCALE*(m[3]+(m[0]*cx+m[1]*cy+m[2]*cz)/n));
        int v=(int)floor(SCALE*(m[11]+(m[8]*cx+m[9]*cy+m[10]*cz)/n));
        int h=(int)floor(height(m[7]+(m[4]*cx+m[5]*cy+m[6]*cz)/n));
        for(int j=y;j<h;j++)ensure(x,z).set(column(x,z),j,(65<<8)|POST);
        for(int j=x;j!=u;j+=Integer.signum(u-x))ensure(j,z).set(column(j,z),h,(65<<8)|BANK);
        for(int j=z;j!=v;j+=Integer.signum(v-z))ensure(u,j).set(column(u,j),h,(65<<8)|BANK);
        ensure(u,v).set(column(u,v),h,(155<<8)|LIGHT);
    }
    static void readScene(Path file) throws IOException {
        try (var in=new DataInputStream(new BufferedInputStream(Files.newInputStream(file),1<<20))) {
            Part[][] meshes=new Part[in.readInt()][];
            for (int i=0;i<meshes.length;i++) {
                meshes[i]=new Part[in.readInt()];
                for (int j=0;j<meshes[i].length;j++) {
                    String key=in.readUTF(),block=in.readUTF();
                    float[] pos=new float[3*in.readInt()];
                    for (int l=0;l<pos.length;l++) pos[l]=in.readFloat();
                    int[] index=new int[3*in.readInt()];
                    for (int l=0;l<index.length;l++) index[l]=3*in.readInt();
                    meshes[i][j]=new Part(key,block,pos,index);
                }
            }
            int count=in.readInt();
            double[] m=new double[12],world=new double[0];
            long faces=0;
            for (int i=0;i<count;i++) {
                Part[] mesh=meshes[in.readInt()];
                String role=in.readUTF(), family=in.readUTF();
                for (int l=0;l<12;l++) m[l]=in.readDouble();
                boolean fitted=family.startsWith("gdpc_");
                if (fitted) family=family.substring(5);
                if(family.equals("mineletters"))continue; // raised strokes from landmarks.tsv
                boolean report=family.equals("minereport");
                boolean cove=family.startsWith("cove");
                boolean classroom=family.startsWith("classcap_");
                int cap=cove ? Integer.parseInt(family.substring(4)) :
                        classroom ? Integer.parseInt(family.substring(9)) :
                        family.startsWith("litcap_") ? Integer.parseInt(family.substring(7)) : 0;
                if (fitted && !Details.window(family)) continue;
                if(family.equals("light")) {
                    lamp(mesh,m);
                    for (Part part:mesh) faces+=part.index.length/3;
                    continue;
                }
                double base=height(m[7]);
                if(family.equals("clubtable") || family.equals("meeting") || report) {
                    // These meshes use building-local coordinates, with feet
                    // on the room floor, unlike normal floor-local instances.
                    double lowest=Double.POSITIVE_INFINITY;
                    for(Part part:mesh)
                        for(int j=1;j<part.pos.length;j+=3)lowest=min(lowest,part.pos[j]);
                    base=height(m[7]+m[5]*lowest);
                }
                boolean window=Details.window(family);
                if(window)details.windows++;
                for (Part part:mesh) {
                    boolean flush=classroom && (part.key.equals("ceiltile") || part.key.equals("striplight"));
                    if(classroom && !flush && switch(part.key) {
                        case "pewter","inox","pendant","metal","galv","milk","sky","frameblack" -> true;
                        default -> false;
                    })continue;
                    if(part.key.equals("spheremetal"))continue; // fitted core and curved surface
                    if(report && switch(part.key) {
                        case "frameblack","minescreen","geolight","geosky" -> true;
                        default -> false;
                    }) continue; // screen and elevation curves in Landmarks
                    if(fitted && (part.block.endsWith("glass") || family.equals("mineframe") ||
                            (family.equals("academicwindow") && !(part.key.equals("linen") || part.key.equals("alcove")))))
                        continue;
                    Paint mat=material(role,family,part.key,part.block);
                    boolean lit=cap!=0 && mat.code>>8==155;
                    if(cove && part.key.equals("striplight"))mat=new Paint(mat.code,NORMAL,false);
                    if(window)mat=new Paint(mat.code,WINDOW,false);
                    String top=Details.tabletop(family,part.key);
                    Paint slab=top==null?null:new Paint((132<<8)|id(top),NORMAL,false);
                    float[] a=part.pos;
                    if(world.length<a.length) world=new double[a.length];
                    for (int j=0;j<a.length;j+=3) {
                        double x=a[j],y=a[j+1],z=a[j+2];
                        world[j]=SCALE*(m[0]*x+m[1]*y+m[2]*z+m[3]);
                        world[j+1]=height(m[4]*x+m[5]*y+m[6]*z+m[7]);
                        // A strip lamp is a single plane of light. Vertical
                        // faces on a 2 cm strip must never reach the next room.
                        if(flush)world[j+1]=cap+.75;
                        else if(classroom && part.key.equals("projector"))world[j+1]=cap-.25;
                        else if(cove || lit)world[j+1]=cove?cap+1.:min(world[j+1],cap+.9);
                        world[j+2]=SCALE*(m[8]*x+m[9]*y+m[10]*z+m[11]);
                    }
                    if(flush && part.key.equals("striplight")) {
                        Teaching.lights(world,a.length,cap,mat);
                        faces+=part.index.length/3;
                        continue;
                    }
                    if(flush)mat=new Paint((113<<8)|(mat.code&255),NORMAL,false);
                    if(family.equals("teachhall") && part.key.equals("tile"))
                        Teaching.columns(world,a.length);
                    // A sheet of paper sampled as a full cube can displace a
                    // complete desk. Snap it back to a real fitted tabletop.
                    if((family.equals("minelecture") || family.equals("meeting") || report) && part.key.equals("paper")) {
                        Trim.paper(world,a.length,report);
                        continue;
                    }
                    int[] idx=part.index;
                    for (int j=0;j<idx.length;j+=3) {
                        int a0=idx[j],b0=idx[j+1],c0=idx[j+2];
                        if(slab==null || !details.top(world,a0,b0,c0,base,slab))
                            face(world,a0,b0,c0,mat);
                    }
                    if(window)details.flush(mat);
                    faces+=idx.length/3;
                }
            }
            if (in.read()!=-1) throw new IOException("Trailing instance data");
            System.out.printf("%d window modules, %d off-centre face hits, %d desk triangles%n",
                    details.windows,details.edges,details.tops);
            System.out.printf("%d nodes / %d triangles / %d chunks%n",count,faces,chunks.size());
        }
    }

    static void finishTerrain() {
        long columns=0, trenches=0;
        for (Chunk c:chunks) {
            for (int j=0;j<256;j++) {
                int v=c.terrain[j], y=(v>>16)-64, code=v&65535;
                int road=c.lower[j]-64;
                // Keep the top deck and the lower roadway separate. Don't pack
                // the underground level or the air above the underpass with dirt.
                if (road>-64) {
                    for (int k=1;k<=6;k++) c.set(j,road-k,256|STONE);
                    trenches++;
                }
                if (v==0) continue;
                columns++;
                boolean water=(code&255)==WATER;
                int floor=c.inside[j]-64;
                if (floor>-64 && floor<y && y-floor<=16) {
                    y=floor;
                    code=256|STONE;
                    water=false;
                }
                if (road>-64 && y<road+6) continue;
                c.set(j,y,code);
                int depth=road>-64 ? min(y-road-6,2) : 7;
                for (int k=1;k<=depth;k++) {
                    int b=water ? (k==1 ? WATER : BANK) : (k<3 ? DIRT : STONE);
                    c.set(j,y-k,256|b);
                }
            }
        }
        System.out.printf("%d graded columns, %d underpass columns%n",columns,trenches);
        // Prevent water updates from spilling out of shorelines or swimming pools.
        long wet=0;
        for (Chunk c:List.copyOf(chunks)) {
            for (int s=0;s<24;s++) {
                char[] section=c.sections[s];
                if (section==null) continue;
                for (int j=0;j<4096;j++) if ((section[j]&255)==WATER) {
                    wet++;
                    int x=16*c.x+(j&15), z=16*c.z+((j>>4)&15), y=16*s-64+(j>>8);
                    if (get(x,y-1,z)==0) c.set(j&255,y-1,256|BANK);
                    for (int d=0;d<4;d++) {
                        int u=x+DX[d],v=z+DZ[d];
                        if (get(u,y,v)==0) ensure(u,v).set(column(u,v),y,256|BANK);
                    }
                }
            }
        }
        System.out.printf("%d water blocks%n",wet);
    }

    static int[] stand(double x,double y,double z,int radius,double... target) {
        double best=Double.POSITIVE_INFINITY;
        int[] result=null;
        for(int u=(int)floor(x)-radius;u<=(int)floor(x)+radius;u++)
        for(int v=(int)floor(z)-radius;v<=(int)floor(z)+radius;v++)
        for(int h=(int)round(y)-3;h<=(int)round(y)+3;h++) {
            int b=get(u,h-1,v);
            if (b==0 || b==WATER || !Architecture.support(b)) continue;
            if (get(u,h,v)!=0 || get(u,h+1,v)!=0) continue;
            double dist=pow(u+.5-x,2)+pow(v+.5-z,2)+3*pow(h-y,2);
            if(dist>=best)continue;
            if (get(u,h+2,v)!=0) dist+=3;
            if (target.length!=0) {
                // Keep the player at floor level and look past desks and railings.
                double dx=target[0]-u-.5,dz=target[1]-v-.5, len=max(1,hypot(dx,dz));
                for(int j=1;j<=min(6,2*len);j++) {
                    double f=.5*j/len;
                    int k=get((int)floor(u+.5+f*dx),(int)floor(h+1.62+(target[2]-h-1.62)*f),(int)floor(v+.5+f*dz));
                    if(k!=0 && !blocks.get(k).endsWith("glass") && !blocks.get(k).endsWith("_pane") && !blocks.get(k).endsWith("_slab")) {
                        dist+=5*(7-j); break;
                    }
                }
            }
            if (dist<best && Walking.exit(new Walking.Point(u,h,v))) {
                best=dist;
                result=new int[]{u,h,v};
            }
        }
        return result;
    }
    static void views(Path source,Path out) throws IOException {
        try (var writer=Files.newBufferedWriter(out.resolve("spots.tsv"));
             var log=Files.newBufferedWriter(out.resolve("landings.tsv"))) {
            log.write("key\twanted_x\twanted_y\twanted_z\tx\ty\tz\thorizontal_m\tvertical_m\n");
            for(String s:Files.readAllLines(source.resolve("views.tsv"))) {
                String[] p=s.split("\t");
                double x=Double.parseDouble(p[1])*SCALE,z=-Double.parseDouble(p[2])*SCALE;
                double y=height(Double.parseDouble(p[3])-1.62);
                int[] a=stand(x,y,z,6,Double.parseDouble(p[4])*SCALE,-Double.parseDouble(p[5])*SCALE,
                        height(Double.parseDouble(p[6])));
                if (a==null) continue; // aerial and off-site cameras
                log.write(String.format(Locale.ROOT,"%s\t%.3f\t%.3f\t%.3f\t%d\t%d\t%d\t%.3f\t%.3f%n",
                    p[0],x,y,z,a[0],a[1],a[2],hypot(a[0]+.5-x,a[2]+.5-z)/SCALE,(a[1]-y)/SCALE));
                double dx=Double.parseDouble(p[4])*SCALE-a[0]-.5, dz=-Double.parseDouble(p[5])*SCALE-a[2]-.5;
                int yaw=(int)round(toDegrees(atan2(-dx,dz)));
                int pitch=(int)round(toDegrees(atan2(a[1]+1.62-height(Double.parseDouble(p[6])),hypot(dx,dz))));
                writer.write(String.join("\t",p[0],""+a[0],""+a[1],""+a[2],""+yaw,""+pitch,
                        blocks.get(get(a[0],a[1]-1,a[2])))+"\n");
            }
        }
    }

    public static void main(String[] args) throws IOException {
        Path source=Path.of(args[0]), out=Path.of(args[1]);
        Files.createDirectory(out);
        readScene(source.resolve("scene.bin"));
        finishTerrain();
        Paving.portals();
        Paving.paint();
        Architecture.apply(source,out);
        views(source,out);
        Files.write(out.resolve("palette.txt"),blocks);
        Survey.test(source,out);
        if (args.length==2) {
            Region.write(out,chunks);
            Trim.write(out);
            Preview.render(source,out);
        }
    }
}
