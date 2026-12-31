import streamlit as st
import pandas as pd
from src.inference.predict import Predictor


@st.cache_resource
def load_model():
    return Predictor()

# Configure the dashboard page
st.set_page_config(
    page_title="AI-Based IoT Intrusion Detection",
    page_icon="🛡️",
    layout="wide"
)

# Dashboard title
st.title("🛡️ AI-Based IoT Intrusion Detection")

st.write(
    "Upload network traffic data to analyze "
    "and detect potential IoT attacks using our AI model."
)

st.divider()

# CSV Upload
st.header("📂 Upload Network Traffic Data")

uploaded_file = st.file_uploader(
    "Choose a CSV file",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        df = pd.read_csv(uploaded_file)

        if df.empty:
            st.warning("The uploaded CSV file is empty.")

        else:
            st.success("File uploaded successfully!")

            # Separate features and actual labels
            has_labels = "Label" in df.columns

            if has_labels:
                X = df.drop(columns=["Label"])
                y = df["Label"]
            else:
                X = df.copy()
                y = None

            # Create dashboard tabs
            overview_tab, quality_tab, detection_tab = st.tabs([
                "📊 Dataset Overview",
                "🔍 Data Quality",
                "🤖 AI Detection"
            ])

            # --------------------------------
            # TAB 1: DATASET OVERVIEW
            # --------------------------------

            with overview_tab:

                st.subheader("Dataset Preview")
                st.dataframe(df.head())

                st.subheader("Dataset Information")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Total Records", len(df))

                with col2:
                    st.metric("Input Features", X.shape[1])

                with col3:
                    st.metric(
                        "Unique Labels",
                        y.nunique() if has_labels else "N/A"
                    )

                st.divider()

                st.subheader("Traffic Label Distribution")

                if has_labels:

                    label_counts = y.value_counts()
                    st.bar_chart(label_counts)

                    most_frequent_label = label_counts.idxmax()

                    benign_count = (y == "BENIGN").sum()
                    benign_percentage = (benign_count / len(df)) * 100

                    col1, col2 = st.columns(2)

                    with col1:
                        st.metric(
                            "Most Frequent Label",
                            most_frequent_label
                        )

                    with col2:
                        st.metric(
                            "Benign Traffic",
                            f"{benign_percentage:.2f}%"
                        )

                else:
                    st.info(
                        "No Label column found. "
                        "Traffic label statistics are unavailable."
                    )

            # --------------------------------
            # TAB 2: DATA QUALITY
            # --------------------------------

            with quality_tab:

                st.subheader("Missing Values")

                missing_values = df.isnull().sum().sum()

                if missing_values == 0:
                    st.success("No missing values detected!")

                else:
                    st.warning(
                        f"Missing values detected: {missing_values}"
                    )

                    missing_by_column = df.isnull().sum()
                    missing_by_column = missing_by_column[
                        missing_by_column > 0
                    ]

                    st.write("Missing values by column:")
                    st.dataframe(missing_by_column)

                st.divider()

                st.subheader("Input Data Structure")

                st.metric("Total Input Features", X.shape[1])

                st.write("Features prepared for the model:")

                with st.expander("View input feature names"):
                    st.write(list(X.columns))

                if has_labels:
                    st.write(
                        "Actual labels (ground truth, not sent to the model):"
                    )
                    st.dataframe(y.head())

                else:
                    st.info(
                        "This dataset has no actual labels. "
                        "It can be used for prediction once the model is connected."
                    )

            # --------------------------------
            # TAB 3: AI DETECTION
            # --------------------------------

            
            with detection_tab:

                st.subheader("AI Intrusion Detection Results")

                try:
                    model = load_model()
                    st.success("AI model loaded successfully!")

                    # Keep the actual Label column out of model inputs
                    prediction_input = X.copy()

                    if st.button("Run AI Detection", type="primary"):

                        with st.spinner("Analyzing network traffic..."):
                            results = model.predict(prediction_input)

                        st.success("Detection completed successfully!")

                        # Summary metrics
                        col1, col2, col3 = st.columns(3)

                        with col1:
                            st.metric("Analyzed Records", len(results))

                        with col2:
                            st.metric(
                                "Detected Attacks",
                                (results["family"] != "Benign").sum()
                            )

                        with col3:
                            st.metric(
                                "Benign Traffic",
                                (results["family"] == "Benign").sum()
                            )

                        st.divider()

                        st.subheader("Prediction Results")
                        st.dataframe(results, use_container_width=True)

                        st.subheader("Predicted Attack Distribution")
                        st.bar_chart(results["family"].value_counts())

                except FileNotFoundError as e:
                    st.error(f"Model files are missing: {e}")

                except Exception as e:
                    st.error(f"Detection failed: {e}")


    except Exception as e:
        st.error(f"Unable to read the uploaded CSV file: {e}")
