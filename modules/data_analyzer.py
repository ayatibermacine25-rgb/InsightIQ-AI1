import io
import pandas as pd


def load_dataset(file):
    """Read CSV or Excel uploaded file."""
    filename = file.filename.lower()
    content = file.read()

    if filename.endswith(".csv"):
        try:
            return pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(content), encoding="latin-1")

    if filename.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(content))

    raise ValueError("Unsupported file type. Upload CSV or Excel.")


def analyze_dataframe(df):
    """Analyze dataset and generate automatic insights."""

    if df.empty:
        raise ValueError("The uploaded file is empty.")

    if len(df.columns) == 0:
        raise ValueError("The dataset has no columns.")

    missing = df.isnull().sum()
    numeric = df.select_dtypes(include="number")

    statistics = {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "duplicates": int(df.duplicated().sum()),
        "missing_total": int(df.isnull().sum().sum()),
        "column_names": [str(col) for col in df.columns],
        "dtypes": {
            str(col): str(dtype)
            for col, dtype in df.dtypes.items()
        },
        "missing": {
            str(col): int(value)
            for col, value in missing.items()
        },
        "numeric_summary": numeric.describe().round(2).to_dict(),
        "numeric_columns": len(numeric.columns),
        "anomalies": [],
        "correlations": [],
        "insights": []
    }

    # 1. Anomaly detection using IQR
    for column in numeric.columns:
        values = numeric[column].dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outliers = values[(values < lower) | (values > upper)]

        if len(outliers) > 0:
            statistics["anomalies"].append({
                "column": str(column),
                "count": int(len(outliers)),
                "percentage": round(len(outliers) / len(values) * 100, 2),
                "lower_bound": round(float(lower), 2),
                "upper_bound": round(float(upper), 2),
                "examples": [
                    round(float(value), 2)
                    for value in outliers.head(5)
                ]
            })

    # 2. Correlation analysis
    if len(numeric.columns) >= 2:
        correlation_matrix = numeric.corr(method="pearson")

        for i, column_a in enumerate(correlation_matrix.columns):
            for column_b in correlation_matrix.columns[i + 1:]:
                value = correlation_matrix.loc[column_a, column_b]

                if pd.notna(value):
                    statistics["correlations"].append({
                        "column_a": str(column_a),
                        "column_b": str(column_b),
                        "value": round(float(value), 3)
                    })

        statistics["correlations"].sort(
            key=lambda item: abs(item["value"]),
            reverse=True
        )

    # 3. Automatic insights
    insights = statistics["insights"]

    rows = statistics["rows"]
    missing_total = statistics["missing_total"]
    duplicates = statistics["duplicates"]

    if missing_total:
        missing_percentage = round(
            missing_total / (rows * statistics["columns"]) * 100, 2
        )
        insights.append(
            f"The dataset contains {missing_total} missing values "
            f"({missing_percentage}% of all cells)."
        )
    else:
        insights.append("No missing values were detected.")

    if duplicates:
        insights.append(
            f"{duplicates} duplicate rows were found."
        )
    else:
        insights.append("No duplicate rows were detected.")

    if len(numeric.columns) > 0:
        insights.append(
            f"The dataset contains {len(numeric.columns)} numeric columns."
        )
    else:
        insights.append(
            "No numeric columns were found for statistical analysis."
        )

    if statistics["anomalies"]:
        total_outliers = sum(
            item["count"] for item in statistics["anomalies"]
        )
        insights.append(
            f"{total_outliers} potential outlier values were detected "
            "using the IQR method. Review them before making decisions."
        )
    else:
        insights.append(
            "No potential outliers were detected using the IQR method."
        )

    if statistics["correlations"]:
        strongest = statistics["correlations"][0]

        insights.append(
            f"The strongest detected linear relationship is between "
            f"{strongest['column_a']} and {strongest['column_b']} "
            f"(Pearson correlation: {strongest['value']}). "
            "Correlation does not imply causation."
        )
    elif len(numeric.columns) >= 2:
        insights.append(
            "No valid numeric correlation pairs could be calculated. "
            "Some columns may contain constant values or insufficient data."
        )
    else:
        insights.append(
            "At least two numeric columns are needed for correlation analysis."
        )

    # 4. Data quality score
    total_cells = rows * statistics["columns"]

    missing_ratio = missing_total / total_cells if total_cells else 0
    duplicate_ratio = duplicates / rows if rows else 0

    quality_score = max(
        0,
        round(100 - (missing_ratio * 70) - (duplicate_ratio * 30))
    )

    statistics["quality_score"] = quality_score

    if quality_score >= 90:
        statistics["quality_label"] = "Excellent"
    elif quality_score >= 75:
        statistics["quality_label"] = "Good"
    elif quality_score >= 50:
        statistics["quality_label"] = "Fair"
    else:
        statistics["quality_label"] = "Needs Improvement"

    preview = df.head(10).fillna("").to_html(
        classes="data-table",
        index=False,
        border=0

    )
    return (
        statistics,
        preview,
        numeric,
        statistics["anomalies"],
        statistics["correlations"],
        statistics["insights"]
    )
def clean_dataframe(df, strategy="smart", remove_duplicates=False):
    """Clean missing values and optionally remove duplicate rows."""

    if strategy not in {"none", "smart", "mean", "median", "mode", "drop_rows"}:
        raise ValueError("Invalid cleaning strategy.")

    cleaned = df.copy()

    missing_before = int(cleaned.isnull().sum().sum())
    rows_before = len(cleaned)
    duplicates_before = int(cleaned.duplicated().sum())

    # Handle missing values
    if strategy == "drop_rows":
        cleaned = cleaned.dropna().copy()

    elif strategy != "none":
        for column in cleaned.columns:
            if not cleaned[column].isnull().any():
                continue

            is_numeric = pd.api.types.is_numeric_dtype(cleaned[column])

            if strategy == "smart":
                if is_numeric:
                    fill_value = cleaned[column].median()
                else:
                    modes = cleaned[column].mode(dropna=True)
                    fill_value = modes.iloc[0] if not modes.empty else None

            elif strategy == "mean":
                if not is_numeric:
                    continue
                fill_value = cleaned[column].mean()

            elif strategy == "median":
                if not is_numeric:
                    continue
                fill_value = cleaned[column].median()

            else:
                modes = cleaned[column].mode(dropna=True)
                fill_value = modes.iloc[0] if not modes.empty else None

            if fill_value is not None and pd.notna(fill_value):
                cleaned[column] = cleaned[column].fillna(fill_value)

    # Remove duplicate rows if requested
    if remove_duplicates:
        cleaned = cleaned.drop_duplicates().copy()

    missing_after = int(cleaned.isnull().sum().sum())
    duplicates_after = int(cleaned.duplicated().sum())

    summary = {
        "strategy": strategy,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "filled": missing_before - missing_after,
        "rows_before": rows_before,
        "rows_after": len(cleaned),
        "rows_removed": rows_before - len(cleaned),
        "duplicates_before": duplicates_before,
        "duplicates_after": duplicates_after,
        "duplicates_removed": duplicates_before - duplicates_after
    }

    return cleaned, summary
