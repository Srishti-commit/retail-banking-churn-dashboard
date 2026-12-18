# Retail Banking Customer Churn Dashboard

## Run locally
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Run `pip install -r requirements.txt`.
4. Run `streamlit run app.py`.
5. Open the local URL printed by Streamlit (usually http://localhost:8501).

The app loads `scored_customer_predictions.xlsx` from the same folder by default. You can also upload a replacement `.xlsx` or `.csv` from the sidebar.

## Publish a public Streamlit URL
This folder is deploy-ready for Streamlit Community Cloud:
1. Create a GitHub repository and upload `app.py`, `requirements.txt`, and `scored_customer_predictions.xlsx`.
2. Visit https://share.streamlit.io/ and sign in with GitHub.
3. Select the repository, branch, and `app.py` as the main file.
4. Deploy. Streamlit will provide the public app URL.

A public URL cannot be created from this chat alone; deployment requires the user's GitHub/Streamlit account and an explicit deployment action.

## Important interpretation notes
- The dashboard treats `Exited` as the observed outcome and `churn_probability` as a model score.
- The supplied report notes that scores can overestimate observed churn after resampling; scores are best used for ranking until calibration is validated.
- Balance is used as a value proxy in the segmentation, not as customer lifetime value.
- Model metrics shown on the model-performance page are transcribed from the supplied consultancy report. Original fitted model objects and held-out predictions were not provided, so those metrics are not recalculated in the app.
- This is a project prototype and should not be used for live banking decisions without validation, calibration, privacy review, fairness assessment and governance.
