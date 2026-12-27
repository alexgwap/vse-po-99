import http.client
import json
import os
import time


def main() -> None:
    bucket = os.environ.get("S3_BUCKET", "photos")
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": "*",
                "Action": "s3:GetObject",
                "Resource": f"arn:aws:s3:::{bucket}/menu/*",
            }
        ],
    }
    for attempt in range(60):
        client = http.client.HTTPConnection("moto", 5000, timeout=1)
        try:
            client.request("PUT", f"/{bucket}")
            with client.getresponse() as response:
                if response.status != 200:
                    raise RuntimeError(f"Moto bucket creation: HTTP {response.status}")
            client.request("PUT", f"/{bucket}?policy", json.dumps(policy))
            with client.getresponse() as response:
                if response.status not in (200, 204):
                    raise RuntimeError(f"Moto bucket policy: HTTP {response.status}")
            return
        except OSError:
            if attempt == 59:
                raise
            time.sleep(0.5)
        finally:
            client.close()


if __name__ == "__main__":
    main()
