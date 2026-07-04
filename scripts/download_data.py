"""Download the REAL Olist Brazilian e-commerce dataset (~100K orders, 2016-2018).

Two options (run on your own machine with internet access):

1. Kaggle (original source, requires ~/.kaggle/kaggle.json):
     pip install kaggle
     python scripts/download_data.py --source kaggle

2. Hugging Face mirror (no account needed):
     pip install huggingface_hub
     python scripts/download_data.py --source hf

License note: the Olist dataset is CC BY-NC-SA 4.0 (non-commercial).
"""
import argparse
import os
import shutil

FILES = [
    "olist_customers_dataset.csv", "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv", "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv", "olist_products_dataset.csv",
    "olist_sellers_dataset.csv", "product_category_name_translation.csv",
]

def from_kaggle(out):
    import subprocess
    subprocess.check_call([
        "kaggle", "datasets", "download", "-d", "olistbr/brazilian-ecommerce",
        "-p", out, "--unzip",
    ])

def from_hf(out):
    from huggingface_hub import hf_hub_download
    for f in FILES:
        p = hf_hub_download(repo_id="aviahYadler/Olist_Ecommerce_Dataset",
                            filename=f, repo_type="dataset")
        shutil.copy(p, os.path.join(out, f))
        print("downloaded", f)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["kaggle", "hf"], default="hf")
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    (from_kaggle if args.source == "kaggle" else from_hf)(args.out)
    print("done - now run: make load && make build")
