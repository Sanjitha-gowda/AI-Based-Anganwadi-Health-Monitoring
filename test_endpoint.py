#!/usr/bin/env python3
import requests
import json

token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwicm9sZSI6IndvcmtlciIsImFuZ2Fud2FkaV9udW1iZXIiOiJDMTAwIn0.ByuLDQz3R1Ik-Y8ywCAi-3M3P4-R8u-X0Y5AJ5mj9V0'

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

data = {
    'name': 'Test Child Name Updated',
    'dob': '2020-05-15',
    'gender': 'Female'
}

try:
    print('Testing PUT /workers/children/5/personal-details...')
    resp = requests.put('http://127.0.0.1:5000/workers/children/5/personal-details', headers=headers, json=data, timeout=5)
    print(f'Status Code: {resp.status_code}')
    print(f'Response: {resp.text}')
    print()
    if resp.ok:
        print('✅ SUCCESS: Endpoint is working!')
    else:
        print('❌ FAILED: Got non-200 status code')
except requests.exceptions.ConnectionError as e:
    print(f'❌ ERROR: Cannot connect to server - {e}')
except Exception as e:
    print(f'❌ ERROR: {e}')
