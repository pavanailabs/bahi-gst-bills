# Cost per 1,000 pages (INR)

Laptop INR 479,900 over 3 years x 250 days x 4 h/day of reading. Electricity INR 7.60/kWh (energy charge only).
`electricity = J per page / 3,600,000 x 1000 x tariff`; `hardware = price / (3 x 250 x 4 x 3600) x seconds per page x 1000`

## This laptop (measured speed and power, list prices)

| Model | Bits | Pages | s/page | J/page | Electricity only | With laptop |
|---|---|---|---|---|---|---|
| patram1.5-7b-bf16 | 16 | 22 | 54.00 | 3,065 | 6.47 | 2,406.04 |
| patram1.5-7b-mlx-4bit | 4 | 22 | 32.47 | 2,001 | 4.23 | 1,447.00 |

- patram1.5-7b-bf16: The laptop was on battery for part of the working window (not a checked path).
- patram1.5-7b-bf16: The laptop was on battery for part of the idle window (not a checked path).
- patram1.5-7b-mlx-4bit: The laptop was on battery for part of the working window (not a checked path).
- patram1.5-7b-mlx-4bit: The laptop was on battery for part of the idle window (not a checked path).

## A rented GPU (measured speed, the price we were charged per hour, before tax)

One bill at a time, on a machine that is busy the whole hour. Reading several bills at once was not tried.

| Model | GPU | Pages | s/page | INR/hour | INR per 1,000 pages |
|---|---|---|---|---|---|
| patram1.5-7b-bf16-vllm | E2E Networks GDC3 L4 (1x NVIDIA L4, 24 GB), on demand, Delhi | 22 | 42.00 | 49 | 571.66 |


Power is the whole laptop, without charger losses.
Tax basis differs between rows: the laptop price includes all taxes; the tariff excludes duty, fuel surcharge and fixed charges; cloud and API list prices are before local taxes.

## For context only: calculations from list prices, not measurements

Cloud GPU large enough for the full weights. **Its speed was not measured**; the figures assume it reads as fast as this laptop did, and a fully busy machine.

| GPU | USD/hour | At the laptop's measured speed, INR per 1,000 pages |
|---|---|---|
| AWS g6.xlarge (1x NVIDIA L4, 24 GB), Linux on demand, Mumbai | 0.9664 | patram1.5-7b-bf16: 1,345.72; patram1.5-7b-mlx-4bit: 809.13 |

Commercial invoice extraction APIs (list price; accuracy not compared):

| Service | USD per 1,000 pages | INR per 1,000 pages |
|---|---|---|
| AWS Textract AnalyzeExpense, Mumbai, first 1M pages a month | 10.00 | 928.31 |
| Google Document AI Invoice parser, one-page bills | 100.00 | 9,283.11 |
| Google Document AI Invoice parser, 10-page documents (best case) | 10.00 | 928.31 |

16 GB Mac, list price INR 99,900. Apple India list price, Mac mini M6, 16 GB, 256 GB (no screen or keyboard). Speed on it was NOT tested, so no cost per page is given. Cheapest 16 GB model seen; not every Apple model was checked.

## Sources

- Chhattisgarh (CSPDCL), FY 2026-27, LV-2.1 Non-Domestic single phase up to 5 kW, 101-400 units slab, energy charge only. Excludes fixed charge, FPPAS (fuel surcharge) and electricity duty. One state; tariffs differ elsewhere. (primary, read 2026-12-28): https://cspdcl.co.in/CSEB/Files/tariff_schedule_fy2627.pdf
- Apple India list price, 16-inch MacBook Pro, M5 Pro (18-core CPU, 20-core GPU), 64 GB, 1 TB, including all taxes. The measuring machine has the 16-inch screen but a 2 TB disk; the price is for the 1 TB configuration. The 14-inch equivalent is listed at INR 459,900. (primary, read 2026-12-28): https://www.apple.com/in/shop/buy-mac/macbook-pro/16-inch-space-black-standard-display-apple-m5-pro-chip-18-core-cpu-20-core-gpu-64gb-memory-1tb-storage
- Apple India list price, Mac mini M6, 16 GB, 256 GB (no screen or keyboard). Speed on it was NOT tested, so no cost per page is given. Cheapest 16 GB model seen; not every Apple model was checked. (primary, read 2026-12-28): https://www.apple.com/in/shop/buy-mac/mac-mini/m6-chip-12-core-cpu-12-core-gpu-16gb-memory-256gb-storage
- RBI reference rate for 24 December 2026, as republished by the MSEI exchange. (secondary, read 2026-12-28): https://www.msei.in/markets/currency/historical-data/rbireferenceratearchives
- E2E Networks GDC3 L4 (1x NVIDIA L4, 24 GB), on demand, Delhi (primary, read 2026-12-28): https://myaccount.e2enetworks.com/products/create-node?tab=gpu
- AWS g6.xlarge (1x NVIDIA L4, 24 GB), Linux on demand, Mumbai (primary, read 2026-12-28): https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/Asia%20Pacific%20%28Mumbai%29/Linux/index.json
- AWS Textract AnalyzeExpense, Mumbai, first 1M pages a month (primary, read 2026-12-28): https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonTextract/current/ap-south-1/index.json
- Google Document AI Invoice parser, one-page bills (primary, read 2026-12-28): https://cloud.google.com/document-ai/pricing
- Google Document AI Invoice parser, 10-page documents (best case) (primary, read 2026-12-28): https://cloud.google.com/document-ai/pricing
