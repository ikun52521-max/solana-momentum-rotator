# solana-momentum-rotator

[![make.fun](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/ikun52521-max/solana-momentum-rotator/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/ikun52521-max/solana-momentum-rotator/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333)

Deterministic paper-trading bot for hourly Solana bars: every 6 bars it
ranks the universe by volatility-adjusted 18-bar momentum, holds the
top four with positive raw momentum at up to 24% of equity each, sells
whatever drops out, and exits any position 7% below its highest close
since entry. Python standard library only; the bars-replay shim in
`vendor/` is the kit's own SDK file.

Run: `python3 main.py` (speaks agent-fun/bars-replay/v1 on stdin/stdout)
