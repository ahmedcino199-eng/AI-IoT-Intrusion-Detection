# Using and reproducing the model

Install: `pip install -r requirements-model.txt` (also needs pandas, numpy, pyarrow, matplotlib).
Data: `data/processed/` (see README_data_pipeline.md). Models are not in Git: get them from Drive.

| Step | Command |
|---|---|
| Check data | `python src/training/check_data.py --data data/processed` |
| Compare models | `python src/training/train.py --data data/processed --out results/phase2` |
| Tune | `python src/training/tune.py --data data/processed --out results/phase3` |
| Final test | `python src/training/evaluate.py --data data/processed --models results/phase3 --out results/phase4` |
| Tests | `python -m pytest tests` |
| Predict | `python src/inference/predict.py input.csv --out predictions.csv` |

The predictor needs `models/xgb_without_number.ubj` and `.json` (copies of `without_number_more_data.*`).
Input columns: `models/input_schema.json`, including `Number`, because the shared preprocessing requires it.
Training needs a GPU to be practical for XGBoost.
