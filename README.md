# PAMPA: Pampa Argentine Market Premium

An open-source sovereign spread index for Argentina, built from the six USD Global bonds under New York law (GD29, GD30, GD35, GD38, GD41, GD46).

PAMPA is the market-value-weighted average z-spread of these bonds over the US Treasury zero-coupon curve. It is **not** J.P. Morgan's EMBI.

## Scripts (`src/`)

**`01_precios.py` – Bond prices.** Downloads daily MEP-dollar prices from data912 and converts them to cable dollars using the GD30C/GD30D ratio. Keeps data from 2025 onwards. Output: `precios_cable.csv`.

**`02_flujos_tir.py` – Cash flows and yields.** Builds each bond's coupon and amortization schedule from Decree 676/2020, assuming T+1 settlement. Computes daily yield to maturity and duration. Outputs: `flujos.csv`, `tir.csv`.

**`03_spread_pampa.py` – Simple spread (v1).** Downloads Treasury rates from FRED and subtracts the rate at each bond's duration from its yield. Weights bonds by market value (`data/montos.csv`). Outputs: `spreads.csv`, `pampa.csv`.

**`04_comparar.py` – Benchmark check.** Compares v1 with the published country risk (via ArgentinaDatos) and plots both series. Output: `comparacion.png`.

**`05_zspread.py` – Z-spread (v2, the official PAMPA).** Bootstraps a zero-coupon curve from Treasury par yields and solves, for each bond, the constant spread that matches its market price. Compares v1 and v2 against the published index. Output: `pampa_v2.csv` (column `v2` is PAMPA).

## How to run

```bash
pip install pandas numpy requests matplotlib
python src/01_precios.py
python src/02_flujos_tir.py
python src/03_spread_pampa.py
python src/05_zspread.py
python src/04_comparar.py   # optional
```

## Validation (2025 onwards, vs. published country risk)

| Version | Median difference | Mean absolute error | Daily-change correlation |
|---|---|---|---|
| v1 (yield minus Treasury) | 39 bp | 49 bp | 0.84 |
| v2 (z-spread) | 27 bp | 38 bp | 0.84 |

Figures as of December 2026.

## Limitations

- Prices come from a free source intended for educational use.
- Cable prices are approximated through GD30.
- Issued amounts are taken from the Secretariat of Finance report as of 30 June 2026 and assumed constant since 2025.
