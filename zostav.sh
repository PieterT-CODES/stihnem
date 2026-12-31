#!/bin/bash
# Ubuntu: apt install default-jdk aapt apksigner zipalign dalvik-exchange libandroid-23-java android-framework-res
set -e; HESLO=$(cat "$(dirname "$0")/heslo.txt"); export LC_ALL=C.UTF-8; cd "$(dirname "$0")"
J=/usr/lib/android-sdk/platforms/android-23/android.jar; R=/usr/share/android-framework-res/framework-res.apk
[ -f kluc.jks ] || keytool -genkeypair -keystore kluc.jks -storepass $HESLO -alias zrno -keyalg RSA -keysize 3072 -validity 12000 -dname "CN=Zrno Vlaky"
o=out; rm -rf $o; mkdir -p $o/c $o/gen; python3 ikona.py; python3 stranka.py $o/assets
printf '<?xml version="1.0" encoding="utf-8"?>\n<resources><string name="adresa">%s</string></resources>\n' "$(cat adresa.txt 2>/dev/null)" > res/values/adresa.xml
aapt package -f -M AndroidManifest.xml -S res -A $o/assets -I $R -J $o/gen -F $o/a.apk
javac -nowarn -Xlint:-options -encoding UTF-8 -source 8 -target 8 -bootclasspath $J -d $o/c $(find src $o/gen -name '*.java')
dalvik-exchange --dex --min-sdk-version=26 --output=$o/classes.dex $o/c
(cd $o && aapt add a.apk classes.dex >/dev/null); zipalign -f 4 $o/a.apk $o/b.apk
apksigner sign --ks kluc.jks --ks-pass pass:$HESLO --out Stihnem.apk $o/b.apk; rm -f *.idsig; apksigner verify Stihnem.apk && echo podpisane
