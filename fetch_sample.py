"""Optional public reference recording. Never committed or served for download."""

from urllib.request import urlopen
from pathlib import Path
from hashlib import sha256

URL = "https://physionet.org/files/eegmmidb/1.0.0/S001/S001R01.edf"
DIGEST = "4743b736131a7e147c150e8b37711029b6cda5e356c4b3e8261a03cdcaaf8b0c"
if __name__ == "__main__":
    with urlopen(URL, timeout=60) as response:
        data = response.read(1275937)
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected reference file")
    Path("S001R01.edf").write_bytes(data)
