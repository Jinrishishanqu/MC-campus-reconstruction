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
    static final double[] alpha=new double[256];
    static final boolean[] slab=new boolean[256];
    static int sample(double x,double y,double z,double dx,double dy,double dz) {
        int a=(int)floor(x),b=(int)floor(y),c=(int)floor(z);
        int u=dx>0?1:-1,v=dy>0?1:-1,w=dz>0?1:-1;
        double ax=1/abs(dx),ay=1/abs(dy),az=1/abs(dz);
        double xx=(dx>0?a+1-x:x-a)*ax, yy=(dy>0?b+1-y:y-b)*ay, zz=(dz>0?c+1-z:z-c)*az;
        double f=1,t=0,r=0,g=0,blue=0,transmit=1;
        int previous=0;
        for(int i=0;i<1250;i++) {
            int k=get(a,b,c);
            if(k!=0 && slab[k] && y+t*dy>b+.500001) {
                if(dy<0 && y+min(xx,min(yy,zz))*dy<=b+.5) f=1;
                else k=0;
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
            slab[i]=name.endsWith("_slab");
        }
        var dir=Files.createDirectory(out.resolve("previews"));
        view(out.resolve("world"),"icon",295,85,1410,126,23,64,64,58);
        view(dir,"Xiaoxiang",295,85,1410,126,23,1440,810,990);
        view(dir,"Lunan",-1154,101,-1342,-146,26,1440,810,950);
        view(dir,"Mining",-2250,117,-2720,-149,21,1440,810,990);
        view(dir,"Courts",-1510,204,-26,-118,35,1200,675,775);
        view(dir,"MineWindow",-2258,83,-2777,-157,0,960,540,640);
        for(String s:Files.readAllLines(out.resolve("spots.tsv"))) {
            String[] p=s.split("\t");
            if(Set.of("FiveClub","PortalD","EightClub","Match","ChemOldHall","MineHall","Gate","Class101","Reading","Mine218","BookRows").contains(p[0]))
                view(dir,p[0],Double.parseDouble(p[1])+.5,Double.parseDouble(p[2])+1.62,
                        Double.parseDouble(p[3])+.5,Double.parseDouble(p[4]),Double.parseDouble(p[5]),960,540,520);
        }
    }
}
