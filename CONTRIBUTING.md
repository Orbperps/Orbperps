# Contributing to Orbperps

PRs welcome.

## Setup
```bash
git clone https://github.com/Orbperps/Orbperps.git
cd Orbperps && cp .env.example .env
npm run setup
```

## Tests
```bash
pytest tests/ -v
```
Fully unit-tested with no API keys and no GPU required. The tensor primitive, liquidation map,
and cascade model are covered.

## GPU development
```bash
pip install -e "backend[gpu]"   # pulls torch; the cascade pass then runs on CUDA
```

## Branches
`feature/`, `hotfix/`, `chore/`

## Commits
Conventional: `feat:`, `fix:`, `chore:`, `docs:`

## Roadmap
- Real per-position liquidation data via on-chain indexer (replace the modeled distribution)
- Trained cascade model on labeled historical liquidation events
- Cross-market contagion (one market's cascade pulling correlated markets)
- WebSocket live Orb + forecast updates per block
- Backtest harness against historical cascades
