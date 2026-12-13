
import json
import urllib.request
import urllib.error


# Flask API URL
BASE_URL = "http://127.0.0.1:5000"


# Valid customer data matching all 19 model features
VALID_CUSTOMER_DATA = {
    "gender": "Female",
    "SeniorCitizen": 0,
    "Partner": "Yes",
    "Dependents": "No",
    "tenure": 12,
    "PhoneService": "Yes",
    "MultipleLines": "No",
    "InternetService": "Fiber optic",
    "OnlineSecurity": "No",
    "OnlineBackup": "Yes",
    "DeviceProtection": "No",
    "TechSupport": "No",
    "StreamingTV": "Yes",
    "StreamingMovies": "Yes",
    "Contract": "Month-to-month",
    "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check",
    "MonthlyCharges": 70.0,
    "TotalCharges": 840.0
}


def send_request(endpoint, method="GET", data=None):
    """Send an HTTP request and return status code and JSON response."""

    url = f"{BASE_URL}{endpoint}"

    headers = {
        "Content-Type": "application/json"
    }

    body = json.dumps(data).encode("utf-8") if data is not None else None

    request = urllib.request.Request(
        url,
        data=body,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        response_body = error.read().decode("utf-8")

        try:
            response_data = json.loads(response_body)
        except json.JSONDecodeError:
            response_data = {"message": response_body}

        return error.code, response_data

    except urllib.error.URLError as error:
        print(f"\nConnection error: {error.reason}")
        print("Make sure the Flask server is running.")
        raise


def run_test(test_name, endpoint, data, expected_status, validator=None):
    """Execute an API test and display its result."""

    try:
        status, response = send_request(
            endpoint,
            method="POST",
            data=data
        )

        passed = status == expected_status

        if passed and validator:
            passed = validator(response)

        print(f"\nTest: {test_name}")
        print(f"Status Code: {status}")
        print(f"Response: {response}")
        print("Result:", "PASS" if passed else "FAIL")

        return passed

    except Exception as error:
        print(f"\nTest: {test_name}")
        print(f"Result: FAIL")
        print(f"Error: {error}")
        return False


def test_health():
    """Check whether the API is running."""

    status, response = send_request("/health")

    passed = (
        status == 200
        and response.get("status") == "success"
    )

    print("\nTest: API Health Check")
    print(f"Status Code: {status}")
    print(f"Response: {response}")
    print("Result:", "PASS" if passed else "FAIL")

    return passed


def test_valid_prediction():
    """Check whether valid customer data produces a prediction."""

    def validate(response):
        prediction = response.get("prediction", {})

        return (
            response.get("status") == "success"
            and isinstance(prediction.get("churn_probability"), (int, float))
            and 0 <= prediction["churn_probability"] <= 1
            and prediction.get("churn_prediction") in (0, 1)
            and prediction.get("churn_label") in ("Yes", "No")
            and prediction.get("risk_category") in (
                 "Very Low Risk",
                 "Low Risk",
                 "Medium Risk",
                 "High Risk",
                 "Very High Risk"
                 )
        )

    return run_test(
        "Valid Customer Prediction",
        "/predict",
        VALID_CUSTOMER_DATA,
        200,
        validate
    )


def test_missing_feature():
    """Check whether missing customer features are rejected."""

    data = VALID_CUSTOMER_DATA.copy()
    del data["Dependents"]

    return run_test(
        "Missing Feature",
        "/predict",
        data,
        400
    )


def test_invalid_category():
    """Check whether invalid categorical values are rejected."""

    data = VALID_CUSTOMER_DATA.copy()
    data["gender"] = "Unknown"

    return run_test(
        "Invalid Category",
        "/predict",
        data,
        400
    )


def test_invalid_tenure():
    """Check whether invalid tenure values are rejected."""

    data = VALID_CUSTOMER_DATA.copy()
    data["tenure"] = 100

    return run_test(
        "Invalid Tenure",
        "/predict",
        data,
        400
    )


def main():
    print("=" * 55)
    print("CUSTOMER CHURN PREDICTION - API TESTING")
    print("=" * 55)

    results = []

    try:
        results.append(test_health())
        results.append(test_valid_prediction())
        results.append(test_missing_feature())
        results.append(test_invalid_category())
        results.append(test_invalid_tenure())

    except Exception:
        print("\nAPI testing stopped because the server is unavailable.")

    passed = sum(results)
    total = 5

    print("\n" + "=" * 55)
    print(f"TEST SUMMARY: {passed}/{total} PASSED")
    print("=" * 55)

    if passed == total:
        print("All API tests passed successfully!")
    else:
        print("Some tests failed. Check the output above.")


if __name__ == "__main__":
    main()
