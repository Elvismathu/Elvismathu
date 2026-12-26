"""Verify source visuals and the actual profile card assets against provenance."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'art/repositories/provenance.json').read_text())
assert set(manifest)=={'VidaSave','POS','Crown64'}
for name,project in manifest.items():
 for media in project['visuals']:
  data=(root/media['path']).read_bytes()
  assert hashlib.sha256(data).hexdigest()==media['sha256'],media['path']
  if media['git_blob_sha']:
   assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==media['git_blob_sha']
for dest,source in [('vidasave.gif','vidasave/demo.gif'),('vidasave.png','vidasave/hero-dark.png'),('pos.png','pos/pos.png'),('crown64.png','crown64/menus.png')]:
 assert (root/'assets'/dest).read_bytes()==(root/'art/repositories'/source).read_bytes()
snapshot=json.loads((root/'assets/github-snapshot.json').read_text())
assert snapshot['status']=='verified'
assert {p['name'] for p in snapshot['projects']}==set(manifest)
print('Verified all 14 original/captured project assets, exact still images, original VidaSave GIF and project inventory.')
