def validate_schema(data, schema):
    for key, expected_type in schema.items():
        if key not in data:
            raise ValueError(f"Missing key: {key}")
        if not isinstance(data[key], expected_type):
            raise TypeError(f"{key} should be {expected_type}")
    return True