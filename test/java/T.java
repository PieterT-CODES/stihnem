package sk.zrno.vlaky2;
import java.io.*;import java.nio.file.*;
public class T{public static void main(String[] a)throws Exception{for(String f:a){try{Grafikon g=Grafikon.spracuj(new FileInputStream(f));System.out.println(f+" "+g.stanic+" "+g.usekov+" "+g.platiOd+"-"+g.platiDo+" ok="+g.pouzitelny());if(g.pouzitelny())Files.write(Paths.get("/tmp/j/stanice.js"),g.js.getBytes("UTF-8"));}catch(Exception e){System.out.println(f+" odmietnute "+e);}}}}
