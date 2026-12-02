import argparse
import json
from authenticam.deepfake_model import load_deepfake_model
from authenticam.evaluation import evaluate_labeled_folders

parser = argparse.ArgumentParser(description="Evaluate AuthentiCam on a labeled, independent image holdout.")
parser.add_argument("--data", required=True, help="Folder containing real/ and fake/ subfolders")
parser.add_argument("--threshold", type=float, default=0.5, help="Demo threshold; not an operationally validated threshold")
args = parser.parse_args()
if not 0.0 <= args.threshold <= 1.0:
    parser.error("--threshold must be between 0 and 1")
model, device = load_deepfake_model()
metrics, skipped = evaluate_labeled_folders(args.data, model, device, threshold=args.threshold)
print(json.dumps({"metrics": metrics, "skipped": skipped}, indent=2))
