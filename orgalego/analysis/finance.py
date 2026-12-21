import collections

from orgalego.core.modeling.graph import OrgGraph


def _people_of_team(graph: OrgGraph, team_id) -> list:

    seen = set()
    found = []
    q = collections.deque([team_id])
    while q:
        u = q.popleft()
        for v, _cost in graph.neighbors(u):
            if v in seen:
                continue
            seen.add(v)
            if graph.nodes[v].node_type == "person":
                found.append(v)
                q.append(v)
    return found


def payroll_by_unit(graph: OrgGraph) -> dict[str, float]:
    totals: dict[str, float] = collections.defaultdict(float)

    for n in graph.nodes.values():
        if n.node_type == "person":
            totals[n.unit_axis] += n.financial_flow
    return {k: round(v, 2) for k, v in totals.items()}


def payroll_by_team(graph: OrgGraph) -> dict[str, float]:
    out: dict[str, float] = {}
    for nid, n in graph.nodes.items():
        if n.node_type == "team":
            people = _people_of_team(graph, nid)
            out[n.label] = round(sum(graph.nodes[p].financial_flow for p in people), 2)
    return out


def financial_flow_vs_workload(graph: OrgGraph) -> list[dict]:

    rows = []
    for nid, n in graph.nodes.items():
        if n.node_type != "person":
            continue
        load = n.workload
        ratio = round(n.financial_flow / load, 2) if load else None
        rows.append(
            {
                "id": nid,
                "label": n.label,
                "role": n.role_family,
                "financial_flow": n.financial_flow,
                "workload": load,
                "ratio": ratio,
            }
        )
    return rows


def run_finance_report(graph: OrgGraph, do_print: bool = True) -> dict:

    by_unit = payroll_by_unit(graph)
    by_team = payroll_by_team(graph)
    ratios = financial_flow_vs_workload(graph)
    total = round(sum(n.financial_flow for n in graph.nodes.values()), 2)
    income = round(
        sum(n.financial_flow for n in graph.nodes.values() if n.financial_flow > 0), 2
    )
    cost = round(
        sum(n.financial_flow for n in graph.nodes.values() if n.financial_flow < 0), 2
    )
    report = {
        "total": total,
        "income": income,
        "cost": cost,
        "by_unit": by_unit,
        "by_team": by_team,
        "flow_vs_workload": ratios,
    }

    if do_print:
        print("MONEY FLOW  | sign: negative = paid out, positive = income")
        print("=" * 60)
        print(f"  Income (positive flows): {income:>12,.0f}")
        print(f"  Cost (negative flows):  {cost:>12,.0f}")
        print(f"  NET balance:            {total:>12,.0f}")
        print()
        print("  Net balance per unit:")
        for k, v in sorted(by_unit.items(), key=lambda kv: kv[1]):
            print(f"    {k:24} {v:>12,.0f}")
        print()
        print("  Net balance per team:")
        for k, v in sorted(by_team.items(), key=lambda kv: kv[1]):
            print(f"    {k:40.40} {v:>12,.0f}")
        print()
        # Cost per unit of work: most expensive staff relative to workload.
        paid = [r for r in ratios if r["ratio"] is not None and r["financial_flow"] < 0]
        print("  Most expensive per unit of work (financial_flow / workload):")
        for r in sorted(paid, key=lambda r: r["ratio"])[:5]:
            print(
                f"    {r['label']:28.28} flow={r['financial_flow']:>7,.0f} "
                f"load={r['workload']:>5} ratio={r['ratio']:>9,.0f}"
            )
    return report
