"""ガチャの st 番目（0始まり）に引くステップと、枠の出現率アップの割合。build_tables.py・mix.py・both.py で共通（src/assets/gacha.js・gacha_old.js も同じ決まり）。
- ふつうのガチャ：loop なら steps を順に繰り返し、loop でなければ最後のステップを繰り返す。
- "kai": true のガチャ（購入回数で中身が変わる。例 2026_1210_kiril）：steps のうち "from" の無いものを購入1回目から順に1回ずつ。
  その後は "from"（何回目から）を持つステップで、"every"（例 20）があれば購入回数がその倍数の回、無ければそれ以外の回。"""


def step_at(g, st):
    S = g["steps"]
    if g.get("kai"):
        n = st + 1
        fixed = [s for s in S if "from" not in s]
        if n <= len(fixed):
            return fixed[n - 1]
        rep = [s for s in S if "from" in s and n >= s["from"]]
        ev = [s for s in rep if s.get("every") and n % s["every"] == 0]
        return (ev or [s for s in rep if not s.get("every")])[0]
    return S[st % len(S)] if g.get("loop") else S[min(st, len(S) - 1)]


def share_of(g, slot, r):
    """share の枠で、そのレアリティが出たとき目当てキャラになる割合（%）。
    枠に "even": n があれば出現率アップなし（そのレアリティの n 人で均一 → 100/n %）。無ければ json の share"""
    return 100 / slot["even"] if slot.get("even") else g["share"][r]


def period(g):
    """表の1行・計算を止める区切りのステップ数（kai のガチャは購入10回ごと）"""
    return 10 if g.get("kai") else len(g["steps"])
