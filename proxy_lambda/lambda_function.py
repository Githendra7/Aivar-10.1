import json
import boto3
import os
import time
import yaml
import traceback

dynamodb = boto3.resource('dynamodb')
policy_table = dynamodb.Table(os.environ.get('TABLE_NAME', 'AgentPolicies'))
bedrock = boto3.client('bedrock-runtime', region_name=os.environ.get('AWS_REGION', 'us-east-1'))

def check_pii_with_llm(text):
    prompt = f"Does the following text contain Personally Identifiable Information (PII) such as SSN, credit card numbers, or phone numbers? Answer ONLY with 'YES' or 'NO'.\n\nText: {text}"
    try:
        response = bedrock.invoke_model(
            modelId="amazon.titan-text-lite-v1",
            body=json.dumps({
                "inputText": prompt,
                "textGenerationConfig": {"maxTokenCount": 10, "temperature": 0}
            })
        )
        response_body = json.loads(response.get('body').read())
        answer = response_body['results'][0]['outputText'].strip().upper()
        return "YES" in answer
    except Exception as e:
        print(f"LLM Error: {e}")
        return False 

def lambda_handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        agent_id = body.get('agent_id')
        action = body.get('action')
        ctx = body.get('context', {})
        timestamp = str(int(time.time()))

        tracker_resp = policy_table.get_item(Key={'entity_id': f'tracker#{agent_id}', 'version': 'active'})
        active_sha = tracker_resp.get('Item', {}).get('current_sha')
        
        if not active_sha:
            decision, reason = "BLOCK", "No active policy tracker found. Please register a policy first."
        else:
            policy_resp = policy_table.get_item(Key={'entity_id': f'policy#{agent_id}', 'version': active_sha})
            if 'Item' not in policy_resp or 'policy_content' not in policy_resp['Item']:
                decision, reason = "BLOCK", "No policy content found for active SHA"
            else:
                policy = yaml.safe_load(policy_resp['Item']['policy_content'])
                allowed_tools = [t['name'] for t in policy.get('allowed_tools', [])]
                
                if action not in allowed_tools:
                    decision, reason = "BLOCK", f"Action '{action}' not in allowed tools"
                else:
                    decision, reason = "ALLOW", "Passed all checks"
                    guardrails = [g['id'] for g in policy.get('guardrail_rules', []) if g['action'] == 'block']
                    if 'block_pii' in guardrails and ctx.get('data'):
                        if check_pii_with_llm(str(ctx['data'])):
                            decision, reason = "BLOCK", "PII detected by LLM guardrail"

        policy_table.put_item(Item={
            'entity_id': f'audit#{agent_id}',
            'version': timestamp,
            'action': action,
            'decision': decision,
            'reason': reason
        })

        return {'statusCode': 200, 'body': json.dumps({'decision': decision, 'reason': reason})}
    except Exception as e:
        print(f"CRITICAL ERROR: {str(e)}")
        print(traceback.format_exc())
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}
