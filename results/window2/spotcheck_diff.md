# Spot-check diff: object contents at input vs output version

Source: Sui mainnet full node gRPC (`LedgerService.GetObject` at a version, `GetTransaction` for the effects). Contents compared as decoded JSON, field by field, and as raw Move bytes.

## Declared but unused: [EgqN3QgXgxpTuhkcasBNhaDzh8pWbYy7wp2oRxX6d8z1](https://suiscan.xyz/mainnet/tx/EgqN3QgXgxpTuhkcasBNhaDzh8pWbYy7wp2oRxX6d8z1)

- checkpoint 351,932,849, status success; object `0x98accf0e005744bebabb894f17972ab0b2ae0b415452f31a1ba7e4548edba43c`
- type `0x3ec740df8428aa9c93aaef7f8cc1542ac3194fd014826b51bfe245346d64efc7::clearing_house::ClearingHouse<0xdba34672e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC>`
- input version 1123303583, output version 1123303584
- raw contents identical: True; JSON fields differing: 0
- child objects (dynamic fields) changed in this transaction: 0
- **result: identical (no write); expected identical -> MATCHES the collector's flag**

## Declared but unused: [7wEfrGoVckTX7qgh6PrSsTNRFjdSQwkpQnPrAKiWNcYh](https://suiscan.xyz/mainnet/tx/7wEfrGoVckTX7qgh6PrSsTNRFjdSQwkpQnPrAKiWNcYh)

- checkpoint 351,932,849, status success; object `0x705ac1ce9eafab73b885051e458c5b4d8480f44f709abf4cc297df1d20ec6581`
- type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- input version 1123304186, output version 1123304196
- raw contents identical: True; JSON fields differing: 0
- child objects (dynamic fields) changed in this transaction: 0
- **result: identical (no write); expected identical -> MATCHES the collector's flag**

## Declared but unused: [E3CSiMbzpFrMzyqWoFPVp6F3ucshQrkqjEewuj8aunuZ](https://suiscan.xyz/mainnet/tx/E3CSiMbzpFrMzyqWoFPVp6F3ucshQrkqjEewuj8aunuZ)

- checkpoint 351,932,849, status success; object `0xf948981b806057580f91622417534f491da5f61aeaf33d0ed8e69fd5691c95ce`
- type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::pool::Pool<0xdeeb7a4662eec9f2f3def03fb937a663dddaa2e215b8078a284d026b7946c270::deep::DEEP,0xdba34672e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC>`
- input version 1123304196, output version 1123304197
- raw contents identical: True; JSON fields differing: 0
- child objects (dynamic fields) changed in this transaction: 0
- **result: identical (no write); expected identical -> MATCHES the collector's flag**

## Declared but unused: [5UFDbQw6T6Aa472ENFJ3masdgqT1aBZXM8xKrXhkMDcu](https://suiscan.xyz/mainnet/tx/5UFDbQw6T6Aa472ENFJ3masdgqT1aBZXM8xKrXhkMDcu)

- checkpoint 351,932,849, status success; object `0x72f8ee23dfab05a39174309f51e4ac6718d029fc5b8ee52f8eba99bb1300bb49`
- type `0x3ec740df8428aa9c93aaef7f8cc1542ac3194fd014826b51bfe245346d64efc7::account::Account<0xdba34672e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC>`
- input version 1123303585, output version 1123303589
- raw contents identical: True; JSON fields differing: 0
- child objects (dynamic fields) changed in this transaction: 0
- **result: identical (no write); expected identical -> MATCHES the collector's flag**

## Real write: [Hcszsu6apfUVu1gytHTrkvoJpRLpNAoPcLe1zW8weAok](https://suiscan.xyz/mainnet/tx/Hcszsu6apfUVu1gytHTrkvoJpRLpNAoPcLe1zW8weAok)

- checkpoint 351,932,849, status success; object `0xd335e8aa19d6dc04273d77e364c936bad69db4905a4ab3b2733d644dd2b31e0a`
- type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- input version 1123304194, output version 1123304195
- raw contents identical: True; JSON fields differing: 0
- child objects (dynamic fields) changed in this transaction: 1
  - `0x019c63..920c` (embedded UID in 0xd335e8..1e0a; e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC>>): 1 fields differ
    - `value`: `65883295489` -> `86027739805`
- **result: different (real write); expected different -> MATCHES the collector's flag**

## Real write: [42KRcS2VCQs4vyAeax5GUpAZYSjAYfboHg2ZsLxLh59y](https://suiscan.xyz/mainnet/tx/42KRcS2VCQs4vyAeax5GUpAZYSjAYfboHg2ZsLxLh59y)

- checkpoint 351,932,849, status success; object `0xf0fbf4e657cf00f3bbe0f1858729ac8ad63684133644026285ac66dcaaafbfe8`
- type `0x5d26bc31305eade7160a23c2b8e63cd27680177550d7a794634953c6fc56ec7c::order_set::OrderSet`
- input version 1123303582, output version 1123303583
- raw contents identical: False; JSON fields differing: 2
    - `order_ids[0]`: `340282365803926866591489797297911676929` -> `340282365803760845894826411333367676931`
    - `order_ids[1]`: `1118553375723118710384248537090` -> `1118719396419782096348792537092`
- child objects (dynamic fields) changed in this transaction: 2
  - `0x46b3da..7238` (embedded UID in 0xf0fbf4..bfe8; 0ca7424926b22d9e9e35b4807a1f625fc20eeea1382d08dec::position::Position>): 3 fields differ
    - `value.asks_quantity`: `1649160000000000000` -> `1648910000000000000`
    - `value.bids_quantity`: `1651430000000000000` -> `1651190000000000000`
    - `value.collateral`: `1158194047701888936514` -> `1158191132218979108084`
  - `0x5bdc40..0ad0` (embedded UID in 0xf0fbf4..bfe8; e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC>>): 1 fields differ
    - `value.collateral_balance`: `83475971213` -> `83475968298`
- **result: different (real write); expected different -> MATCHES the collector's flag**

## Summary

| row | transaction | object | node says | matches collector |
|---|---|---|---|---|
| unused | EgqN3QgXgx.. | `0x98accf..a43c` | identical (no write) | yes |
| unused | 7wEfrGoVck.. | `0x705ac1..6581` | identical (no write) | yes |
| unused | E3CSiMbzpF.. | `0xf94898..95ce` | identical (no write) | yes |
| unused | 5UFDbQw6T6.. | `0x72f8ee..bb49` | identical (no write) | yes |
| written | Hcszsu6apf.. | `0xd335e8..1e0a` | different (real write) | yes |
| written | 42KRcS2VCQ.. | `0xf0fbf4..bfe8` | different (real write) | yes |
