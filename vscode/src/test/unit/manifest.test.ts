import {test} from 'node:test';
import * as assert from 'node:assert/strict';
import {parseManifest,validateManifest,validName,validRange,validSpec,safeRelative} from '../../manifest';
const manifest='[package]\nname="example"\nversion="0.1.0"\nentry="src/init.luau"\n[dependencies]\n"scope/package"="^1.2.3"\n[scripts]\nstart="luauxtx src/main.luau"\n';
test('valid XTPKG scalar TOML and scoped dependency',()=>assert.deepEqual(validateManifest(parseManifest(manifest)),[]));
test('unknown tables are preserved/ignored, including their arrays',()=>assert.deepEqual(validateManifest(parseManifest(manifest+'[custom]\narray=[1,2]\n')),[]));
test('arrays and inline tables in supported sections fail',()=>{for(const value of ['[1,2]','{path="x"}','1.2','"""multiline"""'])assert.ok(parseManifest(manifest+`[bin]\ntool=${value}\n`).issues.length);});
test('comments and literal strings are parsed without stripping quoted hashes',()=>{const parsed=parseManifest(manifest+'[bin]\ntool=\'src/#tool.luau\' # comment\n');assert.equal(parsed.sections.bin.tool,'src/#tool.luau');});
test('duplicate sections and keys fail',()=>{assert.ok(parseManifest(manifest+'[package]\nname="other"').issues.length);assert.ok(parseManifest(manifest+'start="second"').issues.length);});
test('native capability declarations fail',()=>assert.ok(validateManifest(parseManifest(manifest.replace('version=', 'native=true\nversion='))).some(i=>i.message.includes('Native'))));
test('package names are portable and lowercase',()=>{for(const name of ['pretty','scope/pkg','a-b_2'])assert.ok(validName(name));for(const name of ['A','@scope/pkg','a/b/c','con','lpt1','a/../b',''])assert.ok(!validName(name));});
test('ranges match XTPKG grammar, not full npm semver grammar',()=>{for(const value of ['*','1.2.3','^1.0.0','~0.2.1','>=1.0.0 <2.0.0','1.2.x','1.2.3-beta.1'])assert.ok(validRange(value),value);for(const value of ['','1','1.2','v1.2.3','1.0.0 || 2.0.0','1.0.0 - 2.0.0','01.2.3','1.0.0-beta.01'])assert.ok(!validRange(value),value);});
test('explicit paths and exact HTTPS Git specs',()=>{assert.ok(validSpec('path:../local'));assert.ok(validSpec('git+https://example.com/repo#'+'a'.repeat(40)));assert.ok(!validSpec('path:'));assert.ok(!validSpec('git+https://user:secret@example.com/repo#'+'a'.repeat(40)));assert.ok(!validSpec('git+https://example.com/repo#main'));});
test('package file paths reject escapes and device names',()=>{for(const value of ['src/init.luau','source file.lua'])assert.ok(safeRelative(value));for(const value of ['../x','/x','a\\b','a//b','con.lua','x.','x '.repeat(200)])assert.ok(!safeRelative(value));});

test('build-only manifests, Windows versions and array settings',()=>{
    const parsed=parseManifest('[build]\nentrypoint="src/app.luau"\ncompress=true\ninclude=[\n"icons/**",\n\'a,b\',\n]\n[build.windows]\nsubsystem="windows"\nexecutionLevel="asInvoker"\nfileVersion="1.2.3.0"');
    assert.deepEqual(validateManifest(parsed),[]);
    assert.deepEqual(parsed.sections.build.include,['icons/**','a,b']);
    assert.equal(validateManifest(parseManifest('[build]\nstrip="false"\n[build.windows]\nexecutionLevel="invalid"\nproductVersion="1.65536"')).length,3);
});
test('registry-qualified dependencies preserve strict package names',()=>{
    const data=manifest.replace('"scope/package"','"tools:scope/package"')+'[registries]\ntools="https://example.test/index"\n';
    assert.deepEqual(validateManifest(parseManifest(data)),[]);
    assert.ok(validateManifest(parseManifest(data.replace('tools:','git:'))).length);
    assert.ok(validateManifest(parseManifest(data.replace('name="example"','name="tools:example"'))).length);
});
