# SmartStock analytics package

Install from the backend with `python -m pip install -r requirements-dev.txt`, or
install independently from the repository root with `python -m pip install -e ./ml`.
The package has no FastAPI, database, environment or network dependencies.

```text
src/smartstock_ml/
  technical_indicators.py          SMA, EMA, RSI, MACD and indicator series
  inference/technical_signal.py   deterministic directional rules and scenarios
  inference/stock_comparison.py   pure scoring of caller-supplied stock data
  backtesting/engine.py           strategy execution, costs and result metrics
tests/                           independent numerical regression tests
```

Backend services fetch and validate market data, call this package, and persist
results. ORM/database models belong in `backend/app/models/`; analytical models
belong here. These are rule-based models, not trained ML. There are no trained
artifacts or validated forecast-accuracy claims. Add training, evaluation and
versioned artifacts only when they are implemented; do not create empty folders
that imply completed features.

Run the independent tests with `python -m pytest ml/tests -q` from the root.
See [feature inventory](../docs/features.md) and [developer guide](../docs/development.md).
