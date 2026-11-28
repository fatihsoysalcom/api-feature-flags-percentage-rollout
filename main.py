import random
import hashlib # For a more realistic user-consistent rollout (though random.random is used for demo effect)

# --- Feature Flag Configuration ---
# In a real-world API, this configuration would typically be managed by a
# dedicated feature flag service (e.g., LaunchDarkly, Split.io) or a
# remote configuration system, allowing dynamic updates without code redeployment.
FEATURE_FLAGS = {
    "import_support_v2": { # Naming the feature flag related to "import support"
        "enabled": True,   # Master switch: Is the feature globally available to *any* user?
        "rollout_percentage": 30 # Percentage of users for whom the feature is active
                                 # (if 'enabled' is True).
    }
}

def is_feature_enabled(feature_name: str, user_id: str) -> bool:
    """
    Determines if a feature is enabled for a given user based on its configuration
    and percentage rollout.
    """
    feature_config = FEATURE_FLAGS.get(feature_name)
    if not feature_config:
        # Feature not configured, treat as disabled
        return False

    # 1. Check the global 'enabled' state for the feature
    if not feature_config.get("enabled", False):
        return False

    # 2. Apply percentage rollout if the feature is globally enabled
    rollout_percentage = feature_config.get("rollout_percentage", 0)

    if rollout_percentage >= 100:
        return True # Feature is 100% rolled out, always enabled

    if rollout_percentage <= 0:
        return False # Feature is 0% rolled out, always disabled

    # For demonstration purposes, we use random.random() to show the *effect*
    # of percentage rollout over multiple requests. This means each call
    # might yield a different result for the same user.
    #
    # In a real API, for a consistent user experience, you would typically
    # use a deterministic method based on the user_id (e.g., hashing)
    # to ensure the same user consistently gets the same feature state:
    #
    # user_hash = int(hashlib.sha256(user_id.encode()).hexdigest(), 16) % 100
    # return user_hash < rollout_percentage
    
    return random.random() * 100 < rollout_percentage

# --- API Simulation ---
def handle_api_request(user_id: str, request_payload: dict) -> dict:
    """
    Simulates an API endpoint that processes data.
    It conditionally uses a new 'import support' feature based on feature flags.
    """
    response = {
        "user_id": user_id,
        "status": "success",
        "message": "Data processed successfully.",
        "processed_data": {}
    }

    # Decide whether to use the new 'import_support_v2' feature
    if is_feature_enabled("import_support_v2", user_id):
        # --- New Feature: Advanced Import Support (v2) ---
        response["feature_path"] = "new_import_support_v2"
        if "data_to_import" in request_payload:
            imported_items = request_payload["data_to_import"]
            # Simulate advanced data import logic (e.g., validation, transformation)
            response["processed_data"]["imported_count"] = len(imported_items)
            response["processed_data"]["imported_summary"] = f"Successfully imported {len(imported_items)} items via v2."
            # In a real scenario, you'd store or further process imported_items
        else:
            response["status"] = "error"
            response["message"] = "New import support enabled, but 'data_to_import' is missing in payload."
            response["processed_data"]["detail"] = "Requires 'data_to_import' for v2 processing."
    else:
        # --- Old / Default Data Processing Logic ---
        response["feature_path"] = "default_data_processing"
        default_data = request_payload.get("legacy_data", "No legacy data provided.")
        # Simulate existing, less advanced data processing
        response["processed_data"]["default_summary"] = f"Processed with default logic: '{default_data}'."
        response["processed_data"]["detail"] = "New import feature not enabled for this request."

    return response

# --- Demonstration ---
if __name__ == "__main__":
    print("--- API Feature Flags and Percentage Rollout Demo ---")
    print(f"Feature 'import_support_v2' global enabled: {FEATURE_FLAGS['import_support_v2']['enabled']}")
    print(f"Rollout percentage for 'import_support_v2': {FEATURE_FLAGS['import_support_v2']['rollout_percentage']}%")
    print("-" * 70)

    # Scenario 1: Feature is globally OFF
    print("\nScenario 1: 'import_support_v2' is globally OFF.")
    # Temporarily override for demo
    original_enabled_state = FEATURE_FLAGS['import_support_v2']['enabled']
    FEATURE_FLAGS['import_support_v2']['enabled'] = False
    for i in range(3):
        user = f"test_user_{i+1}"
        payload = {"legacy_data": f"old_item_{i+1}", "data_to_import": [f"new_item_{i+1}a"]}
        result = handle_api_request(user, payload)
        print(f"User '{user}': Path: {result['feature_path']}, Status: {result['status']}")
        assert result['feature_path'] == "default_data_processing"
    FEATURE_FLAGS['import_support_v2']['enabled'] = original_enabled_state # Restore

    # Scenario 2: Feature is globally ON, with percentage rollout (e.g., 30%)
    print("\nScenario 2: 'import_support_v2' is ON, with 30% rollout.")
    FEATURE_FLAGS['import_support_v2']['enabled'] = True
    FEATURE_FLAGS['import_support_v2']['rollout_percentage'] = 30 # Set to 30%
    
    enabled_count = 0
    total_requests = 15 # More requests to better observe the percentage effect
    for i in range(total_requests):
        user = f"user_{i+1}"
        payload = {"legacy_data": f"old_data_{i+1}", "data_to_import": [f"new_data_{i+1}a", f"new_data_{i+1}b"]}
        result = handle_api_request(user, payload)
        print(f"User '{user}': Path: {result['feature_path']}")
        if result['feature_path'] == "new_import_support_v2":
            enabled_count += 1
    print(f"\nSummary: Out of {total_requests} requests, 'new_import_support_v2' was used {enabled_count} times.")
    print(f"(Expected around {total_requests * (FEATURE_FLAGS['import_support_v2']['rollout_percentage']/100):.1f} times due to {FEATURE_FLAGS['import_support_v2']['rollout_percentage']}% rollout)")

    # Scenario 3: Feature is globally ON, with 100% rollout
    print("\nScenario 3: 'import_support_v2' is ON, with 100% rollout.")
    FEATURE_FLAGS['import_support_v2']['enabled'] = True
    FEATURE_FLAGS['import_support_v2']['rollout_percentage'] = 100 # Set to 100%
    for i in range(3):
        user = f"final_user_{i+1}"
        payload = {"legacy_data": f"old_final_{i+1}", "data_to_import": [f"new_final_{i+1}a"]}
        result = handle_api_request(user, payload)
        print(f"User '{user}': Path: {result['feature_path']}, Status: {result['status']}")
        assert result['feature_path'] == "new_import_support_v2"
        assert result['status'] == "success"

    # Scenario 4: Feature is ON (100% rollout), but payload is missing required data for the new feature
    print("\nScenario 4: 'import_support_v2' is ON (100% rollout), but 'data_to_import' is missing in payload.")
    FEATURE_FLAGS['import_support_v2']['enabled'] = True
    FEATURE_FLAGS['import_support_v2']['rollout_percentage'] = 100
    user = "user_missing_data"
    payload = {"legacy_data": "some_old_data"} # Missing "data_to_import"
    result = handle_api_request(user, payload)
    print(f"User '{user}': Path: {result['feature_path']}, Status: {result['status']}, Message: {result['message']}")
    assert result['feature_path'] == "new_import_support_v2" # Still tried to use the new feature path
    assert result['status'] == "error"
    assert "missing in payload" in result['message']
