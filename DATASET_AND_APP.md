# Dataset and App Overview

This document summarizes the telecom dataset used in the dashboard and the main logic implemented in `app.py`.

![Telecom Dataset Core Columns](/workspaces/Dashboard-Analysis-WE-Telecom/Copilot_20260520_211825.png)

The infographic below highlights the main dataset fields used by the dashboard.

## Dataset Summary

The app reads customer-level telecom usage data from `we_customers_data.csv`. Each row represents one customer and combines contract, usage, speed, device, and recommendation information.

### Core Columns

- `user_id`: Unique customer identifier.
- `governorate` / `governorate_code`: Customer location.
- `current_package_id`: The customer’s active package.
- `current_package_size_gb`: Package quota in GB.
- `current_package_price`: Monthly package price.
- `current_speed_mbps`: Contracted speed.
- `number_of_devices`: Number of devices connected.
- `device_group`: Device count bucket, such as `small (1-4)` or `large (5-9)`.
- `renewal_date`: Package renewal date.
- `days_passed`: Days since the last renewal cycle started.
- `days_until_renewal`: Remaining days before renewal.
- `usage_so_far_gb`: Consumed data so far.
- `remaining_gb`: Remaining quota.
- `projected_usage_gb`: Forecasted usage.
- `actual_speed_mbps`: Measured real-world speed.
- `user_profile`: Customer segment such as `over`, `heavy`, `normal`, or `casual`.
- `recommended_package_id`: Suggested package from the recommender.
- `is_change`: Whether the recommendation differs from the current package.
- `risk_flag`: A boolean flag for risk-related cases.

## What `app.py` Does

The Streamlit app turns the dataset into an interactive analysis dashboard with filters, KPI cards, and eight analysis tabs.

### Data Processing

`process_data()` loads the CSV file and normalizes key text columns such as `user_profile` and `device_group` to keep filtering stable.

It also creates derived features when they are not already present in the dataset:

- `overage_risk`: `1` when projected usage exceeds the package quota.
- `usage_efficiency`: Ratio of usage so far to package size.
- `price_per_gb`: Package price divided by package size.
- `speed_per_device`: Actual speed divided by number of devices.
- `speed_gap`: Difference between contracted speed and actual speed.

### Filters

The sidebar allows users to filter by:

- `user_profile`
- `device_group`
- `overage_risk` state (`All`, `At Risk`, `Safe`)
- Top governorates shown in geography views

### KPI Cards

The top row summarizes:

- Total customers in the filtered view
- Overage risk rate
- Plan change rate
- Average actual speed
- Speed per device

## Dashboard Tabs

### 1. Customer Profiles

Shows profile distribution with bar and pie charts, plus a sunburst view of profile versus package size.

### 2. Geography

Shows customer distribution by governorate and compares speed variation across governorates.

### 3. Package Analysis

Shows the frequency of recommended package IDs.

### 4. Usage & Speed

Compares usage patterns by profile and device group, and if available, compares contracted speed with actual speed across packages.

### 5. Package Migration

Builds a Sankey diagram showing the flow from current package to recommended package.

### 6. Risk & Heatmaps

Shows a density heatmap of renewal timing versus usage efficiency and, when available, a price-sensitivity trend chart.

### 7. Financial Impact

Estimates revenue impact from package recommendations and includes a scatter plot of remaining GB versus days until renewal.

### 8. Correlations

Builds a correlation heatmap across the available numeric features.

## Notes

- The dashboard is styled with a dark purple corporate theme.
- The app expects the CSV file to be present at `we_customers_data.csv` in the project root.
- Several charts depend on optional columns; the app checks for those columns before rendering.
