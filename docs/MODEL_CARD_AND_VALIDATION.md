# Integrated model card and validation notes

## Integrated checkpoint

- Repository: `Xicor9/efficientnet-b0-ffpp-c23`
- Pinned revision: `21aebf2d1c8a7ba85eb61734884c50c877c38ea3`
- Architecture: TorchVision EfficientNet-B0 with a two-class output head
- Dataset stated by model author: FaceForensics++ C23
- Labels: index 0 = Real; index 1 = Fake
- Input: detected face crops resized to 224 × 224; RGB values scaled to [0, 1]
- Checkpoint filename: `efficientnet_b0_ffpp_c23.pth`
- Model repository: https://huggingface.co/Xicor9/efficientnet-b0-ffpp-c23

## Author-reported results (not independently reproduced in this repository)

| Evaluation level | Metric | Reported value |
|---|---|---:|
| Frame | ROC-AUC | 0.933 |
| Frame | Average precision | 0.898 |
| Frame | Accuracy | 0.852 |
| Frame | F1 | 0.843 |
| Video | ROC-AUC | 0.94+ |
| Video | Accuracy | 0.88+ |

These are statements from the upstream model card. They are not this project's measured results and should not be copied into a resume as our own evaluation.

## Licensing caution

The Hugging Face API metadata identifies the repository as MIT, while the model card text says the model is strictly for research and educational purposes and says users must comply with dataset and model licenses. Treat it as research/education-only until the author confirms the applicable terms in writing. FaceForensics++ has its own terms. Do not use this checkpoint in a commercial product without resolving those terms.

## Scope and limitations

- This model is for facial manipulation screening; it is not an all-purpose detector for AI-generated landscapes, documents, objects or arbitrary synthetic images.
- The model card says it is not intended for real-world forensic, biometric, surveillance or law-enforcement applications.
- The application uses OpenCV Haar frontal-face detection. Missed faces are not scored; false face detections can produce meaningless crops.
- Softmax outputs are uncalibrated scores. The 0.5 display threshold is only a demo threshold, not a validated decision threshold.
- A REAL-LIKE output does not prove authenticity. A FAKE-LIKE output does not prove manipulation.
- The model is trained on FF++ C23; cross-dataset performance may degrade on newer generators, social-media compression, different demographics, low resolution or out-of-distribution media.

## Reproducible local evaluation

Prepare a separate, labeled, leakage-controlled test dataset:

```text
evaluation_data/
  real/
    real_001.jpg
  fake/
    fake_001.jpg
```

Install requirements and run:

```bash
python scripts/evaluate_model.py --data evaluation_data --threshold 0.5
```

The script reports sample count, skipped images, accuracy, precision, recall, F1, ROC-AUC, average precision and confusion matrix. The script does not download or provide FaceForensics++ data. You must obtain datasets under their official terms.

For a defensible evaluation, split by original source video/identity before extracting frames, avoid near-duplicate leakage, keep all frames from one source in only one split, and include at least one external dataset (for example, Celeb-DF or DFDC) that was not used for training. Report dataset version, sample counts, class balance and preprocessing. Do not tune the threshold on the final test set.

## Research benchmark context

DeepfakeBench (Yan et al., NeurIPS 2023) explains why unified preprocessing and cross-dataset protocols matter: results can be misleading when input pipelines, splits and metrics differ. Reference: https://arxiv.org/abs/2307.01426 and https://github.com/SCLBD/DeepfakeBench.


## Integration details

- The checkpoint is downloaded by `huggingface_hub` at the pinned revision.
- At load time, AuthentiCam computes and records the local checkpoint SHA-256 in model results.
- Inference uses 224×224 RGB tensors scaled to [0,1], matching the minimal preprocessing shown in the upstream model card.
- Haar cascade detections are expanded slightly before crop resize. This detection/cropping pipeline may differ from the training pipeline and is a known validation risk.
- Video mode samples up to 24 frames uniformly over the clip and applies the same face-crop model.
