# SkyCity Auckland Restaurants & Bars — Order Channel Performance & Market Share Analytics

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://streamlit.io)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)

## Project Overview
End-to-end **Order Channel Performance, Profitability, and Market Share Analytics** framework for **1,696 restaurant and bar branches** across Auckland, New Zealand (CBD, North Shore, South Auckland, and West Auckland).

## Repository Structure
```text
├── app.py                                              # Interactive Streamlit Analytics Web Application
├── data_cleaning.py                                    # Automated validation & KPI engineering pipeline
├── requirements.txt                                    # Python dependencies for Streamlit Cloud
├── README.md                                           # Project documentation & setup guide
└── data/
    ├── SkyCity Auckland Restaurants & Bars.csv         # Raw source dataset (1,696 branches, 30 columns)
    └── cleaned_skycity_auckland_restaurants.csv        # Validated & feature-engineered dataset (50 columns)
```

## Quickstart
```bash
pip install -r requirements.txt
streamlit run app.py
```
