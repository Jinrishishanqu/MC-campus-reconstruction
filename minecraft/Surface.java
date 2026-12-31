import java.io.*;
import java.util.*;
import javax.imageio.ImageIO;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import static java.lang.Math.*;

/** Inspect the local client's vanilla materials in memory. Nothing is extracted
 * into the project. Opacity comes from the texels, independently of collision. */
final class Surface extends Campus {
    record Tile(int[][] mip) {
        int texel(double u,double v,double span) {
            int lod=min(mip.length-1,max(0,Math.getExponent(span*16)));
            int n=16>>lod;
            return mip[lod][((int)floor(v*n)&(n-1))*n+((int)floor(u*n)&(n-1))];
        }
    }
    static final Tile[] side=new Tile[256],up=new Tile[256],down=new Tile[256];
    static final boolean[] shadow=new boolean[256],upper=new boolean[65536];
    static Tile doorTop;
    static int door;
    static final boolean[] emitter=new boolean[256];
    static final Map<String,Tile> loaded=new HashMap<>();
    static int[] pixels(String name,int tint)throws IOException {
        String path="/assets/minecraft/textures/block/"+name+".png";
        try(var stream=Surface.class.getResourceAsStream(path)) {
            var img=ImageIO.read(Objects.requireNonNull(stream,path));
            // Use the first animation frame of e.g. water and sea lanterns.
            int[] argb=new int[16*16];
            for(int y=0;y<16;y++)for(int x=0;x<16;x++) {
                int c=img.getRGB(x*img.getWidth()/16,y*img.getWidth()/16);
                int r=(c>>16&255)*(tint>>16&255)/255;
                int g=(c>>8&255)*(tint>>8&255)/255;
                int b=(c&255)*(tint&255)/255;
                argb[16*y+x]=(c&0xff000000)|(r<<16)|(g<<8)|b;
            }
            return argb;
        }
    }
    static Tile tile(String key,int tint)throws IOException {
        String id=key+"@"+tint;
        if(loaded.containsKey(id))return loaded.get(id);
        int[][] m=new int[5][];
        m[0]=pixels(key,key.equals("grass_block_side")?0xffffff:tint);
        if(key.equals("grass_block_side")) {
            var overlay=pixels(key+"_overlay",tint);
            for(int i=0;i<256;i++)if((overlay[i]>>>24)>0)m[0][i]=overlay[i];
        }
        // Average colours weighted by coverage, preserving openings in a fence
        // from across a court and avoiding dark fringes in door windows.
        for(int level=1;level<5;level++) {
            int w=16>>level;
            int[] from=m[level-1],to=m[level]=new int[w*w];
            for(int i=0;i<to.length;i++) {
                int src=i/w*w*4+(i%w)*2;
                int a=0,r=0,g=0,b=0;
                for(int j=0;j<4;j++) {
                    int c=from[src+(j&1)+(j>>1)*w*2],opacity=c>>>24;
                    a+=opacity;
                    r+=opacity*(c>>16&255); g+=opacity*(c>>8&255); b+=opacity*(c&255);
                }
                if(a!=0)to[i]=((a+2)/4<<24)|(r/a<<16)|(g/a<<8)|b/a;
            }
        }
        var result=new Tile(m);
        loaded.put(id,result);
        return result;
    }
    static void load(int k,String texture,int tint)throws IOException {
        String name=blocks.get(k);
        side[k]=down[k]=up[k]=tile(texture,tint);
        shadow[k]=Architecture.base(k).isSolidRender();
        emitter[k]=Architecture.base(k).getLightEmission()>0;
        switch(name) {
            case "bone_block","polished_basalt","ochre_froglight","bamboo_block","oak_log","spruce_log" ->
                up[k]=down[k]=tile(name+"_top",tint);
            case "grass_block" -> {
                side[k]=tile("grass_block_side",tint);
                down[k]=tile("dirt",0xffffff);
            }
            case "smooth_stone_slab" -> side[k]=tile("smooth_stone_slab_side",tint);
            case "oak_door" -> {
                door=k;
                doorTop=tile("oak_door_top",tint);
                for(int i=0;i<Architecture.size;i++)if(Architecture.states[i]!=null && Architecture.material[i]==k)
                    upper[i]=Architecture.states[i].getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.UPPER;
            }
            case "bookshelf" -> up[k]=down[k]=tile("oak_planks",0xffffff);
        }
    }
    static int color(int k,int i,int j,int l,double x,double y,double z,
                     int axis,double ray,double span) {
        Tile tile=axis==1?(ray<0?up[k]:down[k]):side[k];
        if(k==door && upper[Architecture.exact(i,j,l)])tile=doorTop;
        double u=axis==0?(ray>0?z:-z):axis==1?x:ray>0?-x:x;
        double v=axis==1?(ray<0?z:-z):-y;
        return tile.texel(u,v,span/max(.15,abs(ray)));
    }
    static double edge(int x,int y,int z,int dx,int dy,int dz,double uv) {
        double a=uv-floor(uv)-.5;
        int s=a<0?-1:1;
        return shadow[get(x+s*dx,y+s*dy,z+s*dz)]?abs(a)*.39:0;
    }
    // Short-range contact shading uses neighbours in the visible face plane.
    // This is a geometry preview, with no client sky or block light simulation.
    static double shade(int i,int j,int l,double x,double y,double z,int axis,double ray) {
        int s=ray>0?-1:1;
        return switch(axis) {
            case 0 -> 1-edge(i+s,j,l,0,0,1,z)-edge(i+s,j,l,0,1,0,y);
            case 1 -> 1-edge(i,j+s,l,1,0,0,x)-edge(i,j+s,l,0,0,1,z);
            default -> 1-edge(i,j,l+s,1,0,0,x)-edge(i,j,l+s,0,1,0,y);
        };
    }
}
