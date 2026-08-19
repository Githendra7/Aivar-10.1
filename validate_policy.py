import sys
import yaml
import json
from jsonschema import validate, ValidationError

def main():
    schema_path = "policy_schema.json"
    policy_path = "policy.yaml"

    # Load Schema
    try:
        with open(schema_path, 'r') as f:
            schema = json.load(f)
    except Exception as e:
        print(f"❌ Error loading schema: {e}")
        sys.exit(1)

    # Load Policy YAML
    try:
        with open(policy_path, 'r') as f:
            policy = yaml.safe_load(f)
    except Exception as e:
        print(f"❌ Error loading policy YAML: {e}")
        sys.exit(1)

    # Validate
    try:
        validate(instance=policy, schema=schema)
        print("✅ Policy validation successful! All required fields are present and valid.")
        sys.exit(0) # Exit code 0 means success in CI/CD
    except ValidationError as e:
        print(f"❌ Policy validation failed!")
        # Extract the exact path of the error for easy debugging
        error_path = '/'.join(map(str, e.absolute_path)) if e.absolute_path else 'Root'
        print(f"📍 Error in field: {error_path}")
        print(f"💬 Message: {e.message}")
        sys.exit(1) # Exit code 1 means failure in CI/CD

if __name__ == "__main__":
    main()