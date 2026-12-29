import copy
import unittest
from lab import Need, version, resolve, fixture, roots_for, lock, verify_lock, demo


class ResolverTest(unittest.TestCase):
    def test_backtracks(self):
        r=demo("backtrack")
        self.assertEqual(r["status"],"resolved")
        self.assertEqual(r["packages"],{"arraylib":"1.5.0","notebook":"1.0.0","renderer":"1.0.0"})
        self.assertTrue(any(x["event"]=="backtrack" and x["package"]=="notebook" and x["version"]=="2.0.0" for x in r["trace"]))

    def test_conflict_sources(self):
        r=demo("conflict")
        self.assertEqual(r["status"],"unsatisfiable")
        x=next(x for x in r["trace"] if x["event"]=="conflict")
        self.assertEqual(x["package"],"arraylib")
        self.assertEqual({q["source"] for q in x["requirements"]},{"legacy-plugin==1.0.0","modern-plugin==1.0.0"})

    def test_cycle_terminates(self):
        self.assertEqual(demo("cycle")["packages"], {"cycle-a":"1.0.0","cycle-b":"1.0.0"})

    def test_empty(self):
        self.assertEqual(demo("empty")["packages"],{})

    def test_unknown(self):
        self.assertEqual(resolve(fixture(),[Need("missing","==1.0.0","root")])["status"],"unsatisfiable")

    def test_budget_distinct_from_unsatisfiable(self):
        self.assertEqual(resolve(fixture(),roots_for("backtrack"),1)["status"],"budget_exhausted")

    def test_deterministic(self):
        self.assertEqual(demo("backtrack"),demo("backtrack"))

    def test_numeric_version_sort(self):
        self.assertGreater(version("1.10.0"),version("1.9.0"))

    def test_constraint_intersection(self):
        n=Need("a",">=1.0.0,<2.0.0","root")
        self.assertTrue(n.accepts("1.5.1"))
        self.assertFalse(n.accepts("2.0.0"))
        self.assertFalse(n.accepts("0.9.0"))

    def test_reject_unsupported(self):
        for spec in ["~=1.1.0","==1.1","==01.1.0","==1.1.0rc1",""]:
            with self.assertRaises(ValueError):
                Need("a",spec,"root")


class LockTests(unittest.TestCase):
    def setUp(self):
        self.c=fixture(); self.roots=roots_for("backtrack")
        self.saved=lock(self.c,self.roots,resolve(self.c,self.roots)["packages"])

    def test_valid(self):
        self.assertEqual(verify_lock(self.c,self.roots,self.saved),{"status":"valid","errors":[]})

    def test_metadata_drift(self):
        self.assertEqual(demo("backtrack")["after_metadata_change"]["status"],"stale")

    def test_new_unused_version_does_not_invalidate(self):
        self.c["arraylib"]["3.0.0"]=[]
        self.assertEqual(verify_lock(self.c,self.roots,self.saved)["status"],"valid")

    def test_new_root_invalidates(self):
        roots=self.roots+[Need("legacy-plugin",">=1.0.0","root")]
        self.assertEqual(verify_lock(self.c,roots,self.saved)["status"],"stale")

    def test_missing_dependency(self):
        del self.saved["packages"]["renderer"]
        self.assertEqual(verify_lock(self.c,self.roots,self.saved)["status"],"stale")

    def test_extra_pin(self):
        self.saved["packages"]["cycle-a"]="1.0.0"
        self.assertIn("unreachable pin: cycle-a",verify_lock(self.c,self.roots,self.saved)["errors"])

    def test_same_feasible_graph_but_metadata_change(self):
        self.c["renderer"]["1.0.0"]=[("arraylib","<3.0.0")]
        self.assertEqual(verify_lock(self.c,self.roots,self.saved)["errors"],
                         ["root constraints or selected dependency metadata changed"])

    def test_digest_tamper_detectable(self):
        self.saved["digest"]="0"*64
        self.assertEqual(verify_lock(self.c,self.roots,self.saved)["status"],"stale")

    def test_pin_conflict(self):
        self.saved["packages"]["arraylib"]="2.0.0"
        self.assertEqual(verify_lock(self.c,self.roots,self.saved)["status"],"stale")


if __name__ == "__main__":
    unittest.main()
