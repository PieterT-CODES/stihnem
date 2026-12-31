package sk.zrno.vlaky2;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.View;
import android.view.WindowInsets;
import android.view.inputmethod.InputMethodManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONObject;

/** Obal okolo stranky: poloha, siet a systemove tlacidlo spat. */
public class Hlavna extends Activity implements LocationListener {
    private static final String SLUZBA = "https://api.transitous.org";
    /** Vyhradena adresa pre subory appky, nic z nej nejde na internet. */
    private static final String DOMA = "https://appassets.androidplatform.net/assets/";
    private WebView w;
    private LocationManager lm;
    private Location najlepsia;
    private boolean hladam, zije = true;
    private final Handler h = new Handler(Looper.getMainLooper());
    private final ExecutorService siet = Executors.newFixedThreadPool(3);
    private final Runnable koniecHladania = new Runnable() { public void run() {
        if (najlepsia == null) js("polohaChyba('neznama')"); // pocuvame dalej, poloha moze este prist
    } };

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
        w = new WebView(this);
        w.setBackgroundColor(0xFFD3D5D1);
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowContentAccess(false);
        w.setOverScrollMode(View.OVER_SCROLL_NEVER);
        w.addJavascriptInterface(new Most(), "Most");
        w.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                if (!r.getUrl().toString().startsWith("https://appassets.androidplatform.net/")) return null;
                return subor(r.getUrl().getPath());
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, String url) { otvorVonku(url); return true; }
        });
        // Android 15 kresli appku aj pod listy a klavesnicu, preto okraje nastavime sami
        android.widget.FrameLayout obal = new android.widget.FrameLayout(this);
        obal.setBackgroundColor(0xFFD3D5D1);
        obal.addView(w);
        obal.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override public WindowInsets onApplyWindowInsets(View v, WindowInsets i) {
                v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(), i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom());
                return i.consumeSystemWindowInsets();
            }
        });
        // tmave ikony v stavovej aj navigacnej liste (0x10 = SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR)
        obal.setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | 0x10 | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        setContentView(obal);
        w.loadUrl(DOMA + "index.html");
    }

    private WebResourceResponse subor(String cesta) {
        String n = cesta != null && cesta.startsWith("/assets/") ? cesta.substring(8) : "";
        String typ = n.endsWith(".html") ? "text/html" : n.endsWith(".js") ? "text/javascript" : n.endsWith(".css") ? "text/css" : n.endsWith(".ttf") ? "font/ttf" : "application/octet-stream";
        InputStream in;
        File novsi = n.equals("stanice.js") || n.equals("vyluky.js") || n.equals("poriadok.js") ? udaje(n) : null;
        try { in = novsi != null && novsi.exists() ? new FileInputStream(novsi) : getAssets().open(n); }
        catch (IOException e) { in = new ByteArrayInputStream(new byte[0]); } // chybajuce znaky pisma mapy = prazdny subor
        return new WebResourceResponse(typ, typ.startsWith("text/") ? "utf-8" : null, in);
    }

    private void js(final String kod) {
        h.post(new Runnable() { public void run() { if (zije) w.evaluateJavascript(kod, null); } });
    }

    private void otvorVonku(String url) {
        if (url == null || !url.startsWith("https://")) return;
        try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); } catch (RuntimeException e) { /* chyba prehliadac */ }
    }

    // ---- poloha ----
    private boolean smie(String p) { return checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED; }
    private boolean smiePolohu() { return smie(Manifest.permission.ACCESS_FINE_LOCATION) || smie(Manifest.permission.ACCESS_COARSE_LOCATION); }

    private void zistiPolohu(boolean pytaj) {
        if (!smiePolohu()) {
            if (pytaj) requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
            else js("polohaChyba('zakazana')");
            return;
        }
        stop();
        najlepsia = null;
        try {
            List<String> zdroje = lm.getProviders(true);
            // cerstva poslednu znama poloha ukaze stanicu hned, presnejsia ju potom opravi
            Location stara = null;
            for (String z : zdroje) {
                Location l = lm.getLastKnownLocation(z);
                if (l != null && vek(l) < 180000L && (stara == null || l.getAccuracy() < stara.getAccuracy())) stara = l;
            }
            boolean pocuva = false;
            hladam = true;
            for (String z : zdroje) {
                if (LocationManager.PASSIVE_PROVIDER.equals(z)) continue;
                if (LocationManager.GPS_PROVIDER.equals(z) && !smie(Manifest.permission.ACCESS_FINE_LOCATION)) continue;
                lm.requestLocationUpdates(z, 4000L, 0f, this, Looper.getMainLooper());
                pocuva = true;
            }
            if (stara != null) prijmi(stara);
            if (pocuva) { if (najlepsia == null) h.postDelayed(koniecHladania, 20000); }
            else { hladam = false; if (stara == null) js("polohaChyba('vypnuta')"); }
        } catch (RuntimeException e) { stop(); js("polohaChyba('neznama')"); }
    }

    private static long vek(Location l) { return (SystemClock.elapsedRealtimeNanos() - l.getElapsedRealtimeNanos()) / 1000000L; }

    /** Presnejsia poloha vyhrava, menej presna len ked je ta doterajsia uz stara. */
    private void prijmi(Location l) {
        if (najlepsia != null) {
            long novsiaO = (l.getElapsedRealtimeNanos() - najlepsia.getElapsedRealtimeNanos()) / 1000000L;
            if (novsiaO <= 0) return;
            boolean dobra = l.getAccuracy() <= Math.max(35f, najlepsia.getAccuracy() * 1.2f);
            if (!dobra && novsiaO < 20000L) return;
        }
        najlepsia = l;
        h.removeCallbacks(koniecHladania);
        js("poloha(" + l.getLatitude() + "," + l.getLongitude() + "," + Math.round(l.getAccuracy()) + ")");
    }

    private void stop() {
        hladam = false;
        h.removeCallbacks(koniecHladania);
        try { lm.removeUpdates(this); } catch (RuntimeException e) { /* nic nebezalo */ }
    }

    @Override public void onLocationChanged(Location l) { if (hladam && l != null) prijmi(l); }
    @Override public void onStatusChanged(String p, int s, Bundle b) { }
    @Override public void onProviderEnabled(String p) { }
    @Override public void onProviderDisabled(String p) { }

    @Override public void onRequestPermissionsResult(int kod, String[] p, int[] v) {
        if (kod == 1) zistiPolohu(false);
    }

    // ---- grafikon: ten isty subor, z ktoreho sluzba hlada vlaky ----
    private static final String GRAFIKON = SLUZBA + "/gtfs/sk_zsr.gtfs.zip";
    private static final long DEN = 20L * 3600 * 1000, HODINA = 3600L * 1000;
    private volatile boolean obnovujem;
    private File stanice() { return udaje("stanice.js"); }
    private SharedPreferences pamat() { return getSharedPreferences("grafikon", MODE_PRIVATE); }
    private String podpis(String kontakt) {
        String k = kontakt == null ? "" : kontakt.replaceAll("[^\\x20-\\x7E]", "").trim();
        String a = getString(R.string.adresa).trim();
        if (!a.isEmpty()) k = "+" + a;
        return "Stihnem/2.8" + (k.isEmpty() ? "" : " (" + k + ")");
    }

    /** Raz denne sa spyta, ci je novy grafikon. Ked sa nezmenil, nic sa nestahuje. */
    private void obnovGrafikon() {
        final SharedPreferences p = pamat();
        final long teraz = System.currentTimeMillis();
        boolean mame = stanice().exists();
        long overene = p.getLong("overene", 0), skusane = p.getLong("skusane", 0);
        if (obnovujem || mame && teraz >= overene && teraz - overene < DEN || teraz >= skusane && teraz - skusane < (mame ? HODINA : 60000L)) return;
        obnovujem = true;
        p.edit().putLong("skusane", teraz).apply();
        siet.execute(new Runnable() { public void run() {
            HttpURLConnection c = null;
            File novy = new File(getFilesDir(), "stanice.tmp");
            try {
                c = (HttpURLConnection) new URL(GRAFIKON).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(30000);
                c.setInstanceFollowRedirects(false);
                c.setRequestProperty("User-Agent", podpis(p.getString("kontakt", "")));
                if (stanice().exists()) {
                    String znacka = p.getString("znacka", ""), zmena = p.getString("zmena", "");
                    if (!znacka.isEmpty()) c.setRequestProperty("If-None-Match", znacka);
                    if (!zmena.isEmpty()) c.setRequestProperty("If-Modified-Since", zmena);
                }
                int kod = c.getResponseCode();
                if (kod == 304) { p.edit().putLong("overene", System.currentTimeMillis()).apply(); return; }
                if (kod != 200) return;
                Grafikon g = Grafikon.spracuj(c.getInputStream());
                if (!g.pouzitelny()) return;
                FileOutputStream o = new FileOutputStream(novy);
                try { o.write(g.js.getBytes("UTF-8")); o.getFD().sync(); } finally { o.close(); }
                if (!novy.renameTo(stanice())) return;
                String e = c.getHeaderField("ETag"), m = c.getHeaderField("Last-Modified");
                p.edit().putString("znacka", e == null ? "" : e).putString("zmena", m == null ? "" : m).putLong("overene", System.currentTimeMillis()).apply();
                js("window.noveStanice&&noveStanice()");
            } catch (IOException | RuntimeException e) { /* ostava doterajsi zoznam, skusi sa znova */ }
            finally { novy.delete(); obnovujem = false; if (c != null) c.disconnect(); }
        } });
    }

    // ---- udaje z webu: vyluky (ktore vlaky dnes nahradza autobus) a cestovny poriadok na vypocet spojeni v telefone ----
    private static final String WEB = "https://pietert-codes.github.io/stihnem/";
    private final java.util.Set<String> beriem = java.util.Collections.synchronizedSet(new java.util.HashSet<String>());
    private File udaje(String nazov) { return new File(getFilesDir(), nazov); }

    /** Stiahne subor "window.PREMENNA={...};" z webu, ak je doterajsi starsi nez ako. Beru sa z neho iba udaje, nikdy nie cudzi kod. */
    private void obnovUdaje(final String nazov, final String premenna, final String pole, long ako) {
        final SharedPreferences p = pamat();
        final String kluc = nazov.substring(0, nazov.indexOf('.'));
        long teraz = System.currentTimeMillis(), naposledy = p.getLong(kluc, 0);
        if (teraz >= naposledy && teraz - naposledy < ako || !beriem.add(nazov)) return;
        siet.execute(new Runnable() { public void run() {
            HttpURLConnection c = null;
            File novy = udaje(nazov + ".tmp");
            try {
                c = (HttpURLConnection) new URL(WEB + nazov).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(20000);
                c.setRequestProperty("User-Agent", podpis(p.getString("kontakt", "")));
                if (c.getResponseCode() != 200) return;
                String t = citaj(c.getInputStream());
                JSONObject d = new JSONObject(t.substring(t.indexOf('{'), t.lastIndexOf('}') + 1));
                if (d.getJSONArray(pole).length() == 0 || d.optInt("v", 1) != 1) return; // novsi tvar suboru tato verzia appky nepozna
                String kod = "window." + premenna + "=" + d.toString().replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029") + ";";
                boolean rovnake = udaje(nazov).exists() && kod.equals(citaj(new FileInputStream(udaje(nazov))));
                if (!rovnake) {
                    FileOutputStream f = new FileOutputStream(novy);
                    try { f.write(kod.getBytes("UTF-8")); f.getFD().sync(); } finally { f.close(); }
                    if (!novy.renameTo(udaje(nazov))) return;
                }
                p.edit().putLong(kluc, System.currentTimeMillis()).apply();
                if (!rovnake) js("window.noveStanice&&noveStanice()");
            } catch (IOException | org.json.JSONException | RuntimeException e) { /* ostavaju doterajsie udaje */ }
            finally { novy.delete(); beriem.remove(nazov); if (c != null) c.disconnect(); }
        } });
    }
    private static String citaj(InputStream in) throws IOException {
        try {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            for (int n; (n = in.read(b)) > 0; ) { o.write(b, 0, n); if (o.size() > 4000000) throw new IOException("privelky subor"); }
            return o.toString("UTF-8");
        } finally { in.close(); }
    }

    // ---- klavesnica ----
    /** Klavesnicu mozno otvorit az ked ma okno appky pozornost, napr. po zatvoreni otazky na polohu. */
    private boolean chceKlavesnicu;
    private int pokus;
    private final Runnable ukazKlavesnicu = new Runnable() { public void run() {
        if (!chceKlavesnicu || !zije || !hasWindowFocus()) return;
        InputMethodManager im = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        w.requestFocus();
        im.showSoftInput(w, 0);
        if (++pokus < 5) h.postDelayed(this, 200); else chceKlavesnicu = false;
    } };
    private void otvorKlavesnicu() { chceKlavesnicu = true; pokus = 0; h.removeCallbacks(ukazKlavesnicu); h.post(ukazKlavesnicu); }
    private void zabudniKlavesnicu() { chceKlavesnicu = false; h.removeCallbacks(ukazKlavesnicu); }
    @Override public void onWindowFocusChanged(boolean ma) { super.onWindowFocusChanged(ma); if (ma) js("window.zaostri&&zaostri()"); }

    // ---- zivot appky ----
    @Override protected void onStop() { super.onStop(); stop(); js("prec()"); }
    @Override protected void onStart() { super.onStart(); obnovGrafikon(); obnovUdaje("vyluky.js", "VYLUKY", "zoznam", 3 * HODINA); obnovUdaje("poriadok.js", "PORIADOK", "ja", DEN); js("window.navrat&&navrat()"); }
    @Override protected void onDestroy() { zije = false; stop(); siet.shutdownNow(); w.destroy(); super.onDestroy(); }
    @Override public void onBackPressed() {
        w.evaluateJavascript("spat()", new ValueCallback<String>() {
            @Override public void onReceiveValue(String r) { if (!"true".equals(r)) finish(); }
        });
    }

    public class Most {
        @JavascriptInterface public String overene() { return String.valueOf(pamat().getLong("overene", 0)); }

        @JavascriptInterface public void poloha() { h.post(new Runnable() { public void run() { zistiPolohu(true); } }); }

        @JavascriptInterface public void zavriKlavesnicu() { h.post(new Runnable() { public void run() {
            zabudniKlavesnicu();
            ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(w.getWindowToken(), 0);
        } }); }

        @JavascriptInterface public void otvor(final String url) { h.post(new Runnable() { public void run() { otvorVonku(url); } }); }

        @JavascriptInterface public void klavesnica() { h.post(new Runnable() { public void run() { otvorKlavesnicu(); } }); }

        @JavascriptInterface public void stiahni(final int id, final String cesta, final String kontakt) {
            siet.execute(new Runnable() { public void run() {
                int kod; String telo = "";
                HttpURLConnection c = null;
                try {
                    if (!cesta.matches("/api/v5/(plan|stoptimes|trip)\\?.*")) throw new IOException("nepovolena cesta");
                    c = (HttpURLConnection) new URL(SLUZBA + cesta).openConnection();
                    c.setConnectTimeout(12000);
                    c.setReadTimeout(20000);
                    c.setInstanceFollowRedirects(false);
                    if (!pamat().getString("kontakt", "").equals(kontakt)) pamat().edit().putString("kontakt", kontakt).apply();
                    c.setRequestProperty("User-Agent", podpis(kontakt));
                    c.setRequestProperty("Accept", "application/json");
                    kod = c.getResponseCode();
                    if (kod == 200) telo = citaj(c.getInputStream());
                } catch (IOException | RuntimeException e) { kod = -1; telo = ""; }
                finally { if (c != null) c.disconnect(); }
                js("odpoved(" + id + "," + kod + "," + JSONObject.quote(telo) + ")");
            } });
        }
    }
}
