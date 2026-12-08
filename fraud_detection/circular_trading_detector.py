"""Circular Trading Detector — detects cycles, exact paths, self-loops, and round-trip volumes."""
from typing import Any, Dict, List


class CircularTradingDetector:
    def detect(self, transactions: List[Any]) -> Dict[str, Any]:
        if not transactions:
            return {
                "available": False,
                "status": "not_provided",
                "cycles_detected": None,
                "path": None,
                "paths": [],
                "cycle_volume": 0.0,
                "self_loops": 0,
                "circular_trading_risk": None,
            }

        adj: Dict[str, List[str]] = {}
        edge_amounts: Dict[tuple, float] = {}
        self_loops = 0
        self_loop_volume = 0.0

        for tx in transactions:
            src = str(tx.get("from") or tx.get("sender") or "").strip()
            dst = str(tx.get("to") or tx.get("receiver") or "").strip()
            amt = float(tx.get("amount") or tx.get("taxable_value") or tx.get("value") or 0)
            if not src or not dst:
                continue
            if src == dst:
                self_loops += 1
                self_loop_volume += amt
                continue
            adj.setdefault(src, [])
            if dst not in adj[src]:
                adj[src].append(dst)
            edge_amounts[(src, dst)] = edge_amounts.get((src, dst), 0.0) + amt

        state: Dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
        path_stack: List[str] = []
        raw_cycles: List[List[str]] = []
        seen_signatures = set()

        def dfs(node: str) -> None:
            state[node] = 1
            path_stack.append(node)
            for nxt in adj.get(node, ()):
                st = state.get(nxt, 0)
                if st == 0:
                    dfs(nxt)
                elif st == 1 and nxt in path_stack:
                    idx = path_stack.index(nxt)
                    cyc = path_stack[idx:] + [nxt]
                    core = cyc[:-1]
                    # Canonicalize cycle signature up to rotation
                    min_idx = min(range(len(core)), key=lambda i: core[i])
                    sig = tuple(core[min_idx:] + core[:min_idx])
                    if sig not in seen_signatures:
                        seen_signatures.add(sig)
                        raw_cycles.append(cyc)
            path_stack.pop()
            state[node] = 2

        for n in list(adj.keys()):
            if state.get(n, 0) == 0:
                dfs(n)

        cycle_edges = set()
        for cyc in raw_cycles:
            for i in range(len(cyc) - 1):
                cycle_edges.add((cyc[i], cyc[i + 1]))

        cycle_volume = self_loop_volume + sum(edge_amounts.get(e, 0.0) for e in cycle_edges)
        formatted_paths = [" -> ".join(c) for c in raw_cycles[:5]]
        total_cycles = len(raw_cycles) + self_loops

        if total_cycles > 0:
            risk = "HIGH"
        else:
            risk = "LOW"

        return {
            "available": True,
            "status": "analyzed",
            "cycles_detected": total_cycles,
            "path": formatted_paths[0] if formatted_paths else None,
            "paths": formatted_paths,
            "cycle_volume": round(cycle_volume, 2),
            "self_loops": self_loops,
            "circular_trading_risk": risk,
        }
