import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const gate=fileURLToPath(new URL('../scripts/publication-privacy.py',import.meta.url));
const script=fileURLToPath(new URL('../scripts/export-source.mjs',import.meta.url));
async function fixture(t){
 const root=await mkdtemp(join(tmpdir(),'aperture-export-fixture-'));
 t.after(()=>rm(root,{recursive:true,force:true}));
 for(const name of ['.github','shared','server','public','android','examples','docs','tests','scripts','media','design-assets','deploy','artifacts'])await mkdir(join(root,name));
 for(const name of ['AGENTS.md','INSTALL.md','README.md','LICENSE','THIRD_PARTY_NOTICES.md','CONTRIBUTING.md','SECURITY.md','package-lock.json','requirements.txt','.gitignore'])await writeFile(join(root,name),'Synthetic export fixture\n');
 await writeFile(join(root,'design-assets','fixture-license.txt'),'Synthetic asset provenance fixture\n');
 await writeFile(join(root,'scripts','publication-privacy.py'),await readFile(gate));
 await mkdir(join(root,'docs','images'),{recursive:true});await writeFile(join(root,'docs','images','private.txt'),'synthetic raw evidence');
 await writeFile(join(root,'artifacts','policy.json'),JSON.stringify({approvedPublicHosts:[],infrastructureInventoryComplete:true,blockedLiterals:['private-fixture.invalid'],approvedBinarySha256:{},reviewedFixtureSha256:{'scripts/publication-privacy.py':(await import('node:crypto')).createHash('sha256').update(await readFile(gate)).digest('hex')},reviewedFixtureRules:{'scripts/publication-privacy.py':['developer-path']}}),{mode:0o600});
 await writeFile(join(root,'package.json'),JSON.stringify({version:'0.0.0-fixture'}));
 return root;
}
const run=(root,args=[])=>spawnSync(process.execPath,[script,...args],{cwd:root,encoding:'utf8',env:{...process.env,KAISHI_PUBLICATION_POLICY:join(root,'artifacts','policy.json')}});

test('default export cannot overwrite a previously frozen archive',async t=>{
 const root=await fixture(t),path=join(root,'artifacts/aperture-tv-v0.0.0-fixture-source.tar.gz'),original=Buffer.from('frozen archive sentinel');
 await writeFile(path,original);
 const result=run(root);
 assert.notEqual(result.status,0);assert.match(result.stderr,/already exists; preserved unchanged/);
 assert.deepEqual(await readFile(path),original);
});

test('a named snapshot is a readable source tar, and repeated export preserves its bytes',async t=>{
 const root=await fixture(t),output='artifacts/review-source.tar.gz';
 const result=run(root,['--output',output]);assert.equal(result.status,0,result.stderr);
 const bytes=await readFile(join(root,output));
 const listing=spawnSync('tar',['-tzf',join(root,output)],{encoding:'utf8'});assert.equal(listing.status,0);assert.match(listing.stdout,/aperture-tv\/SOURCE-MANIFEST.json/);assert.match(listing.stdout,/aperture-tv\/design-assets\/fixture-license.txt/);assert.doesNotMatch(listing.stdout,/docs\/images\/private.txt/);
 const repeated=run(root,['--output',output]);assert.notEqual(repeated.status,0);assert.deepEqual(await readFile(join(root,output)),bytes);
 const outside=run(root,['--output','docs/not-an-artifact.tar.gz']);assert.notEqual(outside.status,0);
});

test('unknown external addresses fail closed and no archive is created',async t=>{const root=await fixture(t);await writeFile(join(root,'server','unsafe.mjs'),'const host = "unreviewed.example.com";');const result=run(root,['--output','artifacts/blocked.tar.gz']);assert.notEqual(result.status,0);assert.match(result.stderr,/Publication privacy gate failed/);await assert.rejects(readFile(join(root,'artifacts','blocked.tar.gz')),{code:'ENOENT'});});
