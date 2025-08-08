import pandas as pd
import os

input_folder = "1_world_population/csv_output"
output_file = "1_world_population/combined_population_by_year.csv"

all_data = []

# Loop through each file
for filename in os.listdir(input_folder):
    if filename.endswith(".csv"):
        country_name = filename.replace(".csv", "").replace("_", " ")

        filepath = os.path.join(input_folder, filename)
        try:
            df = pd.read_csv(filepath)

            # Normalize column names
            df.columns = [col.strip().lower() for col in df.columns]

            # Look for relevant columns (handle slight variations in casing or spacing)
            year_col = [col for col in df.columns if "year" in col][0]
            pop_col = [col for col in df.columns if "population" in col][0]

            # Subset and clean
            subset = df[[year_col, pop_col]].copy()
            subset.columns = ["Year", "Population"]
            subset["Country"] = country_name

            # Ensure numeric types
            subset["Year"] = pd.to_numeric(subset["Year"], errors="coerce")
            subset["Population"] = pd.to_numeric(subset["Population"].astype(str).str.replace(",", ""), errors="coerce")

            all_data.append(subset)
        except Exception as e:
            print(f"Error processing {filename}: {e}")

# Combine all data
combined_df = pd.concat(all_data, ignore_index=True)

# Drop rows with missing data
combined_df.dropna(subset=["Year", "Population"], inplace=True)

# Sort population descending within each year
combined_df = combined_df.sort_values(by=["Year", "Population"], ascending=[True, False])

# Save to CSV
combined_df.to_csv(output_file, index=False)

print(f"✅ Combined data saved to: {output_file}")
print(combined_df.head(20))  # Show a preview
