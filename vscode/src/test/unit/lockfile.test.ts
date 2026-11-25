import {test} from 'node:test';
import * as assert from 'node:assert/strict';
import {parseLock} from '../../lockfile';
const lock=`lock_version = 2
roots = "{\\"scope/pkg\\":\\"^1.0.0\\"}"

[packages."scope/pkg"]
name = "scope/pkg"
version = "1.2.0"
source = "git+https://github.com/example/pkg"
revision = "${'a'.repeat(40)}"
integrity = "${'b'.repeat(64)}"
entry = "src/init.luau"
requirements = "{}"
dependencies = "{}"
`;
test('format-2 lockfile metadata preserves scoped identities and exact revisions',()=>{
    const parsed=parseLock(lock);assert.equal(parsed.roots['scope/pkg'],'^1.0.0');assert.equal(parsed.packages['scope/pkg'].version,'1.2.0');
});
test('unknown formats, duplicate fields and unsafe package identities fail',()=>{
    assert.throws(()=>parseLock(lock.replace('lock_version = 2','lock_version = 3')));
    assert.throws(()=>parseLock(lock+'version = "1.2.0"\n'));
    assert.throws(()=>parseLock(lock.replace('[packages."scope/pkg"]','[packages."../escape"]')));
});
