"""Circular Trading Detector — requires transaction ledger; returns unavailable state when empty."""
from typing import Any, Dict, List


class CircularTradingDetector:
    def detect(self, transactions: List[Any]) -> Dict[str, Any]:
        if not transactions:
            return {
                "available": False,
                "status": "not_provided",
                "cycles_detected": None,
                "path": None,
                "circular_trading_risk": None,
            }
        # Graph cycle detection on supplied transactions (sender, receiver)
        adj: Dict[str, set] = {}
        for tx in transactions:
            src = tx.get("from") or tx.get("sender")
            dst = tx.get("to") or tx.get("receiver")
            if src and dst:
                adj.setdefault(src, set()).add(dst)

        visited = set()
        stack = set()
        cycles = 0

        def dfs(node: str) -> None:
            nonlocal cycles
            visited.add(node)
            stack.add(node)
            for nxt in adj.get(node, ()):
                if nxt not in visited:
                    dfs(nxt)
                elif nxt in stack:
                    cycles += 1
            stack.remove(node)

        for n in list(adj.keys()):
            if n not in visited:
                dfs(n)

        return {
            "available": True,
            "status": "analyzed",
            "cycles_detected": cycles,
            "path": None,
            "circular_trading_risk": "HIGH" if cycles > 0 else "LOW",
        }
