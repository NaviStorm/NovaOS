"""Cross-check the complete pairwise conflict matrix of the stated finite namespace alphabet."""
from itertools import combinations_with_replacement
from namespace import INITIAL, Job, Op, collision, evaluate, footprint, overlay
from serial_oracle import BASE, abstract_claims, intersects, serial_run
from explore import require


def matrix():
    alphabet = []
    for name in ("a", "old-a", "alias-a", "delegated-a", "b", "leaf"):
        for kind in ("read", "meta", "write", "set-meta", "file-s", "file-x"):
            alphabet.append(Op(kind, name, value=4))
    for directory in ("root", "d", "e", "sub"):
        for kind in ("dir-s", "dir-x", "tree", "tree-x", "list"):
            alphabet.append(Op(kind, directory))
        for name in ("a", "new"):
            for kind in ("lookup", "create"):
                alphabet.append(Op(kind, directory, name))
    move_file = Op("move", "old-a", "new-a", "e")
    move_subtree = Op("move", "sub", "moved", "e")
    alphabet += [move_file, move_subtree, Op("move", "leaf", "new", "d"), Op("move", "d", "nested", "e")]
    transforms = {"initial": (), "moved-subtree": (move_subtree,),
                  "created-name": (Op("create", "d", "new", value=2),),
                  "moved-file-and-subtree": (move_file, move_subtree)}
    summary = {}
    for name, prefix in transforms.items():
        image = INITIAL
        for op in prefix:
            _, change = evaluate(image, op, ())
            image = overlay(image, (change,))
        spec, _ = serial_run(BASE, Job(prefix))
        require(image == spec, "namespace-fixture-disagreement")
        concrete = [footprint(image, (op,)) for op in alphabet]
        reference = [abstract_claims(spec, (op,)) for op in alphabet]
        compatible = blocked = 0
        for i, j in combinations_with_replacement(range(len(alphabet)), 2):
            truth = intersects(reference[i], reference[j])
            require(collision(concrete[i], concrete[j]) == truth ==
                    collision(concrete[j], concrete[i]) == intersects(reference[j], reference[i]),
                    "namespace-conflict-matrix", str((name, alphabet[i], alphabet[j])))
            if truth:
                blocked += 1
            else:
                compatible += 1
        require(compatible > 0 and blocked > 0, "vacuous-namespace-matrix")
        summary[name] = dict(facets=len(alphabet), compatible_pairs=compatible,
                             conflicting_pairs=blocked, pairs=compatible + blocked)
    return summary
