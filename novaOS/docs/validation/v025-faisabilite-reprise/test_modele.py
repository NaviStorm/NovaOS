# SPDX-License-Identifier: MIT
"""Synthetic counterexamples only. Run with python3 -B test_modele.py."""
from dataclasses import replace
from itertools import product
import unittest
import modele as m
import preuves


def alter(t, i, **changes):
    copy = list(t)
    phase, frame = copy[i]
    copy[i] = phase, replace(frame, **changes)
    return copy


def change_unit(t, j=0, **changes):
    out = list(t)
    for i, (_, f) in enumerate(t):
        u = list(f.units)
        u[j] = replace(u[j], **changes)
        out = alter(out, i, units=tuple(u))
    return out


class Geometry(unittest.TestCase):
    def test_placement_against_enumeration(self):
        # Forbid everything outside six bytes. Enumerate all aligned pairs
        # independently of the greedy solver, including an unused region.
        count = 0
        for shifts in product(range(3), repeat=2):
            options = []
            for shift in shifts:
                g = 1 << shift
                options.append([set()] + [set(range(a,b)) for a in range(0,6,g)
                                          for b in range(a+g,7,g)])
            unions = [a | b for a,b in product(*options)]
            for labels in product(range(3),repeat=6):
                need = {i for i,x in enumerate(labels) if x==1}
                avoid = {i for i,x in enumerate(labels) if x==2}
                if not need:
                    continue
                oracle = any(need <= u and u.isdisjoint(avoid) for u in unions)
                result = m.placement([(i,i+1) for i in need],
                                     [(i,i+1) for i in avoid]+[(6,1<<39)],39,shifts)
                self.assertEqual(result is not None,oracle,(labels,shifts))
                if result:
                    actual = set().union(*(range(*r) for r in result if r))
                    self.assertTrue(need <= actual and actual.isdisjoint(avoid))
                count += 1
        print("Placement cases:",count)

    def test_real_reservations_synthetic_targets(self):
        # Addresses to protect and granularity are deliberately synthetic.
        d, s = [[(a,b) for a,b,_ in preuves.CASES[k][3]] for k in ("Dynabook","MSI")]
        above = (1<<32,(1<<32)+4096)
        targets = [(0x63000000,0x63001000), (0x69000000,0x69001000), above]
        # Compare a conservative band policy to a hypothetical implementation
        # allowing a straddling high range, then add an explicit MMIO hole.
        self.assertIsNone(m.placement(targets,d,39,(12,12)))
        self.assertIsNotNone(m.placement(targets,d,39,(12,12),crossing_proven=True))
        holes = d + [(0x80000000,1<<32)]
        self.assertIsNone(m.placement(targets,holes,39,(12,12)))
        self.assertIsNone(m.placement(targets,holes,39,(12,12),crossing_proven=True))
        self.assertIsNotNone(m.placement(targets[1:],holes,39,(12,12)))
        between = (0x7a300000,0x7a301000)
        self.assertIsNone(m.placement([targets[0],between,above],s,39,(12,12)))
        self.assertIsNone(m.placement([between],s,39,(24,24)))
        self.assertIsNotNone(m.placement([between],s,39,(12,12)))
        # Only the high register can reach either of these disjoint demands.
        self.assertIsNone(m.placement([above,(above[0]+8192,above[1]+8192)],
                                     [(above[1],above[0]+8192)],39,(12,12)))

    def test_small_space_byte_oracle(self):
        count = 0
        for shift, a, b in product(range(5), range(32), range(32)):
            actual = m.decode(a,b,5,shift)
            expected = [x for x in range(32) if a//2**shift <= x//2**shift <= b//2**shift]
            self.assertEqual(list(range(*actual)) if actual else [], expected)
            count += 1
        print("Geometry cases:", count)

    def test_end_and_width(self):
        self.assertEqual(m.decode(0,0,32,12), (0,4096))
        self.assertEqual(m.decode(0,(1<<39)-1,39,20), (0,1<<39))
        self.assertEqual(m.decode(0,0,39,12), (0,4096))  # high may cover low
        self.assertEqual(m.decode(1,(1<<64)-1,64,0), (1,1<<64))
        for args in [(0,1<<32,32,12),(-1,0,39,12),(0,0,39,None),(0,0,39,39)]:
            with self.assertRaises(ValueError):
                m.decode(*args)

    def test_intervals(self):
        self.assertTrue(m.covers(((4,7),(1,4)), (2,7)))
        self.assertFalse(m.covers(((1,3),(4,7)), (2,7)))
        self.assertFalse(m.covers(((0,2),(4,8)), (2,4)))

    def test_pmr_truth_table(self):
        for strong,tes,inside,prs in product((False,True),repeat=4):
            for kind in ("remapped","pass_through","translated","p2p","irq",
                         "internal_walk","cxl_cache","unknown"):
                actual = m.pmr_blocks(strong,tes,kind,inside,prs)
                expected = False
                if inside and prs:
                    if kind in ("translated","pass_through"):
                        expected = True
                    if kind == "remapped":
                        expected = strong or not tes
                self.assertEqual(actual,expected)


class Transition(unittest.TestCase):
    def setUp(self):
        self.t = m.example()
        self.names = {"u0","u1"}

    def deny(self, t, reason, phase=None):
        verdict, where, why = m.evaluate(t,self.names,"sim")
        self.assertEqual(why,reason)
        if phase is not None:
            self.assertEqual(where,phase)
        self.assertEqual(verdict,"STOP" if where=="load" else "QUARANTINE")

    def test_conditional_success(self):
        for dormant,n in product((False,True),(2,4)):
            names = tuple("u"+str(i) for i in range(n))
            self.assertEqual(m.evaluate(m.example(names,dormant),set(names),"sim"),
                             ("MODEL_ONLY","reuse","conditional"))
        t = self.t
        for j in range(2):
            t = change_unit(t,j,epm=False,prs=False,alternative=True)
        self.assertEqual(m.evaluate(t,self.names,"sim")[0],"MODEL_ONLY")

    def test_every_missing_obligation(self):
        count = 0
        for i,(phase,f) in enumerate(self.t):
            for fact in sorted(f.facts):
                self.deny(alter(self.t,i,facts=f.facts-{fact}),fact,phase)
                count += 1
        print("Single missing interval obligations:",count)

    def test_history_and_order(self):
        for i,(phase,f) in enumerate(self.t):
            self.deny(self.t[:i],"order",phase)
            self.deny(alter(self.t,i,epoch="stale"),"epoch",phase)
            self.deny(alter(self.t,i,units=f.units[:1]),"unit_set",phase)
        self.deny(self.t+[self.t[-1]],"extra")
        self.deny(alter(self.t,2,sensitive=((0x1000,0x2000),)),"map_changed")
        # Final sample identical, one earlier gap.
        u = self.t[2][1].units
        self.deny(alter(self.t,2,units=(replace(u[0],prs=False),u[1])),"fence_changed")
        self.deny(alter(self.t,3,rtps=False),"root_state")
        self.deny(alter(self.t,5,graph_complete=False),"bypass")
        self.deny(alter(self.t,6,paths=self.t[6][1].paths|{("peer","protected")}),"bypass")

    def test_geometry_and_peers(self):
        for changes,reason in [
            (dict(epm=False),"pending"),(dict(prs=None),"unknown"),
            (dict(epm=False,prs=False),"hole"),(dict(high=(0,0,12)),"hole"),
            (dict(low=(0x2000,0x2000,12)),"hole"),
            (dict(low=(0x1000,0x3000,12)),"inconsistent"),
            (dict(low=(0,0x7000,12)),"pmr_collision"),
            (dict(low=(0x80000000,0x80000000,12)),"pmr_collision"),
            (dict(high=(0,1<<39,12)),"geometry"),(dict(tes=True),"translation_sequence")]:
            self.deny(change_unit(self.t,1,**changes),reason)
        self.deny(change_unit(self.t,1,high=(0xfffff000,0x100002000,12)),
                  "crossing_unproven")
        self.deny(alter(self.t,0,sensitive=((0x7000,0x8000),)),"sensitive_collision")
        self.deny(change_unit(self.t,tables_deny=False),"unsafe_tables","prepare")

    def test_late_access_and_rights(self):
        self.deny(alter(self.t,4,completed=0),"completion")  # inherited RTPS still 1
        self.deny(alter(self.t,5,completed=1),"completion")
        self.deny(alter(self.t,7,completed=2),"completion")
        for i in (1,2,3,4,7):
            for event in ("posted","read","ats","irq","disk","peer"):
                self.deny(alter(self.t,i,pending=frozenset({event})),"outstanding")
        for i in range(len(self.t)):
            for grant in (("disk","tx","read"),("nic","vector","other"),
                          ("nic","tx","write"),("nic","monitor","write")):
                self.deny(alter(self.t,i,grants=self.t[i][1].grants|{grant}),"rights")
        self.deny(alter(self.t,4,grants=m.GRANT),"rights")
        self.deny(alter(self.t,7,grants=m.GRANT),"rights")

    def test_topology_change_and_failure(self):
        f = self.t[6][1]
        self.deny(alter(self.t,6,paths=f.paths|{("isolated","other")}),"map_changed")
        for fact in ("fault_survival","no_internal_writes","neighbors_preserved"):
            self.deny(alter(self.t,6,facts=f.facts-{fact}),fact,"withdraw")
        self.deny(alter(self.t,7,completed=3,requested=2),"completion","reuse")

    def test_negative_controls_against_shortcuts(self):
        # Deliberately insufficient acceptance rules. Each admits its mutant.
        cases = [
            (alter(self.t,4,completed=0), lambda t: t[4][1].rtps),
            (alter(self.t,7,pending={"irq"}), lambda t: "posted" not in t[7][1].pending),
            (alter(self.t,1,facts=self.t[1][1].facts-{"no_competing_writer"}),
             lambda t: not t[1][1].units[0].tes),
            (alter(self.t,0,facts=self.t[0][1].facts-{"continuous_history"}),
             lambda t: t[-1][1].units[0].prs),
        ]
        for trace, shortcut in cases:
            self.assertTrue(shortcut(trace))
            self.assertNotEqual(m.evaluate(trace,self.names,"sim")[0],"MODEL_ONLY")

    def test_all_frame_barrier_histories(self):
        # Independent oracle: only a continuous single epoch is eligible.
        count = accepted = 0
        for history in product((False,True), repeat=len(self.t)):
            t = self.t
            for i,ok in enumerate(history):
                if not ok:
                    t = alter(t,i,facts=t[i][1].facts-{"continuous_history"})
            passed = m.evaluate(t,self.names,"sim")[0]=="MODEL_ONLY"
            self.assertEqual(passed,all(history))
            accepted += passed
            count += 1
        print("Continuity traces:",count,"eligible in model:",accepted)


class Routes(unittest.TestCase):
    def test_cut_oracle(self):
        # All 3-node directed graphs, each edge absent, open or cut.
        arcs = [(a,b) for a in "abc" for b in "abc" if a != b]
        count = 0
        for states in product(range(3), repeat=len(arcs)):
            edges = {e for e,s in zip(arcs,states) if s}
            cuts = {e for e,s in zip(arcs,states) if s == 2}
            live = edges - cuts
            oracle = ("a","c") in live or {("a","b"),("b","c")} <= live
            path = m.bypass(edges,{"a"},{"c"},cuts,True)
            self.assertEqual(bool(path),oracle)
            if path:
                self.assertEqual((path[0],path[-1]),("a","c"))
                self.assertTrue(set(zip(path,path[1:])) <= live)
            count += 1
        print("Directed cut cases:",count)

    def test_direct_paths_and_aliases(self):
        # Deliberately possible paths, not observed wiring on either PC.
        edges = {("gpu","bridge"),("bridge","nic"),("gpu","alias"),
                 ("alias","ram"),("bridge","gpu"),("gpu","iommu"),("iommu","ram")}
        cuts = {("iommu","ram")}
        def path(guard,complete=True):
            return m.bypass(edges,{"gpu"},{"nic","ram"},guard,complete)
        self.assertTrue(path(cuts))
        cuts.add(("alias","ram"))
        self.assertEqual(path(cuts),("gpu","bridge","nic"))
        cuts.add(("bridge","nic"))
        self.assertEqual(path(cuts),())
        self.assertEqual(path(cuts,False),("unknown",))
        self.assertTrue(m.bypass(edges,{"nic"},{"gpu"},set(),False))

    def test_acs_mask_unreachable(self):
        cap = 0x000f
        for ctl in range(1<<16):
            self.assertNotEqual(cap & ctl & 0x001d,0x001d)

    def test_published_samples(self):
        preuves.check()


if __name__ == "__main__":
    unittest.main(verbosity=2)
