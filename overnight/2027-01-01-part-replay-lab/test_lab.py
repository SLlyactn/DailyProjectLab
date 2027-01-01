import unittest
import lab

def run(*path):
    api = lab.Session("fixed")
    return [api.request(x) for x in path], api.snapshot()


class Tests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(run("finish")[0],[409])

    def test_retry(self):
        self.assertEqual(run("1A","1A")[0],[201,200])

    def test_conflict(self):
        self.assertEqual(run("1A","1X")[1][1],"A")

    def test_reverse(self):
        self.assertEqual(run("2B","1X","finish")[1][-1],"XB")

    def test_repeat_finish(self):
        self.assertEqual(run("1A","2B","finish","finish")[0][-1],200)

    def test_abort(self):
        self.assertEqual(run("1A","abort")[1],("aborted",None,None,None))

    def test_late(self):
        self.assertEqual(run("abort","1X")[0][-1],410)

    def test_immutable(self):
        self.assertEqual(run("1A","2B","finish","1X")[1],("done","A","B","AB"))

    def test_poll(self):
        self.assertEqual(run("1X","poll")[1],run("1X")[1])

    def test_resume(self):
        self.assertEqual(run("1A","finish","2B","finish")[1][-1],"AB")

    def test_clean(self):
        self.assertTrue(lab.demo("fixed")["ok"])

    def test_paths(self):
        self.assertEqual(lab.demo("fixed")["paths"],1554)

    def test_order_bug(self):
        self.assertEqual(lab.demo("arrival")["first"]["path"],("2B","1A","finish"))

    def test_blind(self):
        self.assertEqual(lab.demo("arrival")["status_failures"],0)

    def test_overwrite(self):
        self.assertEqual(lab.demo("overwrite")["state_or_status_failures"],254)

    def test_aborted(self):
        self.assertEqual(lab.demo("late")["first"]["path"],("abort","1A"))
