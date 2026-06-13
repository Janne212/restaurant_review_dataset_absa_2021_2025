import sys
import pandas as pd
from sklearn.metrics import cohen_kappa_score

# ── Cấu hình ────────────────────────────────────────────────────────────────

ASPECTS = [
    "food_quality",
    "food_price",
    "service_quality",
    "ambiance_general",
    "location",
    "value_overall",
    "experience_return",
    "restaurant_general",
]

ASPECT_LABELS = {
    "food_quality": "Chất lượng món ăn",
    "food_price": "Giá cả",
    "service_quality": "Dịch vụ",
    "ambiance_general": "Không gian",
    "location": "Vị trí",
    "value_overall": "Giá trị tổng thể",
    "experience_return": "Trải nghiệm / Quay lại",
    "restaurant_general": "Đánh giá chung",
}

KAPPA_LEVELS = [
    (0.80, "Almost Perfect"),
    (0.60, "Substantial"),
    (0.40, "Moderate"),
    (0.20, "Fair"),
    (0.00, "Slight"),
    (-1.0, "Poor"),
]


def kappa_level(k: float) -> str:
    for threshold, label in KAPPA_LEVELS:
        if k >= threshold:
            return label
    return "Poor"


# ── Đọc & ghép dữ liệu ──────────────────────────────────────────────────────

def load_and_merge(path1: str, path2: str, match_col: str) -> pd.DataFrame:
    df1 = pd.read_csv(path1)
    df2 = pd.read_csv(path2)

    if match_col not in df1.columns or match_col not in df2.columns:
        print(f"[ERROR] Cột '{match_col}' không tồn tại trong một trong hai file.")
        sys.exit(1)

    merged = pd.merge(df1, df2, on=match_col, suffixes=("_a1", "_a2"))
    n_total = len(merged)

    if n_total == 0:
        print("[ERROR] Không tìm thấy hàng nào khớp giữa hai file.")
        sys.exit(1)

    print(f"  File 1 : {path1}  ({len(df1)} hàng)")
    print(f"  File 2 : {path2}  ({len(df2)} hàng)")
    print(f"  Khớp   : {n_total} cặp (match theo '{match_col}')")
    return merged


# ── Tính IAA ─────────────────────────────────────────────────────────────────

def compute_kappa(merged: pd.DataFrame, aspects: list[str]) -> list[dict]:
    results = []
    for asp in aspects:
        col1 = f"{asp}_a1"
        col2 = f"{asp}_a2"

        if col1 not in merged.columns or col2 not in merged.columns:
            print(f"  [WARN] Aspect '{asp}' không tìm thấy trong dữ liệu, bỏ qua.")
            continue

        s1 = merged[col1]
        s2 = merged[col2]
        mask = s1.notna() & s2.notna()
        n = int(mask.sum())

        if n < 2:
            print(f"  [WARN] '{asp}': quá ít cặp nhãn ({n}), bỏ qua.")
            continue

        y1 = s1[mask].astype(str)
        y2 = s2[mask].astype(str)

        kappa = cohen_kappa_score(y1, y2)
        agree = (y1 == y2).mean()

        # Đếm cặp đồng thuận theo nhãn
        label_counts = {}
        for lbl in sorted(set(y1.unique()) | set(y2.unique())):
            cnt = int(((y1 == lbl) & (y2 == lbl)).sum())
            label_counts[lbl] = cnt
        disagree = n - sum(label_counts.values())

        results.append({
            "aspect":       asp,
            "label":        ASPECT_LABELS.get(asp, asp),
            "n":            n,
            "agree_pct":    round(float(agree) * 100, 2),
            "kappa":        round(float(kappa), 4),
            "level":        kappa_level(kappa),
            "label_counts": label_counts,
            "disagree":     disagree,
        })

    return results


def compute_overall(merged: pd.DataFrame, aspects: list[str]) -> dict | None:
    all_y1, all_y2 = [], []
    for asp in aspects:
        col1, col2 = f"{asp}_a1", f"{asp}_a2"
        if col1 not in merged.columns:
            continue
        mask = merged[col1].notna() & merged[col2].notna()
        all_y1.extend(merged[col1][mask].astype(str).tolist())
        all_y2.extend(merged[col2][mask].astype(str).tolist())

    if len(all_y1) < 2:
        return None

    kappa = cohen_kappa_score(all_y1, all_y2)
    agree = sum(a == b for a, b in zip(all_y1, all_y2)) / len(all_y1)

    return {
        "n":         len(all_y1),
        "agree_pct": round(agree * 100, 2),
        "kappa":     round(float(kappa), 4),
        "level":     kappa_level(kappa),
    }


# ── In kết quả ───────────────────────────────────────────────────────────────

SEP  = "─" * 100
SEP2 = "═" * 100

def print_results(results: list[dict], overall: dict | None) -> None:
    print()
    print(SEP2)
    print("  INTER-ANNOTATOR AGREEMENT — Cohen's Kappa")
    print(SEP2)

    # Header
    header = (
        f"  {'Aspect':<28} {'N':>6}  {'Đồng thuận':>12}  {'κ':>8}  {'Mức độ':<24}  Nhãn đồng thuận"
    )
    print(header)
    print(SEP)

    for r in results:
        lbl_str = "  ".join(f"{k}:{v}" for k, v in sorted(r["label_counts"].items()))
        if r["disagree"] > 0:
            lbl_str += f"  ✗:{r['disagree']}"
        line = (
            f"  {r['label']:<28} {r['n']:>6}  {r['agree_pct']:>11.2f}%"
            f"  {r['kappa']:>8.4f}  {r['level']:<24}  {lbl_str}"
        )
        print(line)

    print(SEP)

    if overall:
        line = (
            f"  {'OVERALL':<28} {overall['n']:>6}  {overall['agree_pct']:>11.2f}%"
            f"  {overall['kappa']:>8.4f}  {overall['level']}"
        )
        print(line)

    print(SEP2)
    print()
    print("  Thang đánh giá (Landis & Koch, 1977):")
    print("    κ ≥ 0.80  Almost Perfect  |  κ 0.60–0.80  Substantial")
    print("    κ 0.40–0.60  Moderate     |  κ 0.20–0.40  Fair")
    print("    κ 0.00–0.20  Slight       |  κ < 0.00     Poor")
    print()


# ── Xuất CSV ─────────────────────────────────────────────────────────────────

def save_csv(results: list[dict], overall: dict | None, out_path: str) -> None:
    rows = []
    for r in results:
        rows.append({
            "aspect": r["aspect"],
            "label_vi": r["label"],
            "n_pairs": r["n"],
            "agree_pct": r["agree_pct"],
            "cohen_kappa": r["kappa"],
            "level": r["level"].split()[0],   # chỉ lấy tên mức
            "disagree": r["disagree"],
            **{f"agree_{k}": v for k, v in r["label_counts"].items()},
        })
    if overall:
        rows.append({
            "aspect":      "OVERALL",
            "label_vi":    "Tổng thể",
            "n_pairs":     overall["n"],
            "agree_pct":   overall["agree_pct"],
            "cohen_kappa": overall["kappa"],
            "level":       overall["level"].split()[0],
            "disagree":    "",
        })

    pd.DataFrame(rows).to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"  Đã lưu kết quả → {out_path}")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    df1 = pd.read_csv("annotation_Trang.csv")
    df2 = pd.read_csv("iaa_subset.csv")
    merged = pd.merge(df1, df2, on="content", suffixes=("_a1", "_a2"))

    results = compute_kappa(merged, ASPECTS)
    overall = compute_overall(merged, ASPECTS)

    print_results(results, overall)
    save_csv(results, overall, "iaa_results.csv")

if __name__ == "__main__":
    main()