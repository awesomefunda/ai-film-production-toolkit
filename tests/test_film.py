import argparse, copy, json, tempfile, unittest
from pathlib import Path
import film, ledger

ROOT=Path(__file__).resolve().parents[1]
class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.c=film.manifest(ROOT/"examples/generic/batch.json")
    def test_multiple_speakers_and_variable_durations(self):
        self.assertEqual([film.duration(self.c,s) for s in self.c["takes"]],[6,8])
        self.assertEqual(len(self.c["speakers"]),2)
    def bad(self,change):
        d=copy.deepcopy(self.c);change(d)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bad.json";p.write_text(json.dumps(d))
            with self.assertRaises(ValueError):film.manifest(p)
    def test_duplicate(self):self.bad(lambda c:c["takes"][1].update(id="T001"))
    def test_window(self):self.bad(lambda c:c["takes"][0]["dialogue"][0].update(end=11))
    def test_unknown_speaker(self):self.bad(lambda c:c["takes"][0]["dialogue"][0].update(speaker="other"))
    def test_odd_dimensions(self):self.bad(lambda c:c["output"].update(width=1279))
    def test_zero_outputs(self):self.bad(lambda c:c["generation"].update(outputs=0))
    def test_path_traversal(self):
        with self.assertRaises(ValueError):film.selected_path(".","T001","../evil.mp4")
    def test_budget_cost_multiple_outputs(self):
        self.c["generation"]["outputs"]=2
        self.assertEqual(film.estimate(self.c,self.c["takes"][0]),20)
    def test_budget_optional(self):
        self.c.pop("budget");self.assertEqual(film.estimate(self.c,self.c["takes"][0]),0)
    def test_ledger_approval_and_budget(self):
        s={"approved":False,"attempts":[]}
        with self.assertRaises(ValueError):ledger.reserve(self.c,s,"T001",10)
        s["approved"]=True
        with self.assertRaises(ValueError):ledger.reserve(self.c,s,"T001",95)
        a=ledger.reserve(self.c,s,"T001",10)
        ledger.review(s,a["id"],"rejected","Blurred shot")
        self.assertEqual(ledger.spent(s),10)
    def test_existing_output(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"existing.mp4";p.touch()
            with self.assertRaises(ValueError):film.make_parent(p)
    def test_init_project(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"new-project"
            args=argparse.Namespace(directory=root,title="A New Story")
            film.init_project(args)
            self.assertEqual(film.manifest(root/"batch.json")["title"],"A New Story")
            self.assertTrue((root/"media/source/takes").is_dir())
            self.assertTrue((root/"outputs").is_dir())
            self.assertEqual(film.read_json(root/"selections.json"),{"T001":1,"T002":1})
            with self.assertRaises(ValueError):film.init_project(args)

if __name__=="__main__":unittest.main()
