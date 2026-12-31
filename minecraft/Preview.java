import java.nio.file.*;
import java.io.IOException;
import java.util.*;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import java.util.stream.IntStream;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.phys.AABB;
import static java.lang.Math.*;

/** Small block-grid ray tracer for inspection and the save icon. No client assets. */
final class Preview extends Campus {
    static final int[] rgb=new int[256];
    static final double[] alpha=new double[256];
    static final AABB[][] shapes=new AABB[65536][];
    // Find the closest real surface, even when several small display
    // boxes and a block state occupy different parts of the same cell.
    static final class Hit {
        int material;
        double best,shade;
        void display(Trim.Bar bar,double x,double y,double z,double dx,double dy,double dz,
                     double enter,double leave) {
            var box=bar.box();
            if(bar.axis()!='-') {
                var mid=box.getCenter();
                double c=cos(bar.angle()),s=sin(bar.angle());
                double h=y-mid.y,t=dy;
                if(bar.axis()=='z') {
                    double u=x-mid.x;
                    x=mid.x+c*u+s*h;y=mid.y+c*h-s*u;
                    dy=c*t-s*dx;dx=c*dx+s*t;
                } else {
                    double v=z-mid.z;
                    y=mid.y+c*h+s*v;z=mid.z+c*v-s*h;
                    dy=c*t+s*dz;dz=c*dz-s*t;
                }
            }
            test(box,bar.material(),x,y,z,dx,dy,dz,enter,leave);
        }
        void test(AABB q,int block,double x,double y,double z,double dx,double dy,double dz,
                  double enter,double leave) {
            double ax=((dx>=0?q.minX:q.maxX)-x)/dx, bx=((dx>=0?q.maxX:q.minX)-x)/dx;
            double ay=((dy>=0?q.minY:q.maxY)-y)/dy, by=((dy>=0?q.maxY:q.minY)-y)/dy;
            double az=((dz>=0?q.minZ:q.maxZ)-z)/dz, bz=((dz>=0?q.maxZ:q.minZ)-z)/dz;
            double near=max(ax,max(ay,az)),far=min(bx,min(by,bz));
            if(near>=best || max(enter,near)>min(leave,far)+1.e-8)return;
            best=near;material=block;
            shade=near==ay?(dy>0?.6:1):near==ax?(dx>0?.79:.67):(dz>0?.71:.87);
        }
    }
    static int sample(double x,double y,double z,double dx,double dy,double dz) {
        int a=(int)floor(x),b=(int)floor(y),c=(int)floor(z);
        int u=dx>0?1:-1,v=dy>0?1:-1,w=dz>0?1:-1;
        double ax=1/abs(dx),ay=1/abs(dy),az=1/abs(dz);
        double xx=(dx>0?a+1-x:x-a)*ax, yy=(dy>0?b+1-y:y-b)*ay, zz=(dz>0?c+1-z:z-c)*az;
        double f=1,t=0,r=0,g=0,blue=0,transmit=1;
        int previous=0;
        Hit hit=new Hit();
        for(int i=0;i<1250;i++) {
            int k=get(a,b,c);
            var trim=Trim.inCell(a,b,c);
            if((k==0 && trim!=null) || (k!=0 && shapes[k]!=null)) {
                double leave=min(xx,min(yy,zz));
                hit.best=Double.POSITIVE_INFINITY;hit.material=0;
                if(k!=0)for(var box:shapes[Architecture.exact(a,b,c)])
                    hit.test(box,k,x-a,y-b,z-c,dx,dy,dz,t,leave);
                if(trim!=null)for(var bar:trim)
                    hit.display(bar,x,y,z,dx,dy,dz,t,leave);
                k=hit.material;f=hit.shade;
            }
            if(k!=0 && previous!=k) {
                int col=rgb[k];
                double amount=transmit*alpha[k]*(k==LIGHT?1.15:f)*(1-.045*((a*7+b*31+c*13&31)/31.));
                r+=(col>>16)*amount;g+=((col>>8)&255)*amount;blue+=(col&255)*amount;
                transmit*=1-alpha[k];
                if(transmit<.005) break;
            }
            previous=k;
            if(xx<=yy && xx<=zz) {t=xx;xx+=ax;a+=u;f=u==1?.79:.67;}
            else if(yy<=zz) {t=yy;yy+=ay;b+=v;f=v==1?.6:1;}
            else {t=zz;zz+=az;c+=w;f=w==1?.71:.87;}
            if(b>320 || b< -64)break;
        }
        // Same environment in all comparisons. No screen-space grading.
        return (int)min(255,r+173*transmit)*65536+(int)min(255,g+209*transmit)*256
                +(int)min(255,blue+243*transmit);
    }
    static void view(Path dir,String key,double x,double y,double z,double yaw,double pitch,
                     int width,int h,double lens) throws IOException {
        BufferedImage img=new BufferedImage(width,h,BufferedImage.TYPE_INT_RGB);
        double a=toRadians(yaw),p=toRadians(pitch);
        IntStream.range(0,h).parallel().forEach(r->{
            for(int j=0;j<width;j++) {
                double sx=(j+.5-width*.5)/lens,sy=(r+.5-h*.5)/lens;
                double l=cos(p)-sy*sin(p);
                int k=sample(x,y,z,-sin(a)*l-sx*cos(a),-sin(p)-sy*cos(p),cos(a)*l-sx*sin(a));
                img.setRGB(j,r,k);
            }
        });
        ImageIO.write(img,"png",dir.resolve(key+".png").toFile());
    }
    static void render(Path source,Path out)throws IOException {
        Map<String,String[]> colors=new HashMap<>();
        for(String s:Files.readAllLines(source.resolve("colors.txt")))
            colors.put(s.split(" ")[0],s.split(" "));
        for(int i=1;i<blocks.size();i++) {
            String name=blocks.get(i);
            var data=Objects.requireNonNull(colors.get(name),name);
            rgb[i]=Integer.parseInt(data[1],16);
            alpha[i]=Double.parseDouble(data[2]);
        }
        for(int i=1;i<Architecture.size;i++) {
            var s=Architecture.states[i];
            if(s!=null && !Architecture.support(Architecture.material[i]) &&
               !blocks.get(Architecture.material[i]).endsWith("_leaves"))
                shapes[i]=s.getShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO).toAabbs().toArray(AABB[]::new);
        }
        var dir=Files.createDirectory(out.resolve("previews"));
        view(out.resolve("world"),"icon",-2166.5,68.62,-2870.5,14,-21,64,64,51);
        view(dir,"Xiaoxiang",295,85,1410,126,23,1440,810,990);
        view(dir,"Lunan",-1154,101,-1342,-146,26,1440,810,950);
        view(dir,"Mining",-2097,119,-2912,36,19,1440,810,990);
        view(dir,"Courts",-1510,204,-26,-118,35,1200,675,775);
        view(dir,"MineWindow",-2135,86,-2847,29,0,960,540,720);
        var globe=Landmarks.globe;
        view(dir,"MineOrb",globe.midX()+6.25,72,globe.midZ()-13.75,24,0,960,720,697);
        view(dir,"MineSign",Landmarks.signX+3,Landmarks.inscription.midY()-.4,
                Landmarks.signZ-10,17,-2,960,720,840);
        var centre=Landmarks.arches.get(1);
        view(dir,"MineCrown",centre.midX()+2,centre.midY()-1,
                centre.midZ()-19,6,-3,960,540,800);
        // Matched cameras for the side-by-side comparison use the Blender
        // source's 36 mm sensor width, distinct from a player's actual eye.
        for(String s:Files.readAllLines(source.resolve("views.tsv"))) {
            String[] p=s.split("\t");
            if(!Set.of("MineFront","MineApproach","MineCourt","MineRoof","MineEntry","MineHall",
                       "MineStair","Mine218","Mine223","MineLab","PeachLounge").contains(p[0]))continue;
            double x=SCALE*Double.parseDouble(p[1]),y=height(Double.parseDouble(p[3])),z=-SCALE*Double.parseDouble(p[2]);
            double dx=SCALE*Double.parseDouble(p[4])-x,dz=-SCALE*Double.parseDouble(p[5])-z;
            double dy=height(Double.parseDouble(p[6]))-y;
            view(dir,"Model"+p[0],x,y,z,toDegrees(atan2(-dx,dz)),
                    toDegrees(atan2(-dy,hypot(dx,dz))),1280,768,1280*Double.parseDouble(p[7])/36.);
        }
        for(String s:Files.readAllLines(out.resolve("spots.tsv"))) {
            String[] p=s.split("\t");
            if(Set.of("FiveClub","PortalD","EightClub","Match","ChemOldHall","MineHall","Gate",
                      "Class101","Reading","Mine218","BookRows","MineFront","MineCourt",
                      "MineStair","MineCorridor","Mine223","MineEntry","MineApproach","PeachLounge").contains(p[0]))
                view(dir,p[0],Double.parseDouble(p[1])+.5,Double.parseDouble(p[2])+1.62,
                        Double.parseDouble(p[3])+.5,Double.parseDouble(p[4]),Double.parseDouble(p[5]),960,540,520);
        }
    }
}
