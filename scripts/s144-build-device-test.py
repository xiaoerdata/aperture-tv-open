"""Build separately signed development instrumentation; never included in product/release assets."""
from pathlib import Path
import hashlib,json,os,re,subprocess,zipfile,tempfile,secrets
r=Path(__file__).resolve().parents[1];runtime=r/'.android-local';jdk=runtime/'jdk17';sdk=runtime/'android-sdk';tools=sdk/'build-tools/35.0.0';android=sdk/'platforms/android-35/android.jar';out=r/'artifacts/s144-release-crash/device-test';out.mkdir(parents=True,exist_ok=False)
env=dict(os.environ,JAVA_HOME=str(jdk));classes=r/'android/app/build/intermediates/javac/standardRelease/compileStandardReleaseJavaWithJavac/classes';assert classes.is_dir(),'Build the current standard release first'
def run(*args):return subprocess.check_output(list(map(str,args)),env=env,stderr=subprocess.STDOUT)
(out/'classes').mkdir();(out/'dex').mkdir()
run(jdk/'bin/javac','-encoding','UTF-8','-source','8','-target','8','-cp',':'.join(map(str,[android,classes,*[next((runtime/'gradle-user/caches/modules-2/files-2.1'/name).rglob('*.jar')) for name in ['com.squareup.okhttp3/okhttp/4.12.0','com.squareup.okio/okio-jvm/3.6.0','org.jetbrains.kotlin/kotlin-stdlib/1.9.10']]])),'-d',out/'classes',r/'tests/android/playerrelease53/PlayerReleaseRunner.java')
run(tools/'d8','--lib',android,'--min-api','26','--output',out/'dex',*sorted((out/'classes').rglob('*.class')))
(out/'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.zhixiaoce.kaishi.releasetest"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35"/><application android:label="开视返回开发验证"/><instrumentation android:name="org.zhixiaoce.aperture.PlayerReleaseRunner" android:targetPackage="org.zhixiaoce.kaishi"/></manifest>''')
run(tools/'aapt','package','-f','-M',out/'AndroidManifest.xml','-I',android,'-F',out/'resources.apk')
with tempfile.TemporaryDirectory(prefix='kaishi-test-tls-') as d:
 fixture=Path(d)/'fixture.p12';password=Path(d)/'fixture-password';password.write_text(secrets.token_urlsafe(24));password.chmod(0o600)
 run(jdk/'bin/keytool','-genkeypair','-alias','fixture','-keyalg','RSA','-keysize','2048','-validity','30','-dname','CN=localhost','-ext','SAN=dns:localhost,ip:127.0.0.1','-storetype','PKCS12','-keystore',fixture,'-storepass:file',password,'-noprompt')
 with zipfile.ZipFile(out/'resources.apk','a') as z:z.write(fixture,'assets/fixture.p12');z.write(password,'assets/fixture-password')
with zipfile.ZipFile(out/'resources.apk') as src,zipfile.ZipFile(out/'unsigned.apk','w') as apk:
 for name in src.namelist():apk.writestr(name,src.read(name))
 for p in (out/'dex').glob('*.dex'):apk.write(p,p.name)
run(tools/'zipalign','4',out/'unsigned.apk',out/'aligned.apk');private=Path('/home/ubuntu/.local/share/kaishi/signing')
listing=run(jdk/'bin/keytool','-list','-v','-keystore',private/'kaishi-release.jks','-storepass:file',private/'store-password').decode();alias=re.search(r'Alias name: ([^\n]+)',listing)[1]
run(tools/'apksigner','sign','--ks',private/'kaishi-release.jks','--ks-key-alias',alias,'--ks-pass','file:'+str(private/'store-password'),'--key-pass','file:'+str(private/'key-password'),'--out',out/'test.apk',out/'aligned.apk')
run(tools/'apksigner','verify','--min-sdk-version','26',out/'test.apk')
sources=[r/'scripts/s144-build-device-test.py',r/'tests/android/playerrelease53/PlayerReleaseRunner.java'];receipt={'compiled':True,'run':False,'targetPackage':'org.zhixiaoce.kaishi','instrumentation':'org.zhixiaoce.kaishi.releasetest/org.zhixiaoce.aperture.PlayerReleaseRunner','actualPlayerReleaseDriver':True,'idleLocalTlsFixture':True,'fixtureIdentityGeneratedOnlyForPrivateTestApk':True,'decoderExecuted':False,'shippedInProduct':False,'sha256':hashlib.sha256((out/'test.apk').read_bytes()).hexdigest(),'sources':{str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
(r/'docs/verification/s144-device-driver.json').write_text(json.dumps(receipt,indent=2)+'\n');print('Separate real-player/TLS Android driver compiled and signed; not run, no device attached')
