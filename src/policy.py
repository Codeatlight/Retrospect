"""Step 4: build new recommendation systems and decide, from logs alone, whether to release one.

Click models learn P(click | user, item, slot). Both arms' logs give an unbiased view of that,
because neither system looked at the user when choosing (BTS's chances do not depend on user type,
see the data checks), so the click model trains on Random's logs and a sample of BTS's, about 20
times more clicks than Random alone. Each model becomes a system in two ways:
    greedy        slot k shows the model's k-th best item for this user (always the same choice)
    softmax(T)    each slot picks an item with chance proportional to exp(logit / T)
Greedy is the best guess but can only be judged on the 1-in-80 rows where Random happened to agree
with it. Softmax keeps more rows usable, at some cost in expected clicks. That is the trade-off.

Development: train on days 1-3, judge on day 4.  Final (in src.final_test): train on days 1-4, judge on days 5-7.
Run: python -m src.policy  ->  reports/policy_dev.md, models/policy_choice.json
"""

from __future__ import annotations

import json

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
from torch import nn

from src.db import CAMPAIGNS, REPORTS, ROOT, connect, table
from src.ope import CATS, LGB_PARAMS, LGB_ROUNDS, features, item_table, n_items

TEMPS = (0.05, 0.1, 0.2, 0.5)
N_BOOT = 1000


def load_window(con, campaign: str, lo: str, hi: str) -> pd.DataFrame:
    k = n_items(con, campaign)
    aff = ", ".join(f'coalesce("user-item_affinity_{j}", 0)' for j in range(k))
    return con.execute(f"""
        SELECT date_trunc('hour', timestamp) AS hour, position, item_id, click, propensity_score,
               user_type, [{aff}] AS affinity
        FROM logs WHERE campaign = '{campaign}' AND policy = 'random'
          AND timestamp >= TIMESTAMPTZ '{lo}' AND timestamp < TIMESTAMPTZ '{hi}'
        ORDER BY timestamp
    """).df()


BTS_SAMPLE = 40  # percent of BTS rows used for training; plenty, and it keeps memory in check


class TrainSet:
    """Training rows from both arms, with only the shown item's affinity (all a click model needs)."""

    def __init__(self, con, campaign: str, lo: str, hi: str, items: pd.DataFrame, k: int):
        aff = ", ".join(f'coalesce("user-item_affinity_{j}", 0)' for j in range(k))
        df = con.execute(f"""
            SELECT position, item_id, click, user_type, list_extract([{aff}], item_id + 1) AS shown_aff
            FROM logs WHERE campaign = '{campaign}'
              AND timestamp >= TIMESTAMPTZ '{lo}' AND timestamp < TIMESTAMPTZ '{hi}'
              AND (policy = 'random' OR hash(timestamp, position, item_id) % 100 < {BTS_SAMPLE})
        """).df()
        self.vocab = {u: i for i, u in enumerate(sorted(df.user_type.unique()))}
        self.items, self.k = items, k
        self.user = df.user_type.map(self.vocab).astype(np.int32).to_numpy()
        self.item, self.pos = df.item_id.to_numpy(), df.position.to_numpy()
        self.aff = df.shown_aff.to_numpy(np.float32)
        self.y = df.click.to_numpy()
        self.n = len(df)

    def X_logged(self) -> pd.DataFrame:
        return features(self.item, self.pos, self.user, self.aff, self.items)


class Encoded:
    """Arrays for one window of Random logs, with user types coded against a shared vocabulary."""

    def __init__(self, df: pd.DataFrame, vocab: dict, items: pd.DataFrame, k: int):
        self.df = df
        self.k = k
        self.items = items
        self.user = df.user_type.map(vocab).fillna(len(vocab)).astype(np.int32).to_numpy()
        self.aff = np.vstack(df.affinity.to_numpy()).astype(np.float32)
        self.item = df.item_id.to_numpy()
        self.pos = df.position.to_numpy()
        self.y = df.click.to_numpy()
        self.n = len(df)

    def X_logged(self) -> pd.DataFrame:
        return features(self.item, self.pos, self.user, self.aff[np.arange(self.n), self.item], self.items)

    def X_all(self, rows: np.ndarray) -> pd.DataFrame:
        k = self.k
        it = np.tile(np.arange(k), len(rows))
        rr = np.repeat(rows, k)
        return features(it, self.pos[rr], self.user[rr], self.aff[rr, it], self.items)


def predict_all(predict, enc: Encoded, chunk: int = 40_000) -> np.ndarray:
    """Click predictions for every item in every row: shape [rows, items]."""
    out = np.zeros((enc.n, enc.k), dtype=np.float32)
    for s in range(0, enc.n, chunk):
        rows = np.arange(s, min(s + chunk, enc.n))
        out[rows] = predict(enc.X_all(rows)).reshape(len(rows), enc.k)
    return out


# ---- click models -------------------------------------------------------------------------

def fit_lgb(enc: Encoded):
    m = lgb.train(LGB_PARAMS, lgb.Dataset(enc.X_logged(), enc.y, categorical_feature=CATS), LGB_ROUNDS)
    return m.predict


class ClickNet(nn.Module):
    """A small neural click model: embeddings for item, user type, slot and item categories."""

    def __init__(self, n_items, n_users, n_cats, d=16):
        super().__init__()
        self.item = nn.Embedding(n_items, d)
        self.user = nn.Embedding(n_users, d)
        self.pos = nn.Embedding(4, 4)
        self.cats = nn.ModuleList(nn.Embedding(n, 4) for n in n_cats)
        self.mlp = nn.Sequential(nn.Linear(2 * d + 4 + 4 * len(n_cats) + 2, 64), nn.ReLU(),
                                 nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))
        self.pair = nn.Parameter(torch.zeros(1))

    def forward(self, item, user, pos, cats, num):
        iu = (self.item(item) * self.user(user)).sum(1, keepdim=True) * self.pair  # user-item match
        z = torch.cat([self.item(item), self.user(user), self.pos(pos),
                       *[e(cats[:, j]) for j, e in enumerate(self.cats)], num], 1)
        return (self.mlp(z) + iu).squeeze(1)


def _tensors(X: pd.DataFrame):
    return (torch.as_tensor(X.item_id.to_numpy().copy(), dtype=torch.long),
            torch.as_tensor(X.user_type.to_numpy(), dtype=torch.long),
            torch.as_tensor(X.position.to_numpy(), dtype=torch.long),
            torch.as_tensor(X[["item_feature_1", "item_feature_2", "item_feature_3"]].to_numpy(), dtype=torch.long),
            torch.as_tensor(np.c_[np.log1p(X.affinity.to_numpy()), X.item_feature_0.to_numpy()], dtype=torch.float32))


def fit_net(enc: Encoded, n_users: int, epochs: int = 3, seed: int = 0):
    torch.manual_seed(seed)
    X = enc.X_logged()
    n_cats = [int(enc.items[c].max()) + 1 for c in ("item_feature_1", "item_feature_2", "item_feature_3")]
    net = ClickNet(enc.k, n_users + 1, n_cats)
    t = _tensors(X)
    y = torch.as_tensor(enc.y, dtype=torch.float32)
    opt = torch.optim.Adam(net.parameters(), lr=3e-3, weight_decay=1e-5)
    base = float(y.mean())
    with torch.no_grad():
        net.mlp[-1].bias.fill_(np.log(base / (1 - base)))
    lossf = nn.BCEWithLogitsLoss()
    g = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        perm = torch.randperm(len(y), generator=g)
        for s in range(0, len(y), 4096):
            b = perm[s:s + 4096]
            opt.zero_grad()
            loss = lossf(net(*[x[b] for x in t]), y[b])
            loss.backward()
            opt.step()
    net.eval()

    def predict(Xn: pd.DataFrame) -> np.ndarray:
        with torch.no_grad():
            return torch.sigmoid(net(*_tensors(Xn))).numpy()
    return predict


# ---- turning a model into a system ---------------------------------------------------------

def greedy(q: np.ndarray, pos: np.ndarray) -> np.ndarray:
    """Slot k shows the k-th best item: a one-hot chance table, rows x items."""
    order = np.argsort(-q, axis=1)
    pick = order[np.arange(len(q)), pos - 1]
    pi = np.zeros_like(q)
    pi[np.arange(len(q)), pick] = 1.0
    return pi


def softmax(q: np.ndarray, temp: float) -> np.ndarray:
    z = np.log(np.clip(q, 1e-6, 1 - 1e-6) / (1 - np.clip(q, 1e-6, 1 - 1e-6))) / temp
    z -= z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


# ---- judging a system from logs --------------------------------------------------------------

def evaluate(enc: Encoded, systems: dict, q_dr: np.ndarray, hours: np.ndarray, n_boot=N_BOOT, seed=0):
    """IPS, SNIPS and DR for each system, plus each system's lift over BTS with a paired interval.

    q_dr is a cross-fitted click model on the judged rows themselves, used by doubly robust.
    Hours are resampled together for every system, so differences between systems are paired.
    """
    rows = np.arange(enc.n)
    r = enc.y.astype(float)
    p = enc.df.propensity_score.to_numpy()
    q_log = q_dr[rows, enc.item]
    H = hours.max() + 1
    per = {}
    for name, pi in (systems.items() if isinstance(systems, dict) else systems):
        w = pi[rows, enc.item] / p
        dm = (pi * q_dr).sum(1)
        dr = dm + w * (r - q_log)
        sums = np.vstack([np.bincount(hours, x, H) for x in (np.ones_like(r), w * r, w, dr)])
        per[name] = (sums, float((w.sum() ** 2) / (w ** 2).sum() / len(w)))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, H, (n_boot, H))
    est = {}
    for name, (s, ess) in per.items():
        n, wr, ww, dr = s
        b = s[:, idx].sum(2)  # 4 x n_boot
        est[name] = {
            "IPS": (wr.sum() / n.sum(), b[1] / b[0]),
            "SNIPS": (wr.sum() / ww.sum(), b[1] / b[2]),
            "DR": (dr.sum() / n.sum(), b[3] / b[0]),
            "ess": ess,
        }
    out = []
    ref = est["BTS (as it really ran)"]
    for name, e in est.items():
        row = {"system": name, "effective_rows": e["ess"]}
        for k in ("IPS", "SNIPS", "DR"):
            v, bs = e[k]
            row[k] = v
            row[f"{k}_low"], row[f"{k}_high"] = np.quantile(bs, [0.025, 0.975])
        v, bs = e["DR"]
        rv, rbs = ref["DR"]
        lift = bs / rbs - 1
        row["lift_vs_bts"] = v / rv - 1
        row["lift_low"], row["lift_high"] = np.quantile(lift, [0.025, 0.975])
        out.append(row)
    return pd.DataFrame(out)


def ship_rule(row: pd.Series) -> str:
    """Release only if the evidence is solid, not just promising."""
    if row.effective_rows < 0.02:
        return "no: too few comparable rows to trust"
    agree = max(row.IPS, row.SNIPS, row.DR) / min(row.IPS, row.SNIPS, row.DR) - 1 < 0.15
    if not agree:
        return "no: estimators disagree"
    if row.lift_low > 0:
        return "yes: beats BTS even at the low end"
    if row.lift_high < 0:
        return "no: worse than BTS"
    return "not yet: could go either way, run a small live test"


def run(con, campaign: str, train: tuple, judge: tuple, temps=TEMPS, models=("LightGBM", "Neural net")):
    k = n_items(con, campaign)
    items = item_table(con, campaign)
    tr = TrainSet(con, campaign, *train, items, k)
    vocab = tr.vocab
    ev = Encoded(load_window(con, campaign, *judge), vocab, items, k)

    # Cross-fitted click model on the judged rows, for doubly robust only
    fold = np.random.default_rng(0).integers(0, 2, ev.n)
    q_dr = np.zeros((ev.n, k), dtype=np.float32)
    Xl = ev.X_logged()
    for f in range(2):
        m = lgb.train(LGB_PARAMS, lgb.Dataset(Xl[fold != f], ev.y[fold != f], categorical_feature=CATS), LGB_ROUNDS)
        rows = np.flatnonzero(fold == f)
        for s in range(0, len(rows), 40_000):
            rr = rows[s:s + 40_000]
            q_dr[rr] = m.predict(ev.X_all(rr)).reshape(len(rr), k)

    # BTS as it really ran in those hours, for reference
    bts = con.execute(f"""
        WITH c AS (SELECT date_trunc('hour', timestamp) AS hour, position, item_id, count(*) AS n
                   FROM logs WHERE campaign = '{campaign}' AND policy = 'bts'
                     AND timestamp >= TIMESTAMPTZ '{judge[0]}' AND timestamp < TIMESTAMPTZ '{judge[1]}'
                   GROUP BY ALL)
        SELECT hour, position, item_id, n / sum(n) OVER (PARTITION BY hour, position) AS pi FROM c
    """).df()
    bts["key"] = bts.hour.astype("int64") // 10**9 * 10 + bts.position
    piv = bts.pivot_table(index="key", columns="item_id", values="pi", fill_value=0.0).reindex(columns=range(k), fill_value=0.0)
    keys = ev.df.hour.astype("int64") // 10**9 * 10 + ev.df.position
    fits = {"LightGBM": lambda: fit_lgb(tr), "Neural net": lambda: fit_net(tr, len(vocab))}

    def systems():
        """One system at a time, so only one rows x items table is in memory."""
        yield "BTS (as it really ran)", piv.reindex(keys).fillna(0.0).to_numpy(np.float32)
        yield "Random (as it really ran)", np.full((ev.n, k), 1.0 / k, dtype=np.float32)
        for name in models:
            q = predict_all(fits[name](), ev)
            yield f"{name}, greedy", greedy(q, ev.pos)
            for t in temps:
                yield f"{name}, softmax T={t:g}", softmax(q, t)

    hours_idx = pd.Index(sorted(ev.df.hour.unique())).get_indexer(ev.df.hour)
    res = evaluate(ev, systems(), q_dr, hours_idx)
    truth = con.execute(f"""
        SELECT avg(click) FROM logs WHERE campaign = '{campaign}' AND policy = 'bts'
          AND timestamp >= TIMESTAMPTZ '{judge[0]}' AND timestamp < TIMESTAMPTZ '{judge[1]}'
    """).fetchone()[0]
    res["decision"] = res.apply(ship_rule, axis=1)
    res.loc[res.system.str.contains("as it really ran"), "decision"] = ""
    res.attrs["bts_truth"] = truth
    res.attrs["rows"] = ev.n
    return res


def main() -> None:
    con = connect()
    out = ["# A new system: development", "",
           "Click models are trained on days 1-3 (Random's logs and a 40% sample of BTS's) and judged on "
           "Random's logs from day 4. "
           "Lift is against BTS as it really ran, estimated the same way on the same rows, with a "
           "95% interval from resampling hours (paired, so shared luck cancels).", "",
           "**Release rule.** Release only if (1) at least 2% of rows are effectively usable, (2) IPS, SNIPS "
           "and DR agree within 15%, and (3) the low end of the lift interval is above zero. Promising but "
           "uncertain means a small live test, not a release.", ""]
    choice = {}
    for c in CAMPAIGNS:
        res = run(con, c, ("2019-11-24", "2019-11-27"), ("2019-11-27", "2019-11-28"))
        print(c, res[["system", "DR", "lift_vs_bts", "lift_low", "lift_high", "effective_rows", "decision"]].to_string(), flush=True)
        cand = res[~res.system.str.contains("as it really ran")]
        # Choose on the low end of the lift, so a noisy lucky system is not preferred
        best = cand.sort_values("lift_low", ascending=False).iloc[0]
        choice[c] = best.system
        out += [f"## {c.capitalize()} campaign", "",
                f"{res.attrs['rows']:,} Random impressions on day 4. BTS's real click rate that day: "
                f"{res.attrs['bts_truth']:.4%}. BTS estimated by DR from Random's logs: "
                f"{res.loc[res.system.str.startswith('BTS'), 'DR'].iloc[0]:.4%}.", "",
                table(res[["system", "IPS", "SNIPS", "DR", "lift_vs_bts", "lift_low", "lift_high",
                           "effective_rows", "decision"]], "{:.4f}"), "",
                f"Carried to the final test: **{best.system}**.", ""]
    (ROOT / "models" / "policy_choice.json").write_text(json.dumps(choice, indent=2))
    (REPORTS / "policy_dev.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
