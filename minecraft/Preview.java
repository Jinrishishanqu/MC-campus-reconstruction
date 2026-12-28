import java.nio.file.*;
import java.io.IOException;
import java.util.*;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import java.util.stream.IntStream;
import static java.lang.Math.*;

/** Small block-grid ray tracer for inspection and the save icon. No client assets. */
final class Preview extends Campus {
    static final int[] rgb=new int[256];
    static int sample(double x,double y,double z,double dx,double dy,double dz) {
        int a=(int)floor(x),b=(int)floor(y),c=(int)floor(z);
        int u=dx>0?1:-1,v=dy>0?1:-1,w=dz>0?1:-1;
        double ax=1/abs(dx),ay=1/abs(dy),az=1/abs(dz);
        double xx=(dx>0?a+1-x:x-a)*ax, yy=(dy>0?b+1-y:y-b)*ay, zz=(dz>0?c+1-z:z-c)*az;
        double f=1;
        for(int i=0;i<1250;i++) {
            int k=get(a,b,c);
            if(k!=0) {
                if(k==LIGHT) f=1.15;
                int col=rgb[k];
                f*=1-0.06*((a*7+b*31+c*13&31)/31.);
                return (int)min(255,(col>>16)*f)*65536+(int)min(255,((col>>8)&255)*f)*256+(int)min(255,(col&255)*f);
            }
            if(xx<=yy && xx<=zz) {xx+=ax;a+=u;f=u==1?.79:.67;}
            else if(yy<=zz) {yy+=ay;b+=v;f=v==1?.6:1;}
            else {zz+=az;c+=w;f=w==1?.71:.87;}
            if(b>320 || b< -64)break;
        }
        return 0xadd1f3;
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
        Map<String,Integer> colors=new HashMap<>();
        for(String s:Files.readAllLines(source.resolve("colors.txt")))
            colors.put(s.split(" ")[0],Integer.parseInt(s.split(" ")[1],16));
        for(int i=0;i<blocks.size();i++)rgb[i]=colors.getOrDefault(blocks.get(i),0x888888);
        var dir=Files.createDirectory(out.resolve("previews"));
        view(out.resolve("world"),"icon",295,85,1410,126,23,64,64,58);
        view(dir,"Xiaoxiang",295,85,1410,126,23,1440,810,990);
        view(dir,"Lunan",-1154,101,-1342,-146,26,1440,810,950);
        view(dir,"Mining",-2250,117,-2720,-149,21,1440,810,990);
        for(String s:Files.readAllLines(out.resolve("spots.tsv"))) {
            String[] p=s.split("\t");
            if(Set.of("FiveClub","PortalD","EightClub","Match","ChemOldHall","MineHall","Gate").contains(p[0]))
                view(dir,p[0],Double.parseDouble(p[1])+.5,Double.parseDouble(p[2])+1.62,
                        Double.parseDouble(p[3])+.5,Double.parseDouble(p[4]),Double.parseDouble(p[5]),960,540,520);
        }
    }
}
