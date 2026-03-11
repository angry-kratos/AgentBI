"""Quick seed script targeting port 8001."""
import sys, os, time
sys.path.insert(0, '.')
os.environ['PYTHONPATH'] = '.'

import seed_data
import requests

seed_data.API = 'http://localhost:8001'

print('=== Seeding Sessions ===')
sids = []
for i in range(6):
    s = seed_data.seed_rich_session(
        session_offset_hours=i*2,
        model_pref=seed_data.MODELS[i % 5],
        agent_pref=seed_data.AGENTS[i % 5],
    )
    sids.append(s)
    print(f'  + Healthy: {s[:8]}')

for i in range(2):
    s = seed_data.seed_anomalous_session()
    sids.append(s)
    print(f'  + Anomalous: {s[:8]}')

# Run diagnosis on last 2
print('\n=== Running Diagnosis ===')
for s in sids[-2:]:
    seed_data.run_diagnosis(s)

# Verify
print('\n=== Checking Stats ===')
st = requests.get('http://localhost:8001/v1/stats').json()
print(f'  Sessions: {st.get("total_sessions", 0)}')
print(f'  Tokens:   {st.get("total_tokens", 0)}')
print(f'  Cost:     ${st.get("total_cost", 0)}')
print(f'  Anomalies: {st.get("anomaly_count", 0)}')

print('\n=== Checking Analytics ===')
an = requests.get('http://localhost:8001/v1/analytics?scope=global').json()
print(f'  Models: {len(an.get("cost_by_model", []))}')
print(f'  Agents: {len(an.get("cost_by_agent", []))}')

print('\nDone!')
