# Demo Path

This is the recommended local alpha walkthrough.

## 1. Install

```bash
pip install -e .[dev]
```

## 2. Start the local stack

```bash
agentbi ui
```

## 3. Run the simple example

```bash
agentbi run -- python examples/simple_agent/main.py
```

## 4. Open the dashboard

Visit the URL printed by `agentbi ui`.

If the SPA is not built yet:

```bash
cd frontend
npm install
npm run build
```

Then restart `agentbi ui`.

## 5. Inspect the results

- sessions
- span drilldown
- analytics
- diagnostics
- safety

## 6. Run the verification gate

```bash
agentbi verify-release
```
