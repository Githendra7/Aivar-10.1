import boto3
import requests

# 1. Find the Registry API URL dynamically using boto3
# (Make sure 'us-east-1' matches your AWS region!)
apigateway = boto3.client('apigatewayv2', region_name='us-east-1')
apis = apigateway.get_apis()['Items']
api_id = next((api['ApiId'] for api in apis if api['Name'] == 'PolicyRegistryAPI'), None)

if not api_id:
    print("❌ Error: PolicyRegistryAPI not found in AWS! Did it deploy correctly?")
else:
    url = f"https://{api_id}.execute-api.us-east-1.amazonaws.com/policies"
    print(f"🚀 Sending policy to: {url}")

    # 2. Read the policy.yaml file
    with open('policy.yaml', 'r') as f:
        policy_content = f.read()

    # 3. Send the POST request (Python handles the JSON encoding perfectly)
    payload = {
        "agent_id": "customer-support-agent-v1",
        "commit_sha": "local-test-seed-123",
        "policy_content": policy_content
    }
    
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
