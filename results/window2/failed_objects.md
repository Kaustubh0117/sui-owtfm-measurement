# Failure anatomy of the 20 highest failed-share objects

Data: `data/w2_full_sorted.jsonl`. Objects with >= 200 txs declaring them as mutable shared inputs (Clock excluded), ranked by failed share (failed = executed and reverted; congestion-cancelled txs are not failures). Up to 30 failed txs per object sampled uniformly (seed 7) and fetched from the full node over gRPC.

Classification is from the transaction's top-level Move calls (calls made inside a contract are not visible): **arbitrage-shaped** = a call named flash* or swaps into >= 2 packages; **single-package swap**; **opaque** = 1-2 calls into one package with no swap/flash names (typical of bot contracts that route internally); **obfuscated bot contract** = 1-2 letter module and function names (e.g. `m::gz`), whose swaps happen inside the contract; **other**.

## `0x81becf322abe1da712be6076c85161fe95d45c9380eaa0602b616fc0f0bc0768`

- object type `0x3492c874c1e3b3e2984e8c41b589e642d4d0a5d6459e5a9cfc2d52fd7c89c267::pool::Pool<0x876a4b7bce8aeaef60464c11f4026903e9afacab79b9b142686158aa86560b50::xbtc::XBTC,0x0000000000000000000000000000000000000000000000000000000000000002::sui::SUI>`
- 230 of 230 declaring txs failed (100.0%); 0 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: INSUFFICIENT_COIN_BALANCE x26; MOVE_ABORT 0x000000..0001::option::destroy_some code 262145 x4
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x30
- most common Move calls: `0xd07533..6e9c::pool::swap` x44; `0x260693..f084::pool::flash_swap` x32; `0x260693..f084::pool::repay_flash_swap` x32; `0x260693..f084::pool::current_sqrt_price` x18

## `0xf9fd84455c06287355a3aac71ac9d3ad47c24936c709f639fb7848bc2c965726`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 23,236 of 24,098 declaring txs failed (96.4%); 88 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0x79fa20..3a87::validation::check_min_amount code 0 x24; MOVE_ABORT 0xcaf6ba..ec3a::order_info::validate_inputs code 0 x6
- shape: other x30
- most common Move calls: `0xcaf6ba..ec3a::balance_manager::withdraw_all` x60; `0x7432b4..4ff5::vault::deposit` x60; `0x7432b4..4ff5::vault::withdraw` x30; `0xcaf6ba..ec3a::balance_manager::deposit` x30

## `0x4853047b1ba09145256f6ef3848fd169678b5a3dcf8c5c90d06de92c60620d49`

- object type `0x3ec740df8428aa9c93aaef7f8cc1542ac3194fd014826b51bfe245346d64efc7::account::Account<0xdba34672e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC>`
- 2,363 of 2,470 declaring txs failed (95.7%); 0 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0xe54757..6c1b::clearing_house::end_session_ code 11 x30
- shape: other x30
- most common Move calls: `0xe54757..6c1b::clearing_house::start_session` x30; `0xe54757..6c1b::clearing_house::place_limit_order` x30; `0xe54757..6c1b::clearing_house::end_session` x30; `0xe54757..6c1b::clearing_house::share` x30

## `0x137702d1e88fc125aa66ebb671a9e1ad9b014b9f206f0b6b756234f21b195f0e`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 1,353 of 1,428 declaring txs failed (94.7%); 46 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x25; MOVE_ABORT 0xd31ad3..8f87::w::fill code 1 x5
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x30
- most common Move calls: `0xf0a7f9..cbd8::m::go` x32; `0xd31ad3..8f87::w::sell_base` x22; `0xf0a7f9..cbd8::m::gc` x19; `0xf0a7f9..cbd8::w::cetus_flash_swap` x19

## `0x727592fc244f2b76a4c5fcf16f4b49e5f1e458bd4e5e7be3c8aae74507d33d08`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 3,736 of 3,972 declaring txs failed (94.1%); 49 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x12; MOVE_ABORT 0x000000..0002::balance::split code 2 x8; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x6; MOVE_ABORT 0xdfd3bd..93a3::m::gb code 101 x4
- shape: obfuscated bot contract (1-2 letter module/function names) x30
- most common Move calls: `0xdfd3bd..93a3::m::gz` x38; `0x1b2682..d0ca::m::go` x30; `0xdfd3bd..93a3::m::gc` x21; `0x6c303a..eb95::m::ba` x21

## `0x8763a9985a56a8377ba63af73850647aa2d4fa2b6a3376d5e158c85b9c6f73a4`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 3,495 of 3,735 declaring txs failed (93.6%); 60 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x13; MOVE_ABORT 0xed4ab6..52cd::m::go code 101 x6; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x6; MOVE_ABORT 0xdfd3bd..93a3::m::gz code 100 x2
- shape: obfuscated bot contract (1-2 letter module/function names) x30
- most common Move calls: `0xdfd3bd..93a3::m::gz` x41; `0xdfd3bd..93a3::m::gc` x19; `0x1b2682..d0ca::m::go` x18; `0x276cc3..dacd::config::checked_package_version` x17

## `0x3359ee0639ab12f948924c6fe430ab4f0e7c519ed5becb310b703724f798ddd5`

- object type `0x3492c874c1e3b3e2984e8c41b589e642d4d0a5d6459e5a9cfc2d52fd7c89c267::pool::Pool<0x4c981f3ff786cdb9e514da897ab8a953647dae2ace9679e8358eec1e3e8871ac::dmc::DMC,0x0000000000000000000000000000000000000000000000000000000000000002::sui::SUI>`
- 811 of 888 declaring txs failed (91.3%); 0 cancelled; sampled 30 failed
- distinct senders in sample: 13 (top sender 10/30)
- failure types: MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x10; MOVE_ABORT 0x60ac9f..b0e1::p::pk code 0 x7; MOVE_ABORT 0xdfd3bd..93a3::m::gb code 101 x5; INSUFFICIENT_COIN_BALANCE x5
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x16; obfuscated bot contract (1-2 letter module/function names) x9; single-package swap x5
- most common Move calls: `0xdfd3bd..93a3::m::gz` x17; `0xd4934f..2367::s::dr` x14; `0xf0a7f9..cbd8::m::gc` x11; `0xf0a7f9..cbd8::w::cetus_flash_swap` x11

## `0x5a7dc2fba017493ca6fe187f7314c977fb6bbe48d5a7b4d6a22cb3f6d50ded20`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 3,092 of 3,395 declaring txs failed (91.1%); 134 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0x000000..0002::balance::split code 2 x9; MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x8; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x6; MOVE_ABORT 0xdfd3bd..93a3::m::gz code 100 x3
- shape: obfuscated bot contract (1-2 letter module/function names) x30
- most common Move calls: `0xdfd3bd..93a3::m::gz` x40; `0x1b2682..d0ca::m::go` x36; `0xdfd3bd..93a3::m::gc` x24; `0x276cc3..dacd::config::checked_package_version` x19

## `0xe5011c339a6ba236738ee2853a463fe10cfc0208ff70f1a06ba4aef67b49da65`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 499 of 548 declaring txs failed (91.1%); 5 cancelled; sampled 30 failed
- distinct senders in sample: 5 (top sender 9/30)
- failure types: MOVE_ABORT 0x000000..0002::balance::split code 2 x7; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x6; MOVE_ABORT 0x60ac9f..b0e1::p::pk code 0 x5; MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x4
- shape: obfuscated bot contract (1-2 letter module/function names) x29; single-package swap x1
- most common Move calls: `0xdfd3bd..93a3::m::gz` x39; `0x1b2682..d0ca::m::go` x22; `0xbe957b..0a59::m::dbb` x16; `0xbe957b..0a59::m::drb` x16

## `0x151743e12d1b271ae749605d9c7831e3921cb4290209d1b8353e6e89f267655f`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 2,609 of 2,875 declaring txs failed (90.7%); 126 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x12; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x9; MOVE_ABORT 0xed4ab6..52cd::m::go code 101 x4; MOVE_ABORT 0x000000..0002::balance::split code 2 x2
- shape: obfuscated bot contract (1-2 letter module/function names) x30
- most common Move calls: `0xdfd3bd..93a3::m::gz` x41; `0x1b2682..d0ca::m::go` x26; `0xdfd3bd..93a3::m::gc` x22; `0x276cc3..dacd::config::checked_package_version` x21

## `0x387991013c399bab98913b75d1718efc8ecfa9d248a9381ad748ec68803747f9`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 6,919 of 7,712 declaring txs failed (89.7%); 186 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x13; MOVE_ABORT 0xdfd3bd..93a3::m::gb code 101 x6; MOVE_ABORT 0x000000..0002::balance::split code 2 x6; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x2
- shape: obfuscated bot contract (1-2 letter module/function names) x30
- most common Move calls: `0xdfd3bd..93a3::m::gz` x35; `0x1b2682..d0ca::m::go` x32; `0xdfd3bd..93a3::m::gc` x19; `0x276cc3..dacd::config::checked_package_version` x17

## `0xff8c47de1f04e4889bd3dbe06e87ceb61d44c2380f43d2a4fb2bc582ff8e51dd`

- object type `0x4a35d3dfef55ed3631b7158544c6322a23bc434fe4fca1234cb680ce0505f82d::pool::Pool<0xdba34672e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC,0x0000000000000000000000000000000000000000000000000000000000000002::sui::SUI>`
- 1,542 of 1,722 declaring txs failed (89.5%); 39 cancelled; sampled 30 failed
- distinct senders in sample: 9 (top sender 15/30)
- failure types: MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x15; MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x8; MOVE_ABORT 0x000000..0002::balance::split code 2 x3; INSUFFICIENT_COIN_BALANCE x2
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x20; obfuscated bot contract (1-2 letter module/function names) x9; single-package swap x1
- most common Move calls: `0xf0a7f9..cbd8::m::gg` x17; `0xf0a7f9..cbd8::w::magma_flash_swap` x17; `0xf0a7f9..cbd8::w::magma_repay_flash_swap` x17; `0xf0a7f9..cbd8::w::magma_swap_pay_amount` x15

## `0x137b653adf39320d77edbdd9f1a22995bd6fca64d52c4f42fed148ebac5544dc`

- object type `0x3492c874c1e3b3e2984e8c41b589e642d4d0a5d6459e5a9cfc2d52fd7c89c267::pool::Pool<0xd30fb3f8914efdbeb7b8e85fae1d65dc584b44a1281f66737b92bb9f03a59d06::btc::BTC,0x876a4b7bce8aeaef60464c11f4026903e9afacab79b9b142686158aa86560b50::xbtc::XBTC>`
- 3,835 of 4,339 declaring txs failed (88.4%); 288 cancelled; sampled 30 failed
- distinct senders in sample: 7 (top sender 18/30)
- failure types: MOVE_ABORT 0xb4710f..d0d5::checkpoint::settle code 0 x16; INSUFFICIENT_GAS x4; MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x4; MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x2
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x25; obfuscated bot contract (1-2 letter module/function names) x4; single-package swap x1
- most common Move calls: `0xb4710f..d0d5::checkpoint::take_next` x120; `0xb4710f..d0d5::checkpoint::place_next` x120; `0xb4710f..d0d5::checkpoint::load_next` x104; `0xb4710f..d0d5::checkpoint::return_next` x104

## `0xb97ae052c6e3da7864bfb4007ce95affcd09aeb1ee41eb1d237d5a48e03a5180`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 11,123 of 12,620 declaring txs failed (88.1%); 868 cancelled; sampled 30 failed
- distinct senders in sample: 5 (top sender 8/30)
- failure types: MOVE_ABORT 0x60ac9f..b0e1::p::pk code 0 x9; MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x5; MOVE_ABORT 0x000000..0002::balance::split code 2 x5; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x5
- shape: obfuscated bot contract (1-2 letter module/function names) x21; single-package swap x9
- most common Move calls: `0xdfd3bd..93a3::m::gz` x32; `0x1b2682..d0ca::m::go` x22; `0xc49a2e..1275::hub::ba` x19; `0x60ac9f..b0e1::p::qd` x17

## `0xa0b4fef70ccef039b94512d6384806979d4c201c5e12af9a4b0458454b80da35`

- object type `0x3492c874c1e3b3e2984e8c41b589e642d4d0a5d6459e5a9cfc2d52fd7c89c267::pool::Pool<0xa99b8952d4f7d947ea77fe0ecdcc9e5fc0bcab2841d6e2a5aa00c3044e5544b5::navx::NAVX,0x549e8b69270defbfafd4f94e17ec44cdbdd99820b33bda2278dea3b9a32d3f55::cert::CERT>`
- 345 of 392 declaring txs failed (88.0%); 1 cancelled; sampled 30 failed
- distinct senders in sample: 18 (top sender 6/30)
- failure types: MOVE_ABORT 0x000000..0002::balance::split code 2 x8; MOVE_ABORT 0xdfd3bd..93a3::m::gb code 101 x8; MOVE_ABORT 0xd4934f..2367::f::drdg code 1 x5; MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x3
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x15; obfuscated bot contract (1-2 letter module/function names) x9; single-package swap x6
- most common Move calls: `0xdfd3bd..93a3::m::gz` x22; `0xd07533..6e9c::pool::swap` x15; `0x276cc3..dacd::pool::calculate_swap_result` x14; `0x276cc3..dacd::pool::calculated_swap_result_amount_out` x14

## `0x4dff990843e0abd7db42256a2bd5fe299b5b88233b3c0a84fe4858ce871c9abf`

- object type `0x2c8d603bc51326b8c13cef9dd07031a408a48dddb541963357661df5d3204809::balance_manager::BalanceManager`
- 285 of 324 declaring txs failed (88.0%); 30 cancelled; sampled 30 failed
- distinct senders in sample: 1 (top sender 30/30)
- failure types: INSUFFICIENT_COIN_BALANCE x30
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x30
- most common Move calls: `0xcaf6ba..ec3a::pool::borrow_flashloan_base` x30; `0xcaf6ba..ec3a::balance_manager::withdraw` x30; `0xcaf6ba..ec3a::balance_manager::deposit` x30; `0xbf7915..87df::orderbook::new_quote_fill` x30

## `0xc7a5c80ac8f9f967d7c991488e3730c2b9bf2932a4ad86becf8331333ee1fd53`

- object type `0x3492c874c1e3b3e2984e8c41b589e642d4d0a5d6459e5a9cfc2d52fd7c89c267::pool::Pool<0x0041f9f9344cac094454cd574e333c4fdb132d7bcc9379bcd4aab485b2a63942::wbtc::WBTC,0xd30fb3f8914efdbeb7b8e85fae1d65dc584b44a1281f66737b92bb9f03a59d06::btc::BTC>`
- 1,385 of 1,578 declaring txs failed (87.8%); 96 cancelled; sampled 30 failed
- distinct senders in sample: 6 (top sender 12/30)
- failure types: MOVE_ABORT 0xb4710f..d0d5::checkpoint::settle code 0 x14; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x4; MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x4; MOVE_ABORT 0x000000..0002::balance::split code 2 x2
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x17; obfuscated bot contract (1-2 letter module/function names) x13
- most common Move calls: `0xb4710f..d0d5::checkpoint::take_next` x98; `0xb4710f..d0d5::checkpoint::place_next` x98; `0xb4710f..d0d5::checkpoint::load_next` x56; `0xb4710f..d0d5::checkpoint::return_next` x56

## `0xddb288a3c8d497920c532f4e6246bc11c1aeedda811108e065e423e1855d1760`

- object type `0x70285592c97965e811e0c6f98dccc3a9c2b4ad854b3594faab9597ada267b860::pool::Pool<0xf22da9a24ad027cccb5f2d496cbe91de953d363513db08a3a734d361c7c17503::LOFI::LOFI,0x0000000000000000000000000000000000000000000000000000000000000002::sui::SUI>`
- 403 of 460 declaring txs failed (87.6%); 9 cancelled; sampled 30 failed
- distinct senders in sample: 15 (top sender 6/30)
- failure types: MOVE_ABORT 0x1b2682..d0ca::m::z code 101 x6; MOVE_ABORT 0x000000..0002::balance::split code 2 x6; MOVE_ABORT 0x60ac9f..b0e1::p::pk code 0 x4; MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x4
- shape: obfuscated bot contract (1-2 letter module/function names) x18; arbitrage-shaped (flash swap or swaps on >= 2 packages) x11; opaque: 1-2 calls into one non-DEX-named package x1
- most common Move calls: `0xdfd3bd..93a3::m::gz` x23; `0x1b2682..d0ca::m::gm` x11; `0xdfd3bd..93a3::m::gc` x10; `0x276cc3..dacd::config::checked_package_version` x7

## `0x13e3e4324a37cec5f0a35b5f955108cf539290e76a952f1c5c6c4bbe1976dc4c`

- object type `0x5664f9d3fd82c84023870cfbda8ea84e14c8dd56ce557ad2116e0668581a682b::pool::Pool<0xd30fb3f8914efdbeb7b8e85fae1d65dc584b44a1281f66737b92bb9f03a59d06::btc::BTC,0xaafb102dd0902f5055cadecd687fb5b71ca82ef0e0285d90afde828ec58ca96b::btc::BTC>`
- 3,067 of 3,508 declaring txs failed (87.4%); 239 cancelled; sampled 30 failed
- distinct senders in sample: 6 (top sender 22/30)
- failure types: MOVE_ABORT 0xb4710f..d0d5::checkpoint::settle code 0 x16; INSUFFICIENT_GAS x8; MOVE_ABORT 0xf0a7f9..cbd8::m::ck code 101 x2; MOVE_ABORT 0xf6a6d2..4b1b::pool::swap_buy code 4000 x1
- shape: arbitrage-shaped (flash swap or swaps on >= 2 packages) x28; single-package swap x1; obfuscated bot contract (1-2 letter module/function names) x1
- most common Move calls: `0xb4710f..d0d5::checkpoint::take_next` x236; `0xb4710f..d0d5::checkpoint::place_next` x236; `0xb4710f..d0d5::checkpoint::load_next` x126; `0xb4710f..d0d5::checkpoint::return_next` x126

## `0xe745dcbeaa12dd00edd7aa27140f55fe871b22ba9c589cdb9f4862a0dd6341a8`

- object type `0x4fb1cf45dffd6230305f1d269dd1816678cc8e3ba0b747a813a556921219f261::pool::Pool<0xaf8c86aba8b39e0810207ddf276c58902b37c601ba57b30c1d9be5093d9f86b4::b_lofi::B_LOFI,0x1f6c075e031d3e380bfdacb09b44e8df76566e44f332025bafb6e2249bc9d5ec::b_sui::B_SUI,0x4fb1cf45dffd6230305f1d269dd1816678cc8e3ba0b747a813a556921219f261::cpmm::CpQuoter,0x1b6d0a0293debacd4d2384d55a69252695ab662cc16d70d21aa68bfbe8ced621::steamm_lp_blofi_bsui::STEAMM_LP_BLOFI_BSUI>`
- 264 of 302 declaring txs failed (87.4%); 1 cancelled; sampled 30 failed
- distinct senders in sample: 7 (top sender 10/30)
- failure types: MOVE_ABORT 0xdfd3bd..93a3::m::gz code 100 x9; MOVE_ABORT 0xf0a7f9..cbd8::m::gz code 100 x6; MOVE_ABORT 0x000000..0002::balance::split code 2 x5; MOVE_ABORT 0xdfd3bd..93a3::m::gc code 101 x3
- shape: obfuscated bot contract (1-2 letter module/function names) x19; arbitrage-shaped (flash swap or swaps on >= 2 packages) x10; single-package swap x1
- most common Move calls: `0xdfd3bd..93a3::m::gz` x34; `0x5f3b76..a826::pool::minimum_liquidity` x19; `0xdfd3bd..93a3::m::gc` x15; `0x276cc3..dacd::config::checked_package_version` x14

## Summary

| object | type | failed share | txs | main failure type | main shape | senders in sample |
|---|---|---|---|---|---|---|
| `0x81becf..0768` | pool::Pool | 100% | 230 | INSUFFICIENT_COIN_BALANCE (26/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (30/30) | 1 |
| `0xf9fd84..5726` | balance_manager::BalanceManager | 96% | 24,098 | MOVE_ABORT (30/30) | other (30/30) | 1 |
| `0x485304..0d49` | account::Account | 96% | 2,470 | MOVE_ABORT (30/30) | other (30/30) | 1 |
| `0x137702..5f0e` | balance_manager::BalanceManager | 95% | 1,428 | MOVE_ABORT (30/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (30/30) | 1 |
| `0x727592..3d08` | balance_manager::BalanceManager | 94% | 3,972 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (30/30) | 1 |
| `0x8763a9..73a4` | balance_manager::BalanceManager | 94% | 3,735 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (30/30) | 1 |
| `0x3359ee..ddd5` | pool::Pool | 91% | 888 | MOVE_ABORT (25/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (16/30) | 13 |
| `0x5a7dc2..ed20` | balance_manager::BalanceManager | 91% | 3,395 | MOVE_ABORT (29/30) | obfuscated bot contract (1-2 letter module/function names) (30/30) | 1 |
| `0xe5011c..da65` | balance_manager::BalanceManager | 91% | 548 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (29/30) | 5 |
| `0x151743..655f` | balance_manager::BalanceManager | 91% | 2,875 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (30/30) | 1 |
| `0x387991..47f9` | balance_manager::BalanceManager | 90% | 7,712 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (30/30) | 1 |
| `0xff8c47..51dd` | pool::Pool | 90% | 1,722 | MOVE_ABORT (28/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (20/30) | 9 |
| `0x137b65..44dc` | pool::Pool | 88% | 4,339 | MOVE_ABORT (26/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (25/30) | 7 |
| `0xb97ae0..5180` | balance_manager::BalanceManager | 88% | 12,620 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (21/30) | 5 |
| `0xa0b4fe..da35` | pool::Pool | 88% | 392 | MOVE_ABORT (30/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (15/30) | 18 |
| `0x4dff99..9abf` | balance_manager::BalanceManager | 88% | 324 | INSUFFICIENT_COIN_BALANCE (30/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (30/30) | 1 |
| `0xc7a5c8..fd53` | pool::Pool | 88% | 1,578 | MOVE_ABORT (28/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (17/30) | 6 |
| `0xddb288..1760` | pool::Pool | 88% | 460 | MOVE_ABORT (29/30) | obfuscated bot contract (1-2 letter module/function names) (18/30) | 15 |
| `0x13e3e4..dc4c` | pool::Pool | 87% | 3,508 | MOVE_ABORT (22/30) | arbitrage-shaped (flash swap or swaps on >= 2 packages) (28/30) | 6 |
| `0xe745dc..41a8` | pool::Pool | 87% | 302 | MOVE_ABORT (30/30) | obfuscated bot contract (1-2 letter module/function names) (19/30) | 7 |

All 600 sampled failed txs, by failure type: MOVE_ABORT 87%; INSUFFICIENT_COIN_BALANCE 11%; INSUFFICIENT_GAS 2%

By shape: obfuscated bot contract (1-2 letter module/function names) 47%; arbitrage-shaped (flash swap or swaps on >= 2 packages) 39%; other 10%; single-package swap 4%; opaque: 1-2 calls into one non-DEX-named package 0%
