import java.io.*;
import java.nio.file.*;
import java.util.*;

import static java.lang.Math.*;

/** Mount the lettering in the plane of the source, not on the nearest
 * cardinal axis. The substrate is always a regular part of the building. */
final class Signage extends Campus {
    record Sign(String site,String code,String title,double x,double y,double z,double angle,
                double w,double h,double size,String backing,int count) {
        double s() { return sin(angle); }
        double c() { return cos(angle); }
        double standOff() {
            // Measure the outer envelope of the stair-stepped block surface.
            // Include cells crossed by a corner but ignore unrelated eaves.
            double r=.5*(abs(c())+abs(s()));
            double furthest=-1.5;
            int dx=(int)ceil(abs(c())*w*.5+2.5),dz=(int)ceil(abs(s())*w*.5+2.5);
            for(int u=(int)floor(x)-dx;u<=x+dx;u++)
            for(int v=(int)floor(z)-dz;v<=z+dz;v++) {
                double i=u+.5-x,k=v+.5-z;
                double a=c()*i-s()*k,d=s()*i+c()*k;
                if(abs(a)>w*.5+r || d>r+.065 || d< -1.61)continue;
                for(int j=(int)floor(y-h*.5);j<y+h*.5;j++) {
                    int block=get(u,j,v);
                    if(block!=0 && block!=WATER)furthest=max(furthest,d+r);
                }
            }
            return max(.035,furthest+.025);
        }
        void draw(double a,double b,double d,double width,double height,double depth,String block) {
            Trim.panel(x+c()*a+s()*d,y+b,z-s()*a+c()*d,width,height,depth,angle,block);
        }
    }
    record Mounted(Sign sign,double offset) {}
    static final List<Mounted> signs=new ArrayList<>();
    static double number(String[] a,int i) { return Double.parseDouble(a[i]); }

    static Map<Integer,Double> lectureWalls(Path source)throws IOException {
        var mounts=new HashMap<Integer,Double>();
        for(String row:Files.readAllLines(source.resolve("lecture-walls.tsv"))) {
            var p=row.split("\t");
            double w=number(p,5);
            var wall=new Sign("XX","wall","",number(p,1),number(p,4),number(p,2),
                              number(p,3),w+1.92,9.1,1.,"",0);
            // All parts of the board, including the roll-up bar and double
            // tracks, follow a single real plane even on the oblique bays.
            double d=wall.standOff();
            mounts.put(Integer.valueOf(p[0]),d+.55);
            wall.draw(0,-1.44,d-.29,w+1.99,9.53,.61,"birch_planks");
            wall.draw(0,3.35,d+.05,w+2.04,.20,.19,"waxed_exposed_copper");
            for(int j=-9;j<=9;j++)
                wall.draw(j*(w+1.71)/18,1.92,d+.049,.093,2.65,.116,"oak_planks");
            wall.draw(0,-2.83,d+.12,w+.14,4.81,.15,"iron_block");
            wall.draw(0,-2.83,d+.23,w-.09,4.55,.09,"warped_planks");
            for(double h:new double[]{-.53,-2.81,-5.08})
                wall.draw(0,h,d+.32,w+.16,.09,.14,"iron_block");
            wall.draw(0,-2.83,d+.33,.1,4.57,.13,"iron_block");
            wall.draw(0,-5.11,d+.43,w+.19,.11,.43,"polished_andesite");
            wall.draw(0,2.19,d+.31,w*.93,.34,.42,"polished_andesite");
            for(int s:new int[]{-1,1}) {
                wall.draw(s*(w*.5+.46),-1.55,d+.23,.30,7.14,.198,"gray_concrete");
                wall.draw(s*(w*.5+.56),.82,d+.44,.81,1.48,.72,"black_concrete");
                wall.draw(s*(w*.5+.56),.73,d+.814,.62,1.11,.04,"gray_concrete");
            }
            Architecture.stat("lecture_wall");
        }
        return mounts;
    }

    static void install(Path source,Path out)throws IOException {
        var walls=lectureWalls(source);
        try(var input=Files.newBufferedReader(source.resolve("inscriptions.tsv"));
            var audit=Files.newBufferedWriter(out.resolve("signs.tsv"))) {
            audit.write("id\tcampus\tnode\tkind\ttext\tx\ty\tz\tradians\twidth\theight\toffset\tstrokes\n");
            String row;
            while((row=input.readLine())!=null) {
                String[] a=row.split("\t");
                if(!a[0].equals("sign"))throw new IOException("Expected sign");
                double em=number(a,11);
                // Thin rim and a recessed backing. Teaching screens already
                // have a projected border and need a clean white field.
                double w=number(a,9)+em*.48, h=number(a,10)+em*.32;
                boolean screen=a[3].equals("screen");
                if(screen) {
                    // Classroom projectors use a two-line white projection
                    // field. Align the top line with the original glyphs.
                    w=9.48;h=5.;
                }
                var sign=new Sign(a[1],a[3],a[4],number(a,5),number(a,6),number(a,7),
                    number(a,8),w,h,em,a[12],Integer.parseInt(a[13]));
                double offset=screen?walls.get(Integer.valueOf(a[2])):sign.standOff();
                signs.add(new Mounted(sign,offset));
                double t=max(.035,min(.11,em*.053));
                if(!screen) {
                    double d=max(.19,offset+.14);
                    String edge=sign.backing.equals("gray_concrete")?"polished_andesite":"light_gray_concrete";
                    sign.draw(0,0,offset-d/2,w+t*1.2,h+t*1.2,d,edge);
                }
                sign.draw(0,screen?-.41:0,offset+t*.5,w,h,t,sign.backing);
                if(screen) {
                    sign.draw(0,2.11,offset+.02,w+.21,.12,.18,"gray_concrete");
                    sign.draw(0,-2.91,offset+.02,w+.21,.15,.18,"gray_concrete");
                    sign.draw(0,-.91,offset+1.48*t,5.22,.05,t,"birch_planks");
                }
                for(int i=0;i<sign.count;i++) {
                    String[] stroke=input.readLine().split("\t");
                    sign.draw(number(stroke,1),number(stroke,2),offset+1.50*t,
                        number(stroke,3),number(stroke,4),t,stroke[0]);
                }
                audit.write(String.format(Locale.ROOT,"%d\t%s\t%s\t%s\t%s\t%.4f\t%.4f\t%.4f\t%.7f\t%.4f\t%.4f\t%.4f\t%d%n",
                    signs.size(),sign.site,a[2],sign.code,sign.title,sign.x+sign.s()*offset,sign.y,
                    sign.z+sign.c()*offset,sign.angle,w,h,offset,sign.count));
                Architecture.stat("sign_"+sign.code);
            }
        }
    }
}
