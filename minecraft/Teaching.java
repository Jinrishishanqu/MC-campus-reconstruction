import java.io.*;
import java.nio.file.*;
import static java.lang.Math.*;

/** Fit the high hall and inter-building spans before pane connections are made. */
final class Teaching extends Campus {
    // Local.block exports six four-vertex faces. Two 69 cm faces can fall
    // in cells three blocks apart. Keep the shaft in its centre-sampled cells.
    static void columns(double[] v,int n) {
        int stride=24*3;
        if(n%stride!=0) throw new IllegalArgumentException("hall pier boxes");
        for(int j=0;j<n;j+=stride) {
            double[] lo={Double.MAX_VALUE,Double.MAX_VALUE,Double.MAX_VALUE};
            double[] hi={-Double.MAX_VALUE,-Double.MAX_VALUE,-Double.MAX_VALUE};
            for(int i=0;i<stride;i++) {
                lo[i%3]=min(lo[i%3],v[j+i]);
                hi[i%3]=max(hi[i%3],v[j+i]);
            }
            if(hi[1]-lo[1]<6 || hi[0]-lo[0]>1.5 || hi[2]-lo[2]>1.5)continue;
            for(int axis:new int[]{0,2}) {
                double a=floor(lo[axis]+.5)+.03,b=ceil(hi[axis]-.5)-.03;
                for(int i=j+axis;i<j+stride;i+=3)v[i]=v[i]==lo[axis]?a:b;
            }
            Architecture.stat("lobby_pier");
        }
    }

    // Read the axes of the actual light boxes. One line of real light
    // sources per luminaire, including oblique rows in the lecture halls.
    static void lights(double[] v,int n,int cap,Paint mat) {
        int stride=24*3;
        if(n%stride!=0)throw new IllegalArgumentException("teaching light boxes");
        for(int j=0;j<n;j+=stride) {
            double x=0,z=0;
            for(int i=j;i<j+stride;i+=3) { x+=v[i];z+=v[i+2]; }
            x/=24;z/=24;
            double xx=0,zz=0,xz=0;
            for(int i=j;i<j+stride;i+=3) {
                double u=v[i]-x,w=v[i+2]-z;
                xx+=u*u;zz+=w*w;xz+=u*w;
            }
            double angle=.5*atan2(2*xz,xx-zz),a=cos(angle),b=sin(angle),r=0;
            for(int i=j;i<j+stride;i+=3)
                r=max(r,abs((v[i]-x)*a+(v[i+2]-z)*b));
            int count=max(1,(int)round(2*r));
            for(int i=0;i<count;i++) {
                double s=i+.5-count*.5;
                draw((int)floor(x+a*s),cap,(int)floor(z+b*s),mat,true);
            }
            Architecture.stat("classroom_luminaire");
        }
    }

    static int block(String key) {
        int k=id(key);
        Architecture.base(k);
        return k;
    }
    static void set(int x,int y,int z,int b) {
        if(Architecture.grade(x,y,z)<190)Architecture.put(x,y,z,b,166);
    }
    static void hands(String[] p) {
        // The two rails of each flight share the clear width of the stair
        // template, including its three-block deep return landing.
        int x=Integer.parseInt(p[1]),y=Integer.parseInt(p[2]),z=Integer.parseInt(p[3]);
        int lower=Integer.parseInt(p[4]),upper=Integer.parseInt(p[5]),run=Integer.parseInt(p[6]);
        for(double offset:new double[]{.5,4.5}) {
            Trim.line(x+offset,y+lower*.5+2.19,z+run*.5,0,lower,run,.165,"smooth_quartz");
            Trim.line(x-offset,y+lower+upper*.5+2.19,z+run*.5,0,-upper,run,.165,"smooth_quartz");
        }
        Architecture.stat("stair_handrail_set");
    }

    static void members(Path source) throws IOException {
        // Shared posts occur in adjacent screen panels. Keep a single entity.
        var placed=new java.util.HashSet<String>();
        for(String row:Files.readAllLines(source.resolve("members.tsv"))) {
            if(!placed.add(row))continue;
            String[] p=row.split("\t");
            double x=Double.parseDouble(p[2]),y=Double.parseDouble(p[3]),z=Double.parseDouble(p[4]);
            double u=Double.parseDouble(p[5]),v=Double.parseDouble(p[6]),d=Double.parseDouble(p[7]);
            if(p[0].equals("frame"))Trim.bar(x,y-v*.5,z,u,v,d,p[1]);
            else Trim.line(x,y,z,u,v,d,Double.parseDouble(p[8]),p[1]);
            Architecture.stat("front_"+p[0]);
        }
    }

    static void guards(Path source) throws IOException {
        members(source);
        int clear=block("glass_pane"),bars=block("iron_bars");
        record Post(long x,int y,long z) {}
        var placed=new java.util.HashSet<Post>();
        for(String row:Files.readAllLines(source.resolve("railings.tsv"))) {
            String[] p=row.split("\t");
            if(p[0].equals("stair")) { hands(p); continue; }
            double x=Double.parseDouble(p[1]),z=Double.parseDouble(p[2]);
            double dx=Double.parseDouble(p[3])-x,dz=Double.parseDouble(p[4])-z;
            int y=(int)round(Double.parseDouble(p[5]));
            double height=Double.parseDouble(p[6]),pitch=Double.parseDouble(p[7]);
            boolean glass=!p[0].equals("iron");
            int pane=p[0].equals("balcony")?block("gray_stained_glass_pane"):clear;
            double length=hypot(dx,dz);
            // Visit every grid cell along the rail, including short returns
            // on radial bridges. Join the panes after both endpoints are in.
            int steps=(int)ceil(length*8);
            int lastX=(int)floor(x),lastZ=(int)floor(z);
            for(int i=0;i<=steps;i++) {
                int u=(int)floor(x+dx*i/steps),v=(int)floor(z+dz*i/steps);
                for(int j=y;j<y+2;j++) {
                    if(u!=lastX && v!=lastZ && get(u,j,lastZ)==0)set(u,j,lastZ,bars);
                    if(get(u,j,v)==0)set(u,j,v,glass?pane:bars);
                }
                lastX=u;lastZ=v;
            }
            String cap=glass?"gray_concrete":"smooth_quartz";
            // Keep long members in local draw range at both ends of a court.
            int spans=(int)ceil(length/12);
            for(int j=0;j<spans;j++) {
                double t=(j+.5)/spans;
                Trim.panel(x+dx*t,y+max(height,2.04),z+dz*t,
                           length/spans+.015,.124,.151,atan2(-dz,dx),cap);
            }
            if(glass) {
                int posts=(int)ceil(length/pitch);
                for(int j=0;j<=posts;j++) {
                    double a=x+dx*j/posts,b=z+dz*j/posts;
                    if(placed.add(new Post(round(a*1000),y,round(b*1000))))
                        Trim.bar(a,y,b,.112,height,.112,cap);
                }
            }
            Architecture.stat("gallery_"+p[0]);
        }
    }

    static void bridges(Path source) throws IOException {
        int glass=block("glass_pane"),steel=block("gray_concrete");
        int lamp=block("sea_lantern"),deck=block("smooth_stone");
        for(String row:Files.readAllLines(source.resolve("trusses.tsv"))) {
            String[] t=row.split("\t");
            double x=Double.parseDouble(t[1]),a=Double.parseDouble(t[2]),b=Double.parseDouble(t[3]);
            double y=Double.parseDouble(t[4]),half=Double.parseDouble(t[5]),h=Double.parseDouble(t[6]);
            int n=Integer.parseInt(t[7]);
            // Leave both joints embedded in their respective building walls.
            int start=(int)ceil(a+1),end=(int)floor(b-(t[0].equals("CD")?4:1));
            int foot=(int)round(y),cap=(int)floor(y+h);
            int l=(int)floor(x-half-.232),r=(int)floor(x+half+.232);
            double pitch=(b-a)/n;
            for(int z=start;z<end;z++) {
                for(int u=l;u<=r;u++) {
                    double phase=(z+.5-a)/pitch;
                    boolean side=u==l||u==r;
                    boolean lit=abs(u+.5-x)<=.62 && abs(phase%2-.5)*pitch<1.58;
                    set(u,foot-1,z,side?steel:deck);
                    set(u,cap,z,lit?lamp:steel);
                    for(int v=foot;v<cap;v++)set(u,v,z,side?glass:0);
                }
            }
            for(int s:new int[]{-1,1}) {
                double face=(s==-1?l:r)+.5-s*.264;
                double inside=face-s*.43;
                for(int j=0;j<n;j++) {
                    // Clip each diagonal at the abutments. Never shift the
                    // intermediate joints to match a grid or the camera.
                    double za=a+j*pitch,zb=za+pitch;
                    double from=max(start,za),to=min(end,zb);
                    if(to<=from)continue;
                    double ya=(j%2==0?foot:cap),rise=(j%2==0?1:-1)*(cap-foot);
                    double middle=(to+from)*.5;
                    Trim.line(face,ya+(middle-za)*rise/pitch,middle,0,rise*(to-from)/pitch,to-from,.29,"gray_concrete");
                    if(za>=start) {
                        Trim.bar(face,foot,za,.34,cap-foot,.26,"gray_concrete");
                        Trim.bar(inside,foot,za,.115,2.41,.128,"gray_concrete");
                        for(double mount:new double[]{foot+.46,cap-.48})
                            Trim.bar(face+s*.155,mount-.30,za,.085,.60,.39,"polished_andesite");
                    }
                    Architecture.stat("truss_diagonal");
                }
                for(double dy:new double[]{.62,1.34,2.28})
                    Trim.bar(inside,foot+dy,(start+end)*.5,.13,.126,end-start,"gray_concrete");
                for(double y0:new double[]{foot,cap-.30})
                    Trim.bar(face,y0,(start+end)*.5,.42,.30,end-start,"gray_concrete");
            }
            Architecture.stat("link_"+t[0]);
        }
    }
}
