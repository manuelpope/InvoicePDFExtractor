"""
Quick API smoke test
"""
import sys
import requests
from pathlib import Path

BASE_URL = "http://localhost:5000"
EXAMPLE_PDF = Path(__file__).parent / "example" / "283193-41-86128735012035.PDF"


def test_health():
    resp = requests.get(f"{BASE_URL}/health", timeout=10)
    print(f"Health: {resp.status_code} -> {resp.json()}")
    return resp.status_code == 200


def test_extract():
    if not EXAMPLE_PDF.exists():
        print(f"PDF not found: {EXAMPLE_PDF}")
        return False

    with open(EXAMPLE_PDF, 'rb') as f:
        resp = requests.post(
            f"{BASE_URL}/extract",
            files={'file': f},
            timeout=120
        )

    print(f"Extract: {resp.status_code}")
    data = resp.json()
    print(f"  success: {data.get('success')}")
    if data.get('success'):
        print(f"  invoice: {data.get('data', {}).get('invoice_number')}")
        print(f"  vendor: {data.get('data', {}).get('vendor', {}).get('name')}")
        print(f"  confidence: {data.get('confidence_score')}")
        return True
    else:
        print(f"  error: {data.get('error')}")
        return False


def main():
    print("=" * 50)
    print("API Smoke Test")
    print("=" * 50)

    print("\n[1/2] Testing health endpoint...")
    health_ok = test_health()

    print("\n[2/2] Testing extract endpoint...")
    if health_ok:
        extract_ok = test_extract()
    else:
        print("Skipping extract - server not healthy")
        extract_ok = False

    print("\n" + "=" * 50)
    if health_ok and extract_ok:
        print("ALL TESTS PASSED")
    else:
        print("SOME TESTS FAILED")
    print("=" * 50)


if __name__ == "__main__":
    main()