import pandas as pd
import numpy as np
import os

def clean_and_engineer_features(input_path=None,
                                output_path="cleaned_skycity_auckland_restaurants.csv"):
    if input_path is None:
        for candidate in ["data/SkyCity Auckland Restaurants & Bars.csv", "SkyCity Auckland Restaurants & Bars.csv"]:
            if os.path.exists(candidate):
                input_path = candidate
                break
        if input_path is None:
            raise FileNotFoundError("SkyCity Auckland Restaurants & Bars.csv not found in root or data/ directory.")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    df = pd.read_csv(input_path)

    # Standardize categorical string fields
    for col in ["CuisineType", "RestaurantName", "Segment", "Subregion"]:
        df[col] = df[col].astype(str).str.strip()

    # Validate order count consistency
    df["TotalDeliveryOrders"] = df["UberEatsOrders"] + df["DoorDashOrders"] + df["SelfDeliveryOrders"]
    df["TotalAggregatorOrders"] = df["UberEatsOrders"] + df["DoorDashOrders"]
    calc_monthly = df["InStoreOrders"] + df["TotalDeliveryOrders"]
    assert (df["MonthlyOrders"] == calc_monthly).all(), "Order count mismatch detected!"

    # Revenue, Net Profit & Margin Totals
    df["TotalRevenue"] = (df["InStoreRevenue"] + df["UberEatsRevenue"] + df["DoorDashRevenue"] + df["SelfDeliveryRevenue"]).round(2)
    df["TotalNetProfit"] = (df["InStoreNetProfit"] + df["UberEatsNetProfit"] + df["DoorDashNetProfit"] + df["SelfDeliveryNetProfit"]).round(2)
    df["OverallNetMarginPct"] = ((df["TotalNetProfit"] / df["TotalRevenue"]) * 100).round(2)

    # True Total Order Shares (%) across all MonthlyOrders
    df["InStoreOrderSharePct"] = ((df["InStoreOrders"] / df["MonthlyOrders"]) * 100).round(2)
    df["UberEatsOrderSharePct"] = ((df["UberEatsOrders"] / df["MonthlyOrders"]) * 100).round(2)
    df["DoorDashOrderSharePct"] = ((df["DoorDashOrders"] / df["MonthlyOrders"]) * 100).round(2)
    df["SelfDeliveryOrderSharePct"] = ((df["SelfDeliveryOrders"] / df["MonthlyOrders"]) * 100).round(2)
    df["DeliveryOrderSharePct"] = ((df["TotalDeliveryOrders"] / df["MonthlyOrders"]) * 100).round(2)

    # Core KPIs
    df["AggregatorDependenceIndex"] = ((df["TotalAggregatorOrders"] / df["MonthlyOrders"]) * 100).round(2)
    df["InStoreRelianceRatio"] = df["InStoreOrderSharePct"]

    # Channel Diversification Score (Normalized 1 - HHI on a 0-100 scale)
    p_is = df["InStoreOrders"] / df["MonthlyOrders"]
    p_ue = df["UberEatsOrders"] / df["MonthlyOrders"]
    p_dd = df["DoorDashOrders"] / df["MonthlyOrders"]
    p_sd = df["SelfDeliveryOrders"] / df["MonthlyOrders"]
    hhi = p_is**2 + p_ue**2 + p_dd**2 + p_sd**2
    df["ChannelDiversificationScore"] = (((1 - hhi) / 0.75) * 100).round(2)

    # Dominant Channel & Dependency Risk Flags
    def get_dominant(row):
        ch = {
            "In-Store": row["InStoreOrders"],
            "Uber Eats": row["UberEatsOrders"],
            "DoorDash": row["DoorDashOrders"],
            "Self-Delivery": row["SelfDeliveryOrders"]
        }
        return max(ch, key=ch.get)

    df["DominantChannel"] = df.apply(get_dominant, axis=1)
    df["MaxSingleAggregatorSharePct"] = df[["UberEatsOrderSharePct", "DoorDashOrderSharePct"]].max(axis=1)
    df["SingleAgg70Flag"] = df["MaxSingleAggregatorSharePct"] >= 70.0
    df["CombinedAgg70Flag"] = df["AggregatorDependenceIndex"] >= 70.0

    def classify_risk(row):
        if row["SingleAgg70Flag"]:
            return "Critical (>=70% Single Aggregator)"
        elif row["CombinedAgg70Flag"]:
            return "High (>=70% Combined Aggregators)"
        elif row["AggregatorDependenceIndex"] >= 50.0:
            return "Moderate (50%-70% Aggregators)"
        else:
            return "Balanced (<50% Aggregators)"

    df["DependencyRiskTier"] = df.apply(classify_risk, axis=1)

    # Next-Month Forecasts using GrowthFactor
    df["ProjectedNextMonthOrders"] = (df["MonthlyOrders"] * df["GrowthFactor"]).round(0).astype(int)
    df["ProjectedNextMonthRevenue"] = (df["TotalRevenue"] * df["GrowthFactor"]).round(2)

    df.to_csv(output_path, index=False)
    print(f"Cleaned dataset exported to {output_path} with shape {df.shape}")
    return df

if __name__ == "__main__":
    clean_and_engineer_features()
