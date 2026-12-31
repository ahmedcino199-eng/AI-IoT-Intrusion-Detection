# ML handover log (branch feature/model-training)

## Decisions
- Primary task: 34 labels. The 8 families are derived from the predicted label.
- Test set: the existing one. Used once, after model selection.
- Validation: 5% of training rows, stratified by Label, seed 42.
- All models share one training sample (at most 100,000 rows per label).
- Selection metric: validation macro-F1.
- Feature sets: with_number, without_number (both required). no_window dropped: window size stays guessable (99.4%).
- src/preprocessing/preprocess.py is an older pipeline and is not used.

## Status
- [x] Repository audit (main at ddaf60a)
- [x] Phase 1: data check passed on real data (16,560,841 train, 4,140,209 test rows)
- [x] Phase 2: XGBoost without class weights is best (validation macro-F1 0.6448 with Number, 0.6420 without)
- [x] Phase 3: chosen config more_data (300,000 rows per label, depth 8); validation macro-F1 0.6525 with Number, 0.6505 without; models about 140 MB (keep on Drive, not Git)
- [x] Phase 4: test macro-F1 0.649 with Number, 0.647 without; accuracy 79.1%; benign false alarms 16.8%; attacks labelled benign 0.65%
- [x] Phase 5: predict.py done; 13 tests passed in Colab
- [ ] Phase 6: report and docs written; pull request to open
