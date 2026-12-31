package sk.zrno.vlaky2;

import java.io.BufferedReader;
import java.io.FilterInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** Z oficialneho grafikonu (GTFS) vyrobi zoznam stanic a mapu trati pre stranku. Bez zavislosti od Androidu. */
final class Grafikon {
    private static final long STROP = 80L * 1024 * 1024;
    String platiDo = "", platiOd = "", js = "";
    int stanic, usekov;

    private static final class Stanica { String id, nazov; double sirka, dlzka; int vlakov, poradie; }
    private static final class Zastavka { int poradie; Stanica s; }

    static Grafikon spracuj(InputStream zip) throws IOException {
        Map<String, Stanica> stanice = new HashMap<>();
        List<String[]> casy = new ArrayList<>(); // jazda, poradie, stanica
        Grafikon g = new Grafikon();
        ZipInputStream z = new ZipInputStream(zip);
        for (ZipEntry e; (e = z.getNextEntry()) != null; ) {
            String n = e.getName();
            if (n.equals("stops.txt")) {
                Tabulka t = new Tabulka(z);
                int id = t.stlpec("stop_id"), nz = t.stlpec("stop_name"), la = t.stlpec("stop_lat"), lo = t.stlpec("stop_lon");
                for (List<String> r; (r = t.riadok()) != null; ) {
                    Stanica s = new Stanica();
                    s.id = b(r, id); s.nazov = b(r, nz).trim();
                    try { s.sirka = Double.parseDouble(b(r, la).trim()); s.dlzka = Double.parseDouble(b(r, lo).trim()); }
                    catch (NumberFormatException x) { continue; }
                    if (s.id.isEmpty() || s.nazov.isEmpty() || s.sirka < 30 || s.sirka > 72 || s.dlzka < -12 || s.dlzka > 45) continue;
                    stanice.put(s.id, s);
                }
            } else if (n.equals("stop_times.txt")) {
                Tabulka t = new Tabulka(z);
                int j = t.stlpec("trip_id"), p = t.stlpec("stop_sequence"), s = t.stlpec("stop_id");
                Map<String, String> rovnake = new HashMap<>();
                for (List<String> r; (r = t.riadok()) != null; ) casy.add(new String[]{jeden(rovnake, b(r, j)), b(r, p).trim(), jeden(rovnake, b(r, s))});
            } else if (n.equals("feed_info.txt")) {
                Tabulka t = new Tabulka(z);
                int od = t.najdi("feed_start_date"), po = t.najdi("feed_end_date");
                List<String> r = t.riadok();
                if (r != null) { g.platiOd = datum(b(r, od)); g.platiDo = datum(b(r, po)); }
            }
        }
        Map<String, List<Zastavka>> jazdy = new HashMap<>();
        for (String[] c : casy) {
            Stanica s = stanice.get(c[2]);
            if (s == null) continue;
            s.vlakov++;
            Zastavka x = new Zastavka();
            x.s = s;
            try { x.poradie = Integer.parseInt(c[1]); } catch (NumberFormatException e) { continue; }
            List<Zastavka> l = jazdy.get(c[0]);
            if (l == null) jazdy.put(c[0], l = new ArrayList<>());
            l.add(x);
        }
        List<Stanica> zoznam = new ArrayList<>();
        for (Stanica s : stanice.values()) if (s.vlakov > 0) zoznam.add(s);
        Collections.sort(zoznam, new Comparator<Stanica>() { public int compare(Stanica a, Stanica b) { return a.vlakov != b.vlakov ? b.vlakov - a.vlakov : a.id.compareTo(b.id); } });
        for (int i = 0; i < zoznam.size(); i++) zoznam.get(i).poradie = i;
        TreeMap<Integer, TreeSet<Integer>> trate = new TreeMap<>();
        for (List<Zastavka> l : jazdy.values()) {
            Collections.sort(l, new Comparator<Zastavka>() { public int compare(Zastavka a, Zastavka b) { return a.poradie < b.poradie ? -1 : a.poradie > b.poradie ? 1 : 0; } });
            for (int i = 1; i < l.size(); i++) {
                int a = l.get(i - 1).s.poradie, b = l.get(i).s.poradie;
                if (a == b) continue;
                TreeSet<Integer> v = trate.get(Math.min(a, b));
                if (v == null) trate.put(Math.min(a, b), v = new TreeSet<>());
                if (v.add(Math.max(a, b))) g.usekov++;
            }
        }
        g.stanic = zoznam.size();
        StringBuilder o = new StringBuilder("window.STANICE=[");
        for (int i = 0; i < zoznam.size(); i++) {
            Stanica s = zoznam.get(i);
            o.append(i > 0 ? ",\n" : "").append('[').append(text(s.id)).append(',').append(text(s.nazov)).append(String.format(Locale.US, ",%.5f,%.5f,%d]", s.sirka, s.dlzka, s.vlakov));
        }
        o.append("];\nwindow.TRATE={");
        boolean prvy = true;
        for (Map.Entry<Integer, TreeSet<Integer>> e : trate.entrySet()) {
            o.append(prvy ? "" : ",").append('"').append(e.getKey()).append("\":").append(e.getValue().toString().replace(" ", ""));
            prvy = false;
        }
        g.js = o.append("};\nwindow.GRAFIKON={stiahnuty:true,od:").append(text(g.platiOd)).append(",do:").append(text(g.platiDo)).append("};\n").toString();
        return g;
    }

    /** Poskodeny alebo neuplny subor nesmie nahradit dobry zoznam. */
    boolean pouzitelny() { return stanic >= 500 && usekov >= stanic * 0.9 && js.contains("\"Bratislava hl.st.\""); }

    private static String b(List<String> r, int i) { return i >= 0 && i < r.size() ? r.get(i) : ""; }
    private static String jeden(Map<String, String> m, String s) { String x = m.get(s); if (x != null) return x; m.put(s, s); return s; }
    private static String datum(String s) { s = s.trim(); return s.matches("\\d{8}") ? s : ""; }
    private static String text(String s) {
        StringBuilder o = new StringBuilder("\"");
        for (char c : s.toCharArray()) if (c == '"' || c == '\\' || c < 32 || c == '<' || c == 0x2028 || c == 0x2029) o.append(String.format("\\u%04x", (int) c)); else o.append(c);
        return o.append('"').toString();
    }

    /** CSV s hlavickou, uvodzovkami a hornou hranicou velkosti. */
    private static final class Tabulka {
        private final BufferedReader r;
        private final List<String> hlava;
        Tabulka(InputStream in) throws IOException {
            r = new BufferedReader(new InputStreamReader(new FilterInputStream(in) {
                long n;
                @Override public int read(byte[] b, int o, int l) throws IOException { int k = super.read(b, o, l); if (k > 0 && (n += k) > STROP) throw new IOException("prilis velky subor"); return k; }
                @Override public void close() { }
            }, "UTF-8"), 65536);
            List<String> h = riadok();
            if (h == null) throw new IOException("prazdna tabulka");
            if (h.get(0).startsWith("\uFEFF")) h.set(0, h.get(0).substring(1).replace("\"", ""));
            hlava = h;
        }
        int najdi(String n) { for (int i = 0; i < hlava.size(); i++) if (hlava.get(i).trim().equals(n)) return i; return -1; }
        int stlpec(String n) throws IOException { int i = najdi(n); if (i < 0) throw new IOException("chyba stlpec " + n); return i; }
        List<String> riadok() throws IOException {
            String s;
            do { s = r.readLine(); if (s == null) return null; } while (s.isEmpty());
            List<String> o = new ArrayList<>();
            StringBuilder b = new StringBuilder();
            boolean uv = false;
            for (int i = 0; ; i++) {
                if (i >= s.length()) {
                    if (!uv) break;
                    String d = r.readLine();
                    if (d == null) break;
                    b.append(' '); s = d; i = -1; continue;
                }
                char c = s.charAt(i);
                if (uv) { if (c != '"') b.append(c); else if (i + 1 < s.length() && s.charAt(i + 1) == '"') { b.append('"'); i++; } else uv = false; }
                else if (c == '"') uv = true;
                else if (c == ',') { o.add(b.toString()); b.setLength(0); }
                else b.append(c);
            }
            o.add(b.toString());
            return o;
        }
    }
}
