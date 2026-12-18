# Spot-check list

## Declared but unused (successful)

- [EgqN3QgXgxpTuhkcasBNhaDzh8pWbYy7wp2oRxX6d8z1](https://suiscan.xyz/mainnet/tx/EgqN3QgXgxpTuhkcasBNhaDzh8pWbYy7wp2oRxX6d8z1) (checkpoint 351,932,849); object `0x98accf0e005744bebabb894f17972ab0b2ae0b415452f31a1ba7e4548edba43c`
- [7wEfrGoVckTX7qgh6PrSsTNRFjdSQwkpQnPrAKiWNcYh](https://suiscan.xyz/mainnet/tx/7wEfrGoVckTX7qgh6PrSsTNRFjdSQwkpQnPrAKiWNcYh) (checkpoint 351,932,849); object `0x705ac1ce9eafab73b885051e458c5b4d8480f44f709abf4cc297df1d20ec6581`
- [E3CSiMbzpFrMzyqWoFPVp6F3ucshQrkqjEewuj8aunuZ](https://suiscan.xyz/mainnet/tx/E3CSiMbzpFrMzyqWoFPVp6F3ucshQrkqjEewuj8aunuZ) (checkpoint 351,932,849); object `0xf948981b806057580f91622417534f491da5f61aeaf33d0ed8e69fd5691c95ce`
- [5UFDbQw6T6Aa472ENFJ3masdgqT1aBZXM8xKrXhkMDcu](https://suiscan.xyz/mainnet/tx/5UFDbQw6T6Aa472ENFJ3masdgqT1aBZXM8xKrXhkMDcu) (checkpoint 351,932,849); object `0x72f8ee23dfab05a39174309f51e4ac6718d029fc5b8ee52f8eba99bb1300bb49`

  What to look for: the object is listed as a shared, mutable input; in the effects / object changes it appears as mutated (new version), but its fields are identical before and after, and no child object under it changed. Open the object at the input and output versions to compare.

## Successful with real writes

- [Hcszsu6apfUVu1gytHTrkvoJpRLpNAoPcLe1zW8weAok](https://suiscan.xyz/mainnet/tx/Hcszsu6apfUVu1gytHTrkvoJpRLpNAoPcLe1zW8weAok) (checkpoint 351,932,849); object `0xd335e8aa19d6dc04273d77e364c936bad69db4905a4ab3b2733d644dd2b31e0a`
- [42KRcS2VCQs4vyAeax5GUpAZYSjAYfboHg2ZsLxLh59y](https://suiscan.xyz/mainnet/tx/42KRcS2VCQs4vyAeax5GUpAZYSjAYfboHg2ZsLxLh59y) (checkpoint 351,932,849); object `0xf0fbf4e657cf00f3bbe0f1858729ac8ad63684133644026285ac66dcaaafbfe8`

  What to look for: the same object is a mutable shared input and its fields (e.g. pool balances, sequence numbers) differ between the input and output versions, or a child (dynamic field) object under it changed.

## Congestion-cancelled (from window 2)

- [7RRpJZqqq362EFt6a6UG8jkXEY6T7ag297SWeiYKT8AB](https://suiscan.xyz/mainnet/tx/7RRpJZqqq362EFt6a6UG8jkXEY6T7ag297SWeiYKT8AB) (checkpoint 351,932,910); object `0x51e883ba7c0b566a26cbc8a94cd33eb0abd418a77cc1e60ad22fd9b1f29cd2ab`
  - status: EXECUTION_CANCELED_DUE_TO_CONSENSUS_OBJECT_CONGESTION; object named as congested: yes; Move calls: `0xdfd3bd..93a3::m::gc`, `0xed4ab6..52cd::m::go`, `0x276cc3..dacd::config::checked_package_version`, `0xdfd3bd..93a3::m::la`, `0xc49a2e..1275::hub::ba`, `0xdfd3bd..93a3::m::lra` ...
- [CforXn4HUTtCxZHYvWNu3m1gNw31cpew1q6sQFyitfpf](https://suiscan.xyz/mainnet/tx/CforXn4HUTtCxZHYvWNu3m1gNw31cpew1q6sQFyitfpf) (checkpoint 351,932,910); object `0xe05dafb5133bcffb8d59f4e12465dc0e9faeaa05e3e342a08fe135800e3e4407`
  - status: EXECUTION_CANCELED_DUE_TO_CONSENSUS_OBJECT_CONGESTION; object named as congested: yes; Move calls: `0xf0a7f9..cbd8::w::deepbook_borrow_flashloan_base`, `0xf0a7f9..cbd8::w::bolt_swap_buy`, `0x45c81d..b586::w::dipcoin_swap_y_for_x`, `0xf0a7f9..cbd8::m::gz`, `0xf0a7f9..cbd8::w::deepbook_return_flashloan_base`

  What to look for: status Failure, EXECUTION_CANCELED_DUE_TO_CONSENSUS_OBJECT_CONGESTION, with this object in the congested-objects list; nothing executed and no object contents changed.

## From the highest failed-share objects (>= 200 txs; 1 of 2 is 100% failed, the next-highest fills the rest)

- [25ahtQBPfctK4bneWgacwsCgbc3BXspZXrJpV2w9jnDW](https://suiscan.xyz/mainnet/tx/25ahtQBPfctK4bneWgacwsCgbc3BXspZXrJpV2w9jnDW) (checkpoint 351,943,905); object `0x81becf322abe1da712be6076c85161fe95d45c9380eaa0602b616fc0f0bc0768` (230 of 230 declaring txs failed, 100%)
  - status: INSUFFICIENT_COIN_BALANCE; Move calls: `0x260693..f084::pool::current_sqrt_price`, `0x260693..f084::pool::flash_swap`, `0xdae28a..c872::router::swap_exact_x_to_y_with_return`, `0xd07533..6e9c::pool::swap`, `0xd07533..6e9c::pool::swap`, `0x260693..f084::pool::swap_pay_amount` ...
- [8TDXfiDXYjoZ2VAwRdkaWcncJSnrVh5sttQ6iq1XoNi2](https://suiscan.xyz/mainnet/tx/8TDXfiDXYjoZ2VAwRdkaWcncJSnrVh5sttQ6iq1XoNi2) (checkpoint 351,932,861); object `0xf9fd84455c06287355a3aac71ac9d3ad47c24936c709f639fb7848bc2c965726` (23,236 of 24,098 declaring txs failed, 96%)
  - status: MOVE_ABORT 0x79fa20..3a87::validation::check_min_amount code 0; Move calls: `0x7432b4..4ff5::vault::withdraw`, `0xcaf6ba..ec3a::balance_manager::deposit`, `0xcaf6ba..ec3a::balance_manager::generate_proof_as_owner`, `0xcaf6ba..ec3a::pool::get_quantity_out_input_fee`, `0xcaf6ba..ec3a::pool::place_limit_order`, `0xcaf6ba..ec3a::balance_manager::withdraw_all` ...

  What to look for: status Failure of the type shown on each row (taken from the node, not assumed: e.g. INSUFFICIENT_COIN_BALANCE when a flash swap cannot be repaid, MOVE_ABORT with the aborting module); the object is a mutable shared input whose version was bumped but whose contents did not change, since a failed transaction reverts. failed_objects.md has the failure mix per object.

