"""Build separately signed development instrumentation; never included in product/release assets."""
from pathlib import Path
import hashlib,json,os,re,subprocess,zipfile
r=Path(__file__).resolve().parents[1];runtime=r/'.android-local';jdk=runtime/'jdk17';sdk=runtime/'android-sdk';tools=sdk/'build-tools/35.0.0';android=sdk/'platforms/android-35/android.jar';out=r/'artifacts/s142-return/device-test';out.mkdir(parents=True,exist_ok=False)
env=dict(os.environ,JAVA_HOME=str(jdk));classes=r/'android/app/build/intermediates/javac/standardRelease/compileStandardReleaseJavaWithJavac/classes';assert classes.is_dir(),'Build the current standard release first'
def run(*args):return subprocess.check_output(list(map(str,args)),env=env,stderr=subprocess.STDOUT)
(out/'classes').mkdir();(out/'dex').mkdir()
run(jdk/'bin/javac','-encoding','UTF-8','-source','8','-target','8','-cp',str(android)+':'+str(classes),'-d',out/'classes',r/'tests/android/systemback52/SystemBackRunner.java')
run(tools/'d8','--lib',android,'--min-api','26','--output',out/'dex',*sorted((out/'classes').rglob('*.class')))
(out/'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.zhixiaoce.kaishi.backtest"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35"/><application android:label="开视返回开发验证"/><instrumentation android:name="org.zhixiaoce.aperture.SystemBackRunner" android:targetPackage="org.zhixiaoce.kaishi"/></manifest>''')
run(tools/'aapt','package','-f','-M',out/'AndroidManifest.xml','-I',android,'-F',out/'resources.apk')
with zipfile.ZipFile(out/'resources.apk') as src,zipfile.ZipFile(out/'unsigned.apk','w') as apk:
 for name in src.namelist():apk.writestr(name,src.read(name))
 for p in (out/'dex').glob('*.dex'):apk.write(p,p.name)
run(tools/'zipalign','4',out/'unsigned.apk',out/'aligned.apk');private=Path('/home/ubuntu/.local/share/kaishi/signing')
listing=run(jdk/'bin/keytool','-list','-v','-keystore',private/'kaishi-release.jks','-storepass:file',private/'store-password').decode();alias=re.search(r'Alias name: ([^\n]+)',listing)[1]
run(tools/'apksigner','sign','--ks',private/'kaishi-release.jks','--ks-key-alias',alias,'--ks-pass','file:'+str(private/'store-password'),'--key-pass','file:'+str(private/'key-password'),'--out',out/'test.apk',out/'aligned.apk')
run(tools/'apksigner','verify','--min-sdk-version','26',out/'test.apk')
sources=[r/'scripts/s142-build-device-test.py',r/'tests/android/systemback52/SystemBackRunner.java'];receipt={'compiled':True,'run':False,'targetPackage':'org.zhixiaoce.kaishi','instrumentation':'org.zhixiaoce.kaishi.backtest/org.zhixiaoce.aperture.SystemBackRunner','syntheticPlaybackState':True,'decoderExecuted':False,'shippedInProduct':False,'sha256':hashlib.sha256((out/'test.apk').read_bytes()).hexdigest(),'sources':{str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
(r/'docs/verification/s142-device-driver.json').write_text(json.dumps(receipt,indent=2)+'\n');print('Separate Android system-Back driver compiled and signed; not run, no device attached')
