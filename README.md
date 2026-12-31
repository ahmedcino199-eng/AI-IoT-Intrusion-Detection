# AI-IoT-Intrusion-Detection
AI-Based IoT Intrusion Detection System using Machine Learning

## Data preparation (Student 1)
See [README_data_pipeline.md](README_data_pipeline.md) for the dataset preparation pipeline, the saved preprocessing and the handover notes.

## Download the Trained Model

The trained XGBoost model is distributed separately from the source code because of its large file size.

1. Visit the [Model Release v1.0.0](https://github.com/ahmedcino199-eng/AI-IoT-Intrusion-Detection/releases/tag/v1.0.0).
2. Download `xgb_without_number.ubj` from Assets.
3. Place the downloaded file inside the `models/` directory.

Make sure the following files are present:

- `models/xgb_without_number.ubj`
- `models/xgb_without_number.json`
- `models/preprocessor.joblib`