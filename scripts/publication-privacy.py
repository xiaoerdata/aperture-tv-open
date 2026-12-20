#!/usr/bin/env python3
"""Fail-closed publication check. Never prints matched values or connects to endpoints.
Private policy lives outside the repository, approved binary hashes are per file.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, io, ipaddress, json, os, re, sys, zipfile

# Keep raw evidence, signer helpers and internal release orchestration on the maintainer machine.
PRIVATE_PREFIXES=('docs/images/','docs/verification/','media/','private-preview/','artifacts/','integrations/','design-assets/s')
PRIVATE_NAMES={'docs/process/JOURNAL.md','docs/process/PROMPTS-001.md','android/local.properties','publication-privacy.json'}
PRIVATE_COMPONENTS={'.git','.data','.android-local','.env','.venv','.gradle','node_modules','__pycache__','build','output'}
PRIVATE_EXTENSIONS={'.jks','.keystore','.p12','.pfx','.key','.pem','.log','.tap','.pyc'}
RULES={
 'github-credential':rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b',
 'provider-credential':rb'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{40,}\b',
 'cloud-access-key':rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
 'private-key':rb'-----BEGIN (?:(?:RSA|EC|DSA|OPENSSH|ENCRYPTED) )?PRIVATE KEY-----',
 'developer-path':rb'(?i)(?:/home/[a-z0-9_.-]+/|/root/|/mnt/dev-data/|/Users/[a-z0-9_.-]+/|[A-Z]:\\Users\\[^\\\r\n]+\\)',
 'credential-in-url':rb'(?i)(?:https?|wss?|ftp|smb)://[^\s/<>"\']{1,200}:[^\s/<>"\']{1,200}@',
 'query-access-code':rb'(?i)[?&](?:sharecode|access_token|api_key|apikey|token|password|secret)=[A-Za-z0-9_\-]{6,}(?![A-Za-z0-9_\-])',
}
PATTERNS={name:re.compile(pattern) for name,pattern in RULES.items()}
URL=re.compile(rb'(?i)(?:https?|wss?|smb|ssh|rtsp|rtmp|ftp)://([a-z0-9][a-z0-9.-]{0,252}|\[[0-9a-f:]+\])(?=[:/\s"\'?#<>\x00]|$)')
# Exact public service destinations and conventional non-routable fixture names only.
HOST_LITERAL=re.compile(rb"(?i)(?:\b(?:host(?:name)?|domain|origin|baseurl|endpoint|server(?:host|name)?)\s*[:=]\s*|[\"'](?:host(?:name)?|domain|origin|baseurl|endpoint|server(?:host|name)?)[\"']\s*:\s*)[\"']([a-z0-9][a-z0-9.-]{1,252})[\"']")
RUNTIME_HOSTS={'appassets.androidplatform.net','ipwho.is','api.open-meteo.com','geocoding-api.open-meteo.com','api.themoviedb.org','image.tmdb.org','api.tvmaze.com','www.themoviedb.org'}
EXAMPLE_IPS={'127.0.0.1','10.0.2.2','192.0.2.20','192.168.1.1','192.168.1.2','192.168.1.10','192.168.1.12','192.168.1.20','192.168.1.50','192.168.31.7','169.254.1.1','8.8.8.8'}
FIXTURE_HOSTS={'example.com','example.net','example.org','screen.example.com','localhost','bad','evil','invalid','name','nas','other','private','u','user','your-home'}

def private_path(name):
 p=PurePosixPath(name)
 return (p.is_absolute() or '..' in p.parts or any(v in PRIVATE_COMPONENTS or v.startswith('.env.') for v in p.parts) or p.suffix.lower() in PRIVATE_EXTENSIONS or p.name=='publication-privacy.json' or p.name.endswith('-gate.json') and p.name.startswith('publication-') or name in PRIVATE_NAMES or name.startswith(PRIVATE_PREFIXES) or name.startswith('docs/process/PROMPTS-') or (name.startswith('docs/process/') and name!='docs/process/README.md') or (name.startswith('scripts/') and re.search(r'/s\d+-(?:build-candidate[s]?|build-parents|build-device-test|prepare-source|upload-source|release-gate|freeze-candidate|final-delivery)',name)))

def sha(data):return hashlib.sha256(data).hexdigest()
def binary(name,data):return b'\0' in data[:4096] or PurePosixPath(name).suffix.lower() in {'.png','.jpg','.jpeg','.webp','.gif','.woff2','.woff','.otf','.ttf','.mp4','.webm','.apk','.zip','.jar','.pdf','.gz','.imy','.so'}
def approved_host(host,policy,name):
 host=host.lower().rstrip('.')
 if host in RUNTIME_HOSTS or host in policy.get('approvedPublicHosts',[]):return True
 if host in FIXTURE_HOSTS or host.endswith(('.example','.invalid','.test')):return True
 if host in EXAMPLE_IPS and (name.startswith(('docs/','tests/','examples/','scripts/')) or host in {'127.0.0.1','192.168.1.20'}):return True
 return False

def public_ca_bundle(name,data,policy):
 # These are third-party public trust stores, never application signing files.
 # Require exact path, reviewed digest and certificate-only contents.
 if name.partition('!')[2] not in ('assets/chaquopy/cacert.pem','assets/chaquopy/requirements-common.imy!certifi/cacert.pem'):return False
 if policy.get('reviewedPublicCaSha256',{}).get(name)!=sha(data):return False
 pem=re.compile(rb'-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----')
 remainder=pem.sub(b'',data)
 return bool(pem.search(data)) and all(not line.strip() or line.startswith(b'#') for line in remainder.splitlines())

def findings(name,data,policy,check_binary=True):
 reasons=set()
 if '!' not in name and private_path(name):reasons.add('private-source-path')
 if '!' in name:
  member=PurePosixPath(name.rsplit('!',1)[-1]);
  if member.suffix.lower() in (PRIVATE_EXTENSIONS- {'.pyc'}) and not public_ca_bundle(name,data,policy):reasons.add('private-source-path')
  if member.name=='publication-privacy.json' or any(part in {'.env','.git','.android-local'} or part.startswith('.env.') for part in member.parts):reasons.add('private-source-path')
 for rule,rx in PATTERNS.items():
  if rx.search(data):reasons.add(rule)
 # Maintainer denylist is private; literal patterns are never in emitted receipts.
 lower=data.lower()
 for term in policy.get('blockedLiterals',[]):
  if not isinstance(term,str) or len(term)<3:raise ValueError('Invalid private denylist entry')
  if any(term.lower().encode(enc) in lower for enc in ('utf-8','utf-16le','utf-16be')) or term.lower() in name.lower():reasons.add('maintainer-denylist')
 # Third-party libraries/docs also need exact approved domains; test .invalid/.example only.
 for match in list(URL.finditer(data))+list(HOST_LITERAL.finditer(data)):
  host=match.group(1).decode('ascii').lower()
  if not approved_host(host,policy,name):reasons.add('unapproved-url-host')
 if check_binary and binary(name,data):
  if policy.get('approvedBinarySha256',{}).get(name)!=sha(data):reasons.add('binary-not-reviewed-by-hash')
 # Synthetic security fixtures are individually reviewed, never a path-wide bypass. Denylist always wins.
 exception=policy.get('reviewedFixtureSha256',{}).get(name)
 if exception==sha(data):reasons-=set(policy.get('reviewedFixtureRules',{}).get(name,[]))-{'maintainer-denylist','private-source-path','binary-not-reviewed-by-hash'}
 return sorted(reasons)

def inspect_directory(root,policy):
 root=root.resolve();result=[];count=0
 for p in sorted(root.rglob('*')):
  name=p.relative_to(root).as_posix()
  if p.is_symlink():result.append({'path':name,'rules':['symlink']});continue
  if not p.is_file():continue
  count+=1
  data=p.read_bytes();rules=findings(name,data,policy)
  if rules:result.append({'path':name,'rules':rules})
 return count,result

def inspect_archive(path,policy):
 # APK and nested Python ZIPs: validate every member, do not execute or extract.
 issues=[];count=0;total=0
 def visit(blob,prefix,depth):
  nonlocal count,total
  with zipfile.ZipFile(io.BytesIO(blob)) as z:
   seen=set()
   for entry in z.infolist():
    if entry.is_dir():continue
    name=entry.filename;parts=PurePosixPath(name).parts
    if name in seen or name.startswith('/') or '..' in parts or '\\' in name or depth>3:raise ValueError('Invalid or duplicate ZIP member')
    seen.add(name);count+=1;total+=entry.file_size
    if total>1024*1024*1024 or count>30000:raise ValueError('ZIP inspection budget exceeded')
    data=z.read(entry);location=prefix+'!'+name
    if data.startswith(b'PK\x03\x04'):visit(data,location,depth+1);continue
    # Explicitly inspect compressed members, including DEX and native binaries. Exact approved
    # third-party artifact bytes are the only way to exempt a noisy fixture; never the denylist.
    rules=findings(location,data,policy,check_binary=False)
    if rules:issues.append({'path':location,'rules':rules})
 visit(path.read_bytes(),path.name,0)
 # An entire APK must also be approved by its exact hash; visual inspection cannot be inferred.
 if policy.get('approvedBinarySha256',{}).get(path.name)!=sha(path.read_bytes()):issues.append({'path':path.name,'rules':['apk-not-reviewed-by-hash']})
 return count,issues

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--directory',type=Path);ap.add_argument('--apk',type=Path,action='append',default=[]);ap.add_argument('--policy',type=Path,default=None);ap.add_argument('--receipt',type=Path,required=True);ap.add_argument('--audit-only',action='store_true',help='Inventory only; never authorizes a release');a=ap.parse_args()
 if not a.directory and not a.apk:ap.error('Specify source directory or APK')
 path=a.policy or Path(os.environ.get('KAISHI_PUBLICATION_POLICY',str(Path.home()/'.config/kaishi/publication-privacy.json')))
 # A missing private policy must stop, not silently make the gate permissive.
 if not path.is_file() or path.is_symlink() or path.stat().st_mode&0o077:raise SystemExit('Private publication policy missing or must have mode 0600')
 policy=json.loads(path.read_text());count=0;issues=[]
 inventory_complete=policy.get('infrastructureInventoryComplete') is True and bool(policy.get('blockedLiterals'))
 if not inventory_complete and not a.audit_only:issues.append({'path':'<private-policy>','rules':['infrastructure-inventory-incomplete']})
 if a.directory:n,f=inspect_directory(a.directory,policy);count+=n;issues+=f
 for p in a.apk:n,f=inspect_archive(p,policy);count+=n;issues+=f
 receipt={'passed':not issues,'entriesScanned':count,'findings':issues,'matchedValuesIncluded':False,'policySha256':sha(path.read_bytes()),'infrastructureInventoryComplete':inventory_complete,'releaseGatePassed':not issues and not a.audit_only and inventory_complete,'auditOnly':a.audit_only,'productOrSourceReleaseAuthorized':False}
 a.receipt.parent.mkdir(parents=True,exist_ok=True);fd=os.open(a.receipt,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(receipt,f,indent=2);f.write('\n')
 print(json.dumps({'passed':not issues,'entriesScanned':count,'findingLocations':len(issues)}));return 1 if issues else 0
if __name__=='__main__':sys.exit(main())
