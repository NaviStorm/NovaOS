"""Conserve la dernière référence commune pour distinguer ajouts et suppressions."""

import html
import json
import subprocess

GITHUB = "https://github.com/NaviStorm/NovaOS.git"
CODEBERG = "ssh://git@codeberg.org/hirtrey/NovaOS.git"
ISSUE = "repos/NaviStorm/NovaOS/issues/1"
MARKER = "\n\n```json\n"


def run(*args, data=None):
    return subprocess.run(args, input=data, text=True, capture_output=True, check=True).stdout


def refs(remote):
    rows = run("git", "ls-remote", "--refs", remote, "refs/heads/*", "refs/tags/*")
    return dict(row.split()[::-1] for row in rows.splitlines())


def ancestor(first, second):
    result = subprocess.run(["git", "merge-base", "--is-ancestor", first, second])
    if result.returncode > 1:
        raise RuntimeError("Historique commun indisponible")
    return result.returncode == 0


def reconcile(ref, github, codeberg, previous):
    if github == codeberg:
        return github, None
    if previous and (not github or not codeberg):
        return previous, "Suppression unilatérale à confirmer"
    if github and codeberg and ref.startswith("refs/tags/"):
        return previous, "Tag modifié à arbitrer"

    for remote, oid in ((GITHUB, github), (CODEBERG, codeberg)):
        if oid:
            run("git", "fetch", "--no-tags", remote, ref)
            if run("git", "rev-parse", "FETCH_HEAD").strip() != oid:
                raise RuntimeError("Référence modifiée pendant la lecture")

    if not codeberg or (github and ancestor(codeberg, github)):
        destination, target, expected = CODEBERG, github, codeberg
    elif not github or ancestor(github, codeberg):
        destination, target, expected = GITHUB, codeberg, github
    else:
        return previous, "Historiques divergents"

    if previous and expected != previous and not ancestor(previous, expected):
        return previous, "Historique réécrit à arbitrer"
    if destination == GITHUB and ref == "refs/heads/main":
        if run("git", "diff", "--name-only", expected, target, "--",
               ".github/workflows", ".github/transition_sync.py"):
            return previous, "Modification de l’automatisation à valider sur GitHub"

    # Le bail impose la valeur observée, y compris l'absence pour une création.
    run("git", "push", f"--force-with-lease={ref}:{expected or ''}",
        destination, f"{target}:{ref}")
    return target, None


def api(method, endpoint, body):
    run("gh", "api", "-X", method, endpoint, "--input", "-",
        data=json.dumps({"body": body}))


def main():
    body = json.loads(run("gh", "api", ISSUE))["body"]
    intro, encoded = body.replace("\r\n", "\n").split(MARKER, 1)
    state = json.loads(encoded.removesuffix("\n```"))
    previous = state["refs"]
    left, right = refs(GITHUB), refs(CODEBERG)
    common, alerts = {}, {}
    for ref in sorted(left.keys() | right.keys() | previous.keys()):
        a, b, old = left.get(ref), right.get(ref), previous.get(ref)
        try:
            agreed, problem = reconcile(ref, a, b, old)
        except (subprocess.CalledProcessError, RuntimeError) as error:
            print(f"{ref}: {getattr(error, 'stderr', '') or error}", flush=True)
            agreed, problem = old, "Échec de réplication, nouvel essai au prochain passage"
        if agreed:
            common[ref] = agreed
        if problem:
            alerts[ref] = [problem, a, b]

    for ref, alert in alerts.items():
        if state["alerts"].get(ref) != alert:
            reason, a, b = alert
            api("POST", ISSUE + "/comments", f"@NaviStorm — {reason}.\n\n"
                f"<pre>{html.escape(ref)}</pre>\nGitHub : `{a or 'absente'}`\n"
                f"Codeberg : `{b or 'absente'}`")
    updated = {"refs": common, "alerts": alerts}
    if updated != state:
        api("PATCH", ISSUE, intro + MARKER + json.dumps(updated, sort_keys=True, indent=1) + "\n```")
    print(f"{len(common)} références suivies ; {len(alerts)} alertes.")


if __name__ == "__main__":
    main()
