"""Offline tests using synthetic data, isolated from shipped profile assets."""
import io
import json
from pathlib import Path
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from PIL import Image
import update_profile as u

def project(name, id, stars, **kw):
    return dict(name=name,id=id,stargazers_count=stars,private=False,
                owner={"login":u.LOGIN},fork=False,archived=False,
                description="Test <script> & data",language="Python",pushed_at="2026-01-01T00:00:00Z",**kw)

class ProfileTests(TestCase):
    def test_refresh_and_failure(self):
        repos=[project("VidaSave",1,2),project("A-new-project",2,7),project(u.LOGIN,3,1)]
        account=dict(login=u.LOGIN,public_repos=3,followers=5,following=1)
        def api(path):
            if path=="/users/"+u.LOGIN:return account
            if "/repos?" in path:return repos
            if path.endswith("/languages"):return {"Python":200,"HTML":50}
            raise AssertionError(path)
        with TemporaryDirectory() as d:
            root=Path(d);(root/"assets").mkdir()
            (root/"README.md").write_bytes((u.ROOT/"README.md").read_bytes())
            with patch.object(u,"ROOT",root),patch.object(u,"get",api):
                u.update()
                r=(root/"README.md").read_text()
                saved=json.loads((root/"assets/github-snapshot.json").read_text())
                img=(root/"assets/github-snapshot.png").read_bytes()
                self.assertEqual(Image.open(io.BytesIO(img)).size,(1120,448))
                self.assertEqual(saved["stars_received"],10)
                self.assertEqual(saved["language_bytes"],{"Python":400,"HTML":100})
                self.assertEqual([p["name"] for p in saved["projects"]],["VidaSave","A-new-project"])
                self.assertIn("A-new-project",r)
                self.assertNotIn("gg-uuu",r)
                self.assertIn("&lt;script&gt; &amp; data",r)
                self.assertIn("elvismathu001@gmail.com",r)
                self.assertIn("0792420502",r)
                self.assertIn("assets/nairobi-rooftop.gif",r)
                with patch.object(u,"get",side_effect=RuntimeError("offline")):
                    with self.assertRaises(RuntimeError):u.update()
                    self.assertEqual((root/"README.md").read_text(),r)
                    self.assertEqual((root/"assets/github-snapshot.png").read_bytes(),img)
                    self.assertEqual(json.loads((root/"assets/github-snapshot.json").read_text()),saved)
    def test_incomplete_list(self):
        with patch.object(u,"get",side_effect=[{"login":u.LOGIN,"public_repos":1,"followers":0,"following":0},[]]):
            with self.assertRaises(RuntimeError):u.load()
    def test_pending_visual(self):
        img=u.snapshot_png()
        self.assertEqual(Image.open(io.BytesIO(img)).size,(1120,448))
if __name__=="__main__":main()
