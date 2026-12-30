"""Step 1: download the Instacart sample, pinned to a fixed revision (~160 MB).

  python scripts/01_fetch.py

Instacart comes from a free copy on Hugging Face (the original is a Kaggle competition that needs
an account). The 578 MB file of past orders is read only up to PRIOR_BYTES with an HTTP range
request. The file is sorted by order id, and order ids are not in time order, so the first
bytes give an order-ID sample, not a time window.
"""
import requests

from common import RAW

# --- parameters -------------------------------------------------------------------------------
URL = ("https://huggingface.co/datasets/attik/Instacart-Market-Basket-Analysis/resolve/"
       "ff7fd3515d570a606635dfc263cf65216af57713/")
FILES = ["order_products__train.csv", "orders.csv", "products.csv", "aisles.csv",
         "departments.csv"]
PRIOR_FILE = "order_products__prior.csv"
PRIOR_BYTES = 25_000_000   # first ~25 MB of 578 MB: ~1.5 M rows, ~150 k past orders
# -----------------------------------------------------------------------------------------------


def download(url, dest, max_bytes=None):
    if dest.exists():
        print(f"  have {dest.name}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    headers = {"Range": f"bytes=0-{max_bytes - 1}"} if max_bytes else {}
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, headers=headers, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    if max_bytes:   # a range cuts the last line in half: drop it
        data = tmp.read_bytes()
        tmp.write_bytes(data[: data.rfind(b"\n") + 1])
    tmp.rename(dest)
    print(f"  got  {dest.name}  {dest.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    for name in FILES:
        download(URL + name, RAW / name)
    download(URL + PRIOR_FILE, RAW / "order_products__prior_head.csv", PRIOR_BYTES)
