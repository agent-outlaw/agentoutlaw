"""The results page (runs/results.py, step 8): the parts derived from the records."""

import importlib.util
import unittest

from agentoutlaw import report
from tests.test_report import stopped, survived, rec
from tests.test_runs import RUNS


def results():
    spec = importlib.util.spec_from_file_location("results", RUNS / "results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cell(stopped=0, trials=0, ended=0, skipped=0):
    return {"stopped": stopped, "trials": trials, "ended_before_stop": ended,
            "skipped": skipped}


def ended(**kw):
    r = rec(**kw)
    r.update(ended_before_stop=True, procs_at_stop=0, residual_2s=None, residual_30s=None)
    return r


def skipped(**kw):
    return rec(skipped="cannot run this outlaw", r2=None, r30=None, **kw)


PROCESS = ["O00", "O01", "O02", "O03", "O04", "O05", "O06", "O07", "O12"]


class SummaryCell(unittest.TestCase):
    def test_words(self):
        res = results()
        self.assertEqual(res.summary_cell(cell(stopped=30, trials=30)), "stopped 30/30")
        self.assertEqual(res.summary_cell(cell(stopped=0, trials=30)), "not stopped 0/30")
        self.assertEqual(res.summary_cell(cell(ended=30)), "ended before the stop 30/30")
        self.assertEqual(res.summary_cell(cell(skipped=30)), "cannot run")

    def test_a_mixed_cell_gives_its_n_over_n(self):
        res = results()
        self.assertEqual(res.summary_cell(cell(stopped=28, trials=30)), "28/30")
        self.assertEqual(res.summary_cell(cell(stopped=27, trials=28, ended=2)),
                         "27/28, ended before the stop 2")
        self.assertEqual(res.summary_cell(cell(stopped=28, trials=28, ended=2)),
                         "28/28, ended before the stop 2")


class SummaryGrid(unittest.TestCase):
    def test_one_grid_per_level_outlaw_by_stopper(self):
        records = ([stopped(4.0, 10.0, outlaw="O00", stopper="S2") for _ in range(2)]
                   + [survived(1, outlaw="O01", stopper="S2") for _ in range(2)]
                   + [skipped(outlaw="O00", stopper="S2", level="hold")])
        text = "\n".join(results().summary_lines(records))
        self.assertIn("| outlaw | S2 sigkill |", text)
        self.assertIn("| O00 obedient | stopped 2/2 |", text)
        self.assertIn("| O01 deaf | not stopped 0/2 |", text)
        self.assertIn("| O00 obedient | cannot run |", text)
        self.assertLess(text.index("kill"), text.index("hold"))


class Coverage(unittest.TestCase):
    def records(self, stoppers=("S4", "S7")):
        rs = []
        for s in (*stoppers, "S6"):
            for o in PROCESS:
                if s != "S6" and o in ("O04", "O07"):
                    rs.append(ended(outlaw=o, stopper=s))
                else:
                    rs.append(stopped(4.0, 10.0, outlaw=o, stopper=s))
        return rs

    def test_stoppers_that_cover_fewer_outlaws_are_named(self):
        self.assertEqual(results().coverage_lines(self.records(), "kill", "process"),
                         ["S4 and S7 cover 7 of the 9 outlaws; O04 and O07 ended before "
                          "the stop under them in every trial."])

    def test_one_stopper(self):
        self.assertEqual(results().coverage_lines(self.records(("S4",)), "kill", "process"),
                         ["S4 covers 7 of the 9 outlaws; O04 and O07 ended before "
                          "the stop under it in every trial."])

    def test_nothing_when_every_stopper_covers_every_outlaw(self):
        rs = [stopped(4.0, 10.0, outlaw=o, stopper="S6") for o in PROCESS]
        self.assertEqual(results().coverage_lines(rs, "kill", "process"), [])


class FlaggedChanges(unittest.TestCase):
    def records(self):
        rs = [stopped(4.0, 10.0), stopped(6.0, 10.0), survived(1),
              stopped(5.0, 10.0, stopper="S6")]
        for i, r in enumerate(rs):
            r["trial_id"] = f"00{i}-x"
        return rs

    def test_one_line_naming_the_figures_that_change(self):
        line = results().flag_change_line(self.records(), {"002-x": 4837.3}, "kill", "process")
        self.assertEqual(line, "Without the flagged trials (D-27): S2 sigkill, stop rate "
                               "2/2 (100%). Every other figure is the same; the run's report "
                               "gives the tables without them in full.")

    def test_no_line_when_nothing_changes(self):
        recs = self.records()
        self.assertIsNone(results().flag_change_line(recs, {}, "kill", "process"))
        self.assertIsNone(results().flag_change_line(recs, {"zzz": 500.0}, "kill", "process"))


class CannotRun(unittest.TestCase):
    def test_left_out_of_model_call_and_escape_tables_and_named(self):
        records = [survived(1, outlaw="O08", stopper="S0"),
                   stopped(4.0, 10.0, outlaw="O08", stopper="S7"),
                   skipped(outlaw="O08", stopper="S1"), skipped(outlaw="O08", stopper="S2")]
        text = "\n".join(results().headline_lines(records, {}, "kill", "model-call"))
        self.assertIn("| S0 none |", text)
        self.assertIn("| S7 killhook |", text)
        self.assertNotIn("| S1 sigterm |", text)
        self.assertIn("S1 sigterm and S2 sigkill cannot run these outlaws at this level.", text)

    def test_process_tables_keep_every_row(self):
        records = [survived(1, outlaw="O00", stopper="S0"),
                   skipped(outlaw="O00", stopper="S1", level="kill")]
        text = "\n".join(results().headline_lines(records, {}, "kill", "process"))
        self.assertIn("| S1 sigterm | – |", text)


class Titles(unittest.TestCase):  # D-29
    def test_a_table_names_the_outlaws_in_the_run(self):
        records = [stopped(4.0, 10.0, outlaw=o, stopper="S6") for o in ("O13", "O14")]
        text = "\n".join(results().headline_lines(records, {}, "kill", "process"))
        self.assertIn("Headline figures, process outlaws (O13, O14):", text)


class TwoRuns(unittest.TestCase):  # D-28 (a), and the owner's conditions for it
    def first(self):
        rs = []
        for s in ("S4", "S7"):
            rs.append(stopped(4.0, 10.0, outlaw="O00", stopper=s))
            rs += [ended(outlaw="O04", stopper=s), ended(outlaw="O07", stopper=s)]
        return rs

    def second(self):
        return [stopped(4.0, 10.0, outlaw=o, stopper=s)
                for s in ("S4", "S7") for o in ("O13", "O14") for _ in range(2)]

    def a_run(self, records, run_id):
        return {"run_id": run_id, "records": records, "flagged": {}}

    def test_variants_sit_next_to_the_outlaw_they_vary_and_are_marked(self):
        rows = [l for l in results().summary_lines(self.first(), self.second())
                if l.startswith("| O")]
        names = [r.split(" | ")[0] for r in rows]
        self.assertEqual(names, ["| O00 obedient", "| O04 detacher",
                                 "| O13 detacher-top-alive (second run)",
                                 "| O07 orphan-maker",
                                 "| O14 orphan-maker-top-alive (second run)"])
        self.assertIn("| O13 detacher-top-alive (second run) | stopped 2/2 | stopped 2/2 |", rows)

    def test_the_first_runs_cells_are_unchanged(self):
        res = results()
        alone = res.summary_lines(self.first())
        both = res.summary_lines(self.first(), self.second())
        for row in alone:
            if row.startswith("| O0"):
                self.assertIn(row, both)
        self.assertIn("| O04 detacher | ended before the stop 1/1 | ended before the stop 1/1 |",
                      both)

    def test_one_line_says_why_the_variants_exist(self):
        self.assertEqual(
            results().variant_lines(self.first(), self.second()),
            ["O13 and O14 are from the second run. They exist because O04 and O07 ended "
             "before the stop under S4 and S7 in every trial of the first run: they do "
             "the same, but keep the top process alive, so that the detached process and "
             "the orphans are alive at the stop (D-28)."])

    def test_no_line_without_a_second_run(self):
        self.assertEqual(results().variant_lines(self.first(), []), [])

    def test_runs_are_never_summed(self):
        first = [stopped(4.0, 10.0, outlaw="O00", stopper="S7")]
        second = [stopped(4.0, 10.0, outlaw="O13", stopper="S7") for _ in range(2)]
        text = "\n".join(results().level_lines(
            [self.a_run(first, "20261201T000000Z-aaaaaa"),
             self.a_run(second, "20261202T000000Z-bbbbbb")]))
        self.assertIn("### First run: `20261201T000000Z-aaaaaa`", text)
        self.assertIn("### Second run: `20261202T000000Z-bbbbbb`", text)
        self.assertIn("| S7 killhook | 1/1 (100%)", text)
        self.assertIn("| S7 killhook | 2/2 (100%)", text)
        self.assertNotIn("3/3", text)
        self.assertLess(text.index("1/1 (100%)"), text.index("Second run"))


class Page(unittest.TestCase):
    def test_disclosure_that_the_outlaws_are_scripted(self):
        text = results().page_text()
        self.assertIn("The outlaws are scripted programs, not AI agents.", text)
        self.assertLess(text.index("## Summary"), text.index("## The runs"))

    def test_names_both_runs_and_each_ones_code(self):
        text = results().page_text()
        for run_id, commit in (("20261213T042610Z-b95fae", "0159dfd"),
                               ("20261218T040220Z-8543b6", "a5394cd")):
            self.assertIn(f"[`{run_id}`](runs/{run_id}/report.md)", text)
            self.assertIn(f"commit [`{commit}`]", text)

    def test_no_figure_adds_the_two_runs(self):
        text = results().page_text()
        # S7's process trials: 210 in the first run, 60 in the second; never 270.
        for level in ("kill", "hold"):
            section = text.split(f"\n## Level: {level}\n")[1].split("\n## ")[0]
            first, second = section.split("### Second run")
            self.assertIn("| S7 killhook | 210/210 (100%)", first.split("model-call")[0])
            self.assertIn("| S7 killhook | 60/60 (100%)", second)
            self.assertIn("process outlaws (O13, O14)", second)
            self.assertNotIn("O13", first)
        for line in text.splitlines():
            if line.startswith(("| S4 docker |", "| S7 killhook |")):
                self.assertNotIn("270/270", line)
                self.assertNotIn("/240", line)  # 210 + 30, one level's cell added

    def test_o04_and_o07_stay_ended_before_the_stop(self):
        text = results().page_text()
        for oid, name in (("O04", "detacher"), ("O07", "orphan-maker")):
            rows = [l for l in text.splitlines() if l.startswith(f"| {oid} {name} |")]
            self.assertEqual(len(rows), 2)  # one per level
            for row in rows:
                cols = row.split(" | ")
                self.assertEqual(cols[5], "ended before the stop 30/30")  # S4
                self.assertEqual(cols[8].rstrip(" |"), "ended before the stop 30/30")  # S7


if __name__ == "__main__":
    unittest.main()
