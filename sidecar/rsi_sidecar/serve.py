"""Unix-socket sidecar: one JSON request per line, one JSON response per line.

{"op": "ping"}                                   -> {"ok": true, "version": ...}
{"op": "predict", "ask", "reply", "tools", "history"}  -> {"ok": true, "p", "mode", "guidance", "quotes", "version"}
`history` is the session's earlier human messages, oldest first.
"""
from __future__ import annotations

import json
import os
import socketserver
from pathlib import Path

import numpy as np
import torch

from . import harness as H
from . import model as M
from .sources import Turn


class Bundle:
    def __init__(self, work: Path):
        version = json.loads((work / "current.json").read_text())["version"]
        root = work / "models" / version
        self.version = version
        self.card = json.loads((root / "card.json").read_text())
        blob = torch.load(root / "model.pt", weights_only=True)
        self.wm = M.WorldModel(blob["in_dim"])
        self.wm.load_state_dict(blob["state"])
        self.wm.eval()
        self.hist = self.card["arm"].endswith("+hist")
        bank = np.load(root / "bank.npz")
        self.bank_emb, self.bank_mode, self.centers = bank["emb"], bank["mode"], bank["centers"]
        self.quotes = json.loads((root / "bank.json").read_text())
        self.modes = {m["id"]: m for m in json.loads((root / "modes.json").read_text())}
        r = np.load(root / "readout.npz")
        self.clf = M.CorrectionClassifier(r["clf_coef"], float(r["clf_bias"]))
        self.gate_coef, self.gate_bias = r["gate_coef"], float(r["gate_bias"])
        M.encode(["warm"])

    def predict(self, ask: str, reply: str, tools: list[str], history: list[str], k: int = 2) -> dict:
        turn = Turn("live", "hermes", "", ask, reply, tools, "")
        ask_e, reply_e = M.encode([ask[:1000], reply[-1000:]])
        x = np.hstack([ask_e, reply_e, M.tool_counts([turn], self.card["tool_vocab"])[0]])
        if self.hist:
            prior = self.clf(M.encode([h[:1000] for h in history])) if history else np.zeros(0)
            x = np.hstack([x, [self.clf(ask_e[None])[0], prior.mean() if len(prior) else 0.0, np.log1p(len(prior))]])
        x = x.astype(np.float32)[None]
        raw = self.wm.predict(x)[0]  # the gate was fit on the raw latent; retrieval uses its direction
        lat = H.unit(raw)
        sims = self.bank_emb @ lat
        quotes, seen = [], []
        for i in np.argsort(-sims):  # top-k, skipping near-duplicates of a quote already picked
            if all(float(self.bank_emb[i] @ self.bank_emb[j]) < 0.9 for j in seen):
                quotes.append(self.quotes[i])
                seen.append(i)
            if len(quotes) == k:
                break
        mode = int(np.argmax(self.centers @ lat))
        z = float(np.hstack([x[0], raw]) @ self.gate_coef + self.gate_bias)
        return {"p": 1 / (1 + np.exp(-z)), "mode": mode, "guidance": self.modes[mode]["guidance"],
                "evidence": self.modes[mode].get("evidence", "run"),
                "quotes": quotes, "version": self.version}


def serve(work: Path, sock: Path) -> None:
    bundle = Bundle(work)

    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            for line in self.rfile:
                try:
                    req = json.loads(line)
                    if req.get("op") == "ping":
                        resp = {"ok": True, "version": bundle.version}
                    else:
                        resp = {"ok": True, **bundle.predict(req.get("ask", ""), req.get("reply", ""),
                                                             req.get("tools", []), req.get("history", []))}
                except Exception as e:  # one bad request must not take the sidecar down
                    resp = {"ok": False, "error": f"{type(e).__name__}: {e}"}
                self.wfile.write((json.dumps(resp) + "\n").encode())
                self.wfile.flush()

    sock.unlink(missing_ok=True)
    with socketserver.ThreadingUnixStreamServer(str(sock), Handler) as srv:
        os.chmod(sock, 0o600)
        (sock.parent / "sidecar.pid").write_text(str(os.getpid()))
        srv.serve_forever()
