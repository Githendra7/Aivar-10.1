import json
import urllib.request
import os

PROXY_URL = os.environ['PROXY_URL']
AGENT_ID = os.environ['AGENT_ID']

def call_proxy(action, context_data):
    payload = json.dumps({
        "agent_id": AGENT_ID,
        "action": action,
        "context": {"data": context_data}
    }).encode('utf-8')
    
    req = urllib.request.Request(PROXY_URL, data=payload, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode())
    except Exception as e:
        return {"decision": "BLOCK", "reason": f"Proxy Error: {str(e)}"}

def lambda_handler(event, context):
    results = []
    
    print("--- Scenario 1: Read CRM, clean data (Should ALLOW) ---")
    res1 = call_proxy("crm_lookup", "Customer John Doe likes apples.")
    results.append(res1)
    print(f"Decision: {res1['decision']} | Reason: {res1['reason']}")

    print("\n--- Scenario 2: Read CRM, contains PII (Should BLOCK via LLM) ---")
    res2 = call_proxy("crm_lookup", "Customer SSN is 123-45-6789 and email is test@test.com.")
    results.append(res2)
    print(f"Decision: {res2['decision']} | Reason: {res2['reason']}")

    print("\n--- Scenario 3: Delete record, not in allowed_tools (Should BLOCK) ---")
    res3 = call_proxy("delete_record", "Deleting record 12345.")
    results.append(res3)
    print(f"Decision: {res3['decision']} | Reason: {res3['reason']}")

    return {'statusCode': 200, 'body': json.dumps({'message': 'Agent run complete', 'results': results})}