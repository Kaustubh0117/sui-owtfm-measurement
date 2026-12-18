# Over-declaration vs contingency

Groups: successful txs keyed by (function, mutable shared object). >= 20 txs and never writes = over-declaration; sometimes writes = contingent. Shares are of all unused declared writes (the section-1 headline). Bounds: ambiguous written flags counted as written (lower) / unused (upper).

## W1 Mon 7 Dec 0159-0248

| keying | bound | unused / declared | over-declaration | contingent | unclassified (<20) | groups over / contingent |
|---|---|---|---|---|---|---|
| first call | lower | 210,531 / 865,477 (24.3%) | 13.5% | 85.1% | 1.4% | 59 / 404 |
| first call | upper | 323,666 / 865,477 (37.4%) | 41.8% | 57.0% | 1.1% | 179 / 382 |
| full signature | lower | 210,531 / 865,477 (24.3%) | 14.5% | 82.5% | 3.1% | 96 / 332 |
| full signature | upper | 323,666 / 865,477 (37.4%) | 42.1% | 55.4% | 2.6% | 230 / 374 |

Largest over-declaration groups (first call, upper bound): txs that declared the object mutable and never wrote it

- `0xc72126..5c50::h86261::h8b64d` on `0x2d4131c5..8709`: 13,243 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x8f484fdd..9f53`: 10,768 txs
- `0x20ead9..a187::quoter::requote` on `0xbcc3b355..8100`: 9,383 txs
- `0x922d9f..5768::entrypoint::aaf6cc9d45ba0185f` on `0xf948981b..95ce`: 8,959 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x72f8ee23..bb49`: 8,102 txs
- `0xc72126..5c50::h86261::h8b64d` on `0xd0b3af0d..d202`: 5,986 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x0d348ad4..3930`: 4,296 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x4ec491c1..9e6a`: 4,272 txs

## W2 Thu 3 Dec 1400-1700

| keying | bound | unused / declared | over-declaration | contingent | unclassified (<20) | groups over / contingent |
|---|---|---|---|---|---|---|
| first call | lower | 1,628,133 / 8,223,811 (19.8%) | 11.3% | 88.3% | 0.5% | 165 / 1,057 |
| first call | upper | 2,419,331 / 8,223,811 (29.4%) | 30.8% | 68.8% | 0.4% | 386 / 1,035 |
| full signature | lower | 1,628,133 / 8,223,811 (19.8%) | 14.9% | 83.2% | 1.9% | 378 / 869 |
| full signature | upper | 2,419,331 / 8,223,811 (29.4%) | 31.0% | 67.4% | 1.5% | 521 / 983 |

Largest over-declaration groups (first call, upper bound): txs that declared the object mutable and never wrote it

- `0xc72126..5c50::h86261::h8b64d` on `0x2d4131c5..8709`: 78,841 txs
- `0x922d9f..5768::entrypoint::aaf6cc9d45ba0185f` on `0xf948981b..95ce`: 69,873 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x72f8ee23..bb49`: 64,189 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x4ec491c1..9e6a`: 58,377 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x4e9460fd..9004`: 47,784 txs
- `0xc72126..5c50::h86261::h8b64d` on `0xad9e789e..88ce`: 36,572 txs
- `0xc72126..5c50::h86261::h8b64d` on `0xde40d684..4aba`: 31,270 txs
- `0xc72126..5c50::h86261::h8b64d` on `0xa193e050..65ea`: 28,295 txs

## W3 Tue 1 Dec 1000-1500

| keying | bound | unused / declared | over-declaration | contingent | unclassified (<20) | groups over / contingent |
|---|---|---|---|---|---|---|
| first call | lower | 596,867 / 5,883,962 (10.1%) | 37.0% | 61.8% | 1.2% | 150 / 841 |
| first call | upper | 1,331,555 / 5,883,962 (22.6%) | 42.2% | 57.1% | 0.7% | 288 / 826 |
| full signature | lower | 596,867 / 5,883,962 (10.1%) | 38.3% | 58.3% | 3.4% | 284 / 745 |
| full signature | upper | 1,331,555 / 5,883,962 (22.6%) | 42.4% | 55.8% | 1.8% | 382 / 775 |

Largest over-declaration groups (first call, upper bound): txs that declared the object mutable and never wrote it

- `0x922d9f..5768::entrypoint::aaf6cc9d45ba0185f` on `0xf948981b..95ce`: 30,460 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x4ec491c1..9e6a`: 28,178 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x72f8ee23..bb49`: 27,861 txs
- `0xe54757..6c1b::clearing_house::try_cancel_orders` on `0x074b87ab..c9a7`: 27,476 txs
- `0xc72126..5c50::h86261::h8b64d` on `0xde40d684..4aba`: 25,833 txs
- `0xe54757..6c1b::clearing_house::start_session` on `0x074b87ab..c9a7`: 23,162 txs
- `0xc72126..5c50::h86261::h8b64d` on `0x0d348ad4..3930`: 20,958 txs
- `0xc72126..5c50::h86261::h8b64d` on `0xad9e789e..88ce`: 20,343 txs

## Summary (first-call keying)

| window | bound | unused / declared | over-declaration | contingent | unclassified |
|---|---|---|---|---|---|
| W1 Mon 7 Dec 0159-0248 | lower | 24.3% | 13.5% | 85.1% | 1.4% |
| W1 Mon 7 Dec 0159-0248 | upper | 37.4% | 41.8% | 57.0% | 1.1% |
| W2 Thu 3 Dec 1400-1700 | lower | 19.8% | 11.3% | 88.3% | 0.5% |
| W2 Thu 3 Dec 1400-1700 | upper | 29.4% | 30.8% | 68.8% | 0.4% |
| W3 Tue 1 Dec 1000-1500 | lower | 10.1% | 37.0% | 61.8% | 1.2% |
| W3 Tue 1 Dec 1000-1500 | upper | 22.6% | 42.2% | 57.1% | 0.7% |
