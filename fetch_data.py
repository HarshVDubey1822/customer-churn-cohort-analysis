"""Download the public dataset used by this project.

Dataset: IBM Telco Customer Churn (7,043 customers, 21 columns).
Copy used: https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv
Published by IBM in its telco-customer-churn-on-icp4d code pattern (repository licence: Apache-2.0).
"""
import hashlib
import pathlib
import urllib.request

URL = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
DEST = pathlib.Path(__file__).resolve().parent / "data" / "Telco-Customer-Churn.csv"


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    if not DEST.exists():
        print("downloading", URL)
        urllib.request.urlretrieve(URL, DEST)
    raw = DEST.read_bytes()
    print("file  :", DEST)
    print("bytes :", len(raw))
    print("sha256:", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
