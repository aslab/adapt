#!/usr/bin/env python3
"""Generate the text-heavy renders of the generic A3Sys views from the SysML model.

Written for model/a3sys/views. Reads the textual SysML v2 files of model/a3sys (no SysML
tool needed: the parsing is limited to the regular forms used in the model) and writes:

  D02_requirements.puml   requirements tree: packages, identifiers and derivations
  D12_interfaces.puml     messages, ports and interfaces
  T01_requirements.md     requirements table
  T02_traceability.md     satisfaction and verification of every requirement
  T03_grant_coverage.md   grant agreement provisions -> stakeholder needs -> requirements
  T04_deployments.md      deployment ceilings, modes and fault injection

Run it again after changing the model, then render the .puml files with PlantUML:

  python3 generate.py && plantuml -tsvg D*.puml && plantuml -tpng D*.puml
"""
from __future__ import annotations

import re
from collections import OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent


def read(name: str) -> str:
    return (MODEL / name).read_text(encoding="utf-8")


def block(text: str, start: int) -> tuple[str, int]:
    """Body of the brace block opening at or after start (outermost braces excluded)."""
    i = text.index("{", start)
    depth, j = 0, i
    in_comment = False
    while j < len(text):
        if in_comment:
            if text.startswith("*/", j):
                in_comment = False
                j += 2
                continue
        elif text.startswith("/*", j):
            in_comment = True
            j += 2
            continue
        elif text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j], j + 1
        j += 1
    raise ValueError("unbalanced braces")


def doc_of(body: str) -> str:
    """First doc comment of a body, as one line."""
    m = re.search(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    if not m:
        return ""
    lines = [re.sub(r"^\s*\*\s?", "", ln).strip() for ln in m.group(1).splitlines()]
    return " ".join(ln for ln in lines if ln)


def strip_comments(body: str) -> str:
    return re.sub(r"/\*.*?\*/", "", body, flags=re.S)


def packages_at(text: str) -> list[tuple[int, int, str]]:
    """(start, end, name) of every package block."""
    spans = []
    for m in re.finditer(r"^\s*package\s+(\w+)\s*\{", text, re.M):
        _, end = block(text, m.start())
        spans.append((m.start(), end, m.group(1)))
    return spans


def innermost(spans, pos: int) -> str:
    best = None
    for s, e, n in spans:
        if s <= pos < e and (best is None or s > best[0]):
            best = (s, n)
    return best[1] if best else ""


# --------------------------------------------------------------------------------------- #
# Requirements                                                                            #
# --------------------------------------------------------------------------------------- #

PACKAGE_TITLES = OrderedDict([
    ("GrantAgreement", "Grant agreement provisions (GA)"),
    ("StakeholderNeeds", "Stakeholder needs (SN)"),
    ("Constraints", "Constraints (CO)"),
    ("Policies", "Operational policies (P)"),
    ("Assumptions", "Assumptions (AS)"),
    ("SelfAwarenessRequirements", "Self-awareness (SA)"),
    ("AnticipationRequirements", "Anticipation (AN)"),
    ("AdaptationRequirements", "Adaptation (AD)"),
    ("AuthorityRequirements", "Authority (AU)"),
    ("ConsoleRequirements", "Console (CN)"),
    ("DeploymentRequirements", "Deployment (DP)"),
    ("InterfaceRequirements", "Interfaces (IF)"),
    ("PerformanceRequirements", "Performance (PF)"),
    ("VerificationRequirements", "Verification (VV)"),
])


def requirements():
    text = read("A3SysRequirements.sysml")
    spans = packages_at(text)
    reqs = OrderedDict()
    for m in re.finditer(r"requirement\s+<'([^']+)'>\s+(\w+)\s*:\s*(\w+)\s*(\{|;)", text):
        rid, name, kind = m.group(1), m.group(2), m.group(3)
        body = block(text, m.start())[0] if m.group(4) == "{" else ""
        reqs[rid] = {
            "id": rid, "name": name, "kind": kind, "package": innermost(spans, m.start()),
            "doc": doc_of(body),
            "frames": re.findall(r"\bframe\s+(\w+)\s*;", strip_comments(body)),
        }
    derivations = []
    for m in re.finditer(r"#derivation\s+connection\s*\{", text):
        body = block(text, m.start())[0]
        orig = re.search(r"#original\s*::>\s*(?:\w+::)*'([^']+)'", body).group(1)
        derived = re.findall(r"#derive\s*::>\s*(?:\w+::)*'([^']+)'", body)
        derivations.append((orig, derived))
    return reqs, derivations


def satisfactions():
    text = strip_comments(read("A3SysTraceability.sysml"))
    sat = defaultdict(list)
    for m in re.finditer(r"satisfy\s+(?:\w+::)*'([^']+)'\s+by\s+([\w.]+)\s*;", text):
        sat[m.group(1)].append(m.group(2))
    return sat


def verifications():
    text = read("A3SysVerification.sysml")
    defs = OrderedDict()
    for m in re.finditer(r"verification\s+def\s+(\w+)\s*\{", text):
        body = block(text, m.start())[0]
        defs[m.group(1)] = {
            "doc": doc_of(body),
            "verifies": re.findall(r"verify\s+(?:\w+::)*'([^']+)'", strip_comments(body)),
        }
    usages = {}
    for m in re.finditer(r"verification\s+(\w+)\s*:\s*(\w+)\s*\{\s*subject\s+[^=]*=\s*([\w.]+)", text):
        usages[m.group(2)] = (m.group(1), m.group(3))
    ver = defaultdict(list)
    for name, d in defs.items():
        for rid in d["verifies"]:
            ver[rid].append(name)
    return defs, usages, ver


def md_escape(s: str) -> str:
    return s.replace("|", "\\|")


HEADER = ("<!-- Generated by generate.py from the SysML model in model/a3sys. "
          "Do not edit: change the model and run the script again. -->\n\n")


def write_t01(reqs):
    out = [HEADER, "# T01 Requirements Table\n\n",
           "View `T01 Requirements Table` (RequirementsTableView, asElementTable) of "
           "[`../A3SysViews.sysml`](../A3SysViews.sysml): every requirement of "
           "[`../A3SysRequirements.sysml`](../A3SysRequirements.sysml), with its kind and the concerns it frames.\n\n"]
    by_pkg = defaultdict(list)
    for r in reqs.values():
        by_pkg[r["package"]].append(r)
    for pkg, title in PACKAGE_TITLES.items():
        rows = by_pkg.get(pkg, [])
        if not rows:
            continue
        out.append(f"## {title}\n\n| Id | Name | Kind | Text | Concerns |\n|---|---|---|---|---|\n")
        for r in rows:
            out.append(f"| {r['id']} | `{r['name']}` | {r['kind']} | {md_escape(r['doc'])} | "
                       f"{', '.join(r['frames'])} |\n")
        out.append("\n")
    (HERE / "T01_requirements.md").write_text("".join(out), encoding="utf-8")


def write_t02(reqs, sat, defs, usages, ver):
    out = [HEADER, "# T02 Requirement Satisfaction and Verification\n\n",
           "View `T02 Requirement Satisfaction and Verification` (TraceabilityView, asElementTable): "
           "the `satisfy` relations of [`../A3SysTraceability.sysml`](../A3SysTraceability.sysml) and the "
           "`verify` objectives of [`../A3SysVerification.sysml`](../A3SysVerification.sysml). "
           "Grant agreement provisions are covered through their derived needs (T03); assumptions are validated, "
           "not satisfied.\n\n",
           "## Verification cases\n\n| Verification | Usage | Subject | Requirements | Purpose |\n|---|---|---|---|---|\n"]
    for name, d in defs.items():
        use, subj = usages.get(name, ("", ""))
        out.append(f"| `{name}` | `{use}` | `{subj}` | {len(d['verifies'])} | {md_escape(d['doc'])} |\n")
    out.append("\n## Requirements\n\n| Id | Name | Satisfied by | Verified by |\n|---|---|---|---|\n")
    unsatisfied, unverified = [], []
    for r in reqs.values():
        if r["package"] in ("GrantAgreement", "Assumptions"):
            continue
        s = "<br>".join(f"`{x}`" for x in sat.get(r["id"], [])) or "–"
        v = "<br>".join(f"`{x}`" for x in ver.get(r["id"], [])) or "–"
        if r["id"] not in sat:
            unsatisfied.append(r["id"])
        if r["id"] not in ver and r["package"] != "StakeholderNeeds":
            unverified.append(r["id"])
        out.append(f"| {r['id']} | `{r['name']}` | {s} | {v} |\n")
    out.append("\nStakeholder needs are verified through the system requirements derived from them (T03).\n\n"
               f"Requirements without a satisfaction: {', '.join(unsatisfied) or 'none'}.\n\n"
               f"System requirements, constraints and policies without a verification: "
               f"{', '.join(unverified) or 'none'}.\n")
    (HERE / "T02_traceability.md").write_text("".join(out), encoding="utf-8")


def write_t03(reqs, derivations):
    out = [HEADER, "# T03 Grant Agreement Coverage\n\n",
           "View `T03 Grant Agreement Coverage (OpsCon Appendix D)` (GrantCoverageView, asElementTable): "
           "the derivation connections of `A3SysRequirements::Derivations`, from each grant agreement provision "
           "to the stakeholder needs and from each need to the system requirements.\n\n",
           "## Grant agreement provisions to stakeholder needs\n\n| Provision | Text | Stakeholder needs |\n|---|---|---|\n"]
    ga = [(o, d) for o, d in derivations if o.startswith("GA-")]
    sn = [(o, d) for o, d in derivations if not o.startswith("GA-")]
    covered = {o for o, _ in ga}
    for rid, r in reqs.items():
        if r["package"] != "GrantAgreement":
            continue
        derived = sorted({x for o, d in ga if o == rid for x in d}, key=_idkey)
        out.append(f"| {rid} `{r['name']}` | {md_escape(r['doc'])} | {', '.join(derived) or '–'} |\n")
    out.append("\n## Stakeholder needs to system requirements\n\n| Need | Name | System requirements |\n|---|---|---|\n")
    for rid, r in reqs.items():
        if r["package"] != "StakeholderNeeds":
            continue
        derived = sorted({x for o, d in sn if o == rid for x in d}, key=_idkey)
        out.append(f"| {rid} | `{r['name']}` | {', '.join(derived) or '–'} |\n")
    missing = [rid for rid, r in reqs.items() if r["package"] == "GrantAgreement" and rid not in covered]
    out.append(f"\nProvisions without a derived need: {', '.join(missing) if missing else 'none'}.\n")
    (HERE / "T03_grant_coverage.md").write_text("".join(out), encoding="utf-8")


def _idkey(rid: str):
    m = re.match(r"([A-Z]+)-(\d+)", rid)
    return (m.group(1), int(m.group(2))) if m else (rid, 0)


def write_d02(reqs, derivations):
    """Requirements tree: one class per requirement package, derivations between packages."""
    by_pkg = defaultdict(list)
    for r in reqs.values():
        by_pkg[r["package"]].append(r)
    alias = {p: f"p{i}" for i, p in enumerate(PACKAGE_TITLES)}
    out = ["@startuml D02_requirements\n", "' Generated by generate.py from model/a3sys/A3SysRequirements.sysml\n",
           "!include _style.iuml\nhide empty members\nskinparam linetype ortho\n",
           "title D02 Requirements Tree  (A3SysRequirements, %d requirements)\n\n" % len(reqs)]
    for pkg, title in PACKAGE_TITLES.items():
        rows = by_pkg.get(pkg, [])
        out.append(f'class "{title}\\n{pkg}, {len(rows)}" as {alias[pkg]} {{\n')
        for r in rows:
            out.append(f"  {r['id']} {r['name']}\n")
        out.append("}\n")
    # derivations aggregated by package
    count = defaultdict(int)
    for o, ds in derivations:
        for d in ds:
            count[(reqs[o]["package"], reqs[d]["package"])] += 1
    out.append("\n")
    for (a, b), n in sorted(count.items(), key=lambda kv: list(PACKAGE_TITLES).index(kv[0][1])):
        out.append(f"{alias[a]} --> {alias[b]} : {n}\n")
    # layout: GA, SN in the middle row, the system requirements below, the rest above
    keys = list(PACKAGE_TITLES)
    top = ["GrantAgreement", "Constraints", "Policies", "Assumptions"]
    row1 = ["SelfAwarenessRequirements", "AnticipationRequirements", "AdaptationRequirements",
            "AuthorityRequirements", "ConsoleRequirements"]
    row2 = ["DeploymentRequirements", "InterfaceRequirements", "PerformanceRequirements",
            "VerificationRequirements"]
    for row in (top, row1, row2):
        for a, b in zip(row, row[1:]):
            out.append(f"{alias[a]} -[hidden]right- {alias[b]}\n")
    out.append(f"{alias['GrantAgreement']} -[hidden]down- {alias['StakeholderNeeds']}\n")
    out.append(f"{alias['StakeholderNeeds']} -[hidden]down- {alias[row1[0]]}\n")
    out.append(f"{alias[row1[0]]} -[hidden]down- {alias[row2[0]]}\n")
    assert set(top + row1 + row2 + ['StakeholderNeeds']) == set(keys)
    out.append("legend bottom left\n  Arrows: derivation connections of A3SysRequirements::Derivations, "
               "counted by package\n  (grant agreement provision to stakeholder need, need to system requirement).\n"
               "  Constraints, policies and assumptions come from the OpsCon and frame the concerns directly.\nendlegend\n")
    out.append("@enduml\n")
    (HERE / "D02_requirements.puml").write_text("".join(out), encoding="utf-8")


# --------------------------------------------------------------------------------------- #
# Messages, ports and interfaces (D12)                                                    #
# --------------------------------------------------------------------------------------- #

def write_d12():
    text = read("A3SysArchitecture.sysml")
    pkg_body = {}
    for name in ("Messages", "Ports", "Interfaces"):
        m = re.search(rf"^\s*package\s+{name}\s*\{{", text, re.M)
        pkg_body[name] = block(text, m.start())[0]

    msgs = pkg_body["Messages"]
    # sections by "/* Title ---" comments
    sections = [(m.start(), m.group(1).strip()) for m in re.finditer(r"/\*\s*([A-Za-z0-9 ]+?)\s*-{5,}\s*\*/", msgs)]

    def section_of(pos):
        cur = "Enumerations"
        for s, t in sections:
            if s <= pos:
                cur = t
        return cur

    groups = OrderedDict()
    for m in re.finditer(r"enum\s+def\s+(\w+)\s*\{", msgs):
        body = strip_comments(block(msgs, m.start())[0])
        lits = re.findall(r"^\s*(\w+)\s*(?:\{|;)", body, re.M)
        lits = [x for x in lits if x not in ("doc",)]
        groups.setdefault("Enumerations", []).append(f"{m.group(1)}: {', '.join(lits)}")
    for m in re.finditer(r"(?:abstract\s+)?item\s+def\s+(\w+)(\s*:>\s*\w+)?\s*(\{|;)", msgs):
        name = m.group(1)
        sec = section_of(m.start()) if name != "A3SysOutput" else "A3Sys outputs"
        attrs = []
        if m.group(3) == "{":
            body = strip_comments(block(msgs, m.start())[0])
            attrs = re.findall(r"(?:attribute|item)\s+(\w+)\s*:", body)
        line = name + (f": {', '.join(attrs)}" if attrs else "")
        if m.group(2):
            line += "  specialises " + m.group(2).split(":>")[1].strip() if sec != "A3Sys outputs" else ""
        groups.setdefault(sec, []).append(line)

    ports = []
    pbody = pkg_body["Ports"]
    for m in re.finditer(r"port\s+def\s+(\w+)\s*\{", pbody):
        body = strip_comments(block(pbody, m.start())[0])
        feats = re.findall(r"\b(in|out|inout)\s+item\s+\w+\s*:\s*(\w+)", body)
        items = [f"{d} {t}" for d, t in feats]
        chunks = [", ".join(items[i:i + 3]) for i in range(0, len(items), 3)] or [""]
        ports.append(f"{m.group(1)}: {chunks[0]}")
        ports.extend(f"    {c}" for c in chunks[1:])

    ifaces = []
    ibody = pkg_body["Interfaces"]
    for m in re.finditer(r"interface\s+def\s+(\w+)\s*\{", ibody):
        body = strip_comments(block(ibody, m.start())[0])
        ends = re.findall(r"end\s+(\w+)\s*:\s*(~?\w+)", body)
        flows = re.findall(r"flow\s+of\s+(\w+)", body)
        line = f"{m.group(1)}: " + " to ".join(f"{n} {t}" for n, t in ends)
        if flows:
            line += "; flows " + ", ".join(flows)
        ifaces.append(line)

    def cls(title, alias, lines):
        safe = [ln.replace("(", "[").replace(")", "]").lstrip("-+") for ln in lines]
        return f'class "{title}" as {alias} {{\n' + "".join(f"  {ln}\n" for ln in safe) + "}\n"

    out = ["@startuml D12_interfaces\n", "' Generated by generate.py from model/a3sys/A3SysArchitecture.sysml\n",
           "!include _style.iuml\nhide empty members\n",
           "title D12 Ports, Interfaces and Messages  (A3SysArchitecture::Messages, Ports, Interfaces)\n\n"]
    aliases = []
    for i, (sec, lines) in enumerate(groups.items()):
        a = f"m{i}"
        aliases.append(a)
        title = {"Enumerations": "Messages: enumerations",
                 "A3Sys outputs": "Messages: A3Sys outputs\\nall specialise A3SysOutput, stamped with the level"}.get(
            sec, f"Messages: {sec if sec[1:2].isupper() else sec[0].lower() + sec[1:]}")
        out.append(cls(title, a, lines))
    out.append(cls("Ports\\nconjugated ~ on the receiving side", "ports", ports))
    out.append(cls("Interfaces", "ifs", ifaces))
    # layout: messages in a row, ports and interfaces below
    for a, b in zip(aliases, aliases[1:]):
        out.append(f"{a} -[hidden]right- {b}\n")
    out.append(f"{aliases[0]} -[hidden]down- ports\nports -[hidden]right- ifs\n")
    out.append("@enduml\n")
    (HERE / "D12_interfaces.puml").write_text("".join(out), encoding="utf-8")


# --------------------------------------------------------------------------------------- #
# Deployments (T04)                                                                       #
# --------------------------------------------------------------------------------------- #

def write_t04():
    text = read("A3SysArchitecture.sysml")
    usage = dict((d, u) for u, d in re.findall(r"^\s*part\s+(a3sys\w*)\s*:\s*(\w+)\s*;", text, re.M))
    rows = []
    for d in ("A3SysMLaptop", "A3SysSilBench", "A3SysSilHybridBench", "HilIronbirdBench", "A1Operation"):
        m = re.search(rf"part\s+def\s+{d}\s*\{{", text)
        body = block(text, m.start())[0]
        cm = re.search(r"item\s+config\s*:\s*DeploymentConfiguration\s*\{", body)
        cfg = dict(re.findall(r"attribute\s*:>>\s*(\w+)\s*=\s*([\w:]+)\s*;", block(body, cm.start())[0]))
        cfg = {k: v.split("::")[-1] for k, v in cfg.items()}
        rows.append((d, usage.get(d, ""), cfg, doc_of(body)))
    out = [HEADER, "# T04 Deployment Ceilings, Modes and Fault Injection\n\n",
           "View `T04 Deployment Ceilings, Modes and Fault Injection (OpsCon Table 9)` (DeploymentTableView, "
           "asElementTable): the `config : DeploymentConfiguration` of each deployment in "
           "`A3SysArchitecture::Deployments`.\n\n",
           "| Deployment | Usage | Kind | Ceiling | Console-loss level | Highest mode | Fault injection |\n",
           "|---|---|---|---|---|---|---|\n"]
    for d, u, c, _ in rows:
        out.append(f"| `{d}` | `{u}` | {c.get('deployment', '')} | {c.get('ceiling', '')} | "
                   f"{c.get('consoleLossLevel', '')} | {c.get('maxMode', '')} | "
                   f"{'yes' if c.get('faultInjectionEnabled') == 'true' else 'no'} |\n")
    out.append("\n| Deployment | Description |\n|---|---|\n")
    for d, _, _, doc in rows:
        out.append(f"| `{d}` | {md_escape(doc)} |\n")
    out.append("\nConstraints of `DeploymentConfiguration`: the console-loss level is within the ceiling "
               "(`consoleLossWithinCeiling`); no fault injection on the system of interest (`noFaultInjectionOnSoi`).\n")
    (HERE / "T04_deployments.md").write_text("".join(out), encoding="utf-8")


def main():
    reqs, derivations = requirements()
    sat = satisfactions()
    defs, usages, ver = verifications()
    write_t01(reqs)
    write_t02(reqs, sat, defs, usages, ver)
    write_t03(reqs, derivations)
    write_t04()
    write_d02(reqs, derivations)
    write_d12()
    print(f"{len(reqs)} requirements, {len(derivations)} derivations, {sum(map(len, sat.values()))} satisfy, "
          f"{len(defs)} verification cases")


if __name__ == "__main__":
    main()
