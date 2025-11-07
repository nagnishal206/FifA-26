import pandas as pd
import numpy as np
import os

print("Starting Phase 1.1: Feature Engineering...")

try:
    features_df = pd.read_csv('../exports/fifa26_teams_data.csv')
    results_df = pd.read_csv('../exports/historical_results.csv')
except FileNotFoundError as e:
    print(f"Error: {e}.")
    print("Please make sure 'exports/fifa26_teams_data.csv' and 'exports/historical_results.csv' exist.")
    exit()

print(f"Loaded {len(features_df)} teams with {len(features_df.columns)} features.")
print(f"Loaded {len(results_df)} historical matches.")

if 'team' not in features_df.columns:
    print("Error: 'team' column not found in fifa26_teams_data.csv. Please check file.")
    exit()
features_df = features_df.set_index('team')

numeric_features_df = features_df.select_dtypes(include=[np.number])
numeric_features_df = numeric_features_df.fillna(0)
print(f"Using {len(numeric_features_df.columns)} numeric features for modeling.")

def get_result(row):
    if row['home_score'] > row['away_score']:
        return 'Home Win'
    elif row['home_score'] < row['away_score']:
        return 'Away Win'
    else:
        return 'Draw'

results_df['result'] = results_df.apply(get_result, axis=1)
results_df = results_df.dropna(subset=['home_team', 'away_team', 'result'])

processed_matches = []
valid_teams = set(numeric_features_df.index)
model_feature_columns = numeric_features_df.columns

print(f"Processing {len(results_df)} historical matches...")
for _, row in results_df.iterrows():
    home_team = row['home_team']
    away_team = row['away_team']

    if home_team in valid_teams and away_team in valid_teams:
        home_stats = numeric_features_df.loc[home_team]
        away_stats = numeric_features_df.loc[away_team]
        
        stats_diff = (home_stats - away_stats).values
        
        match_features = list(stats_diff)
        match_features.append(row['result'])
        
        processed_matches.append(match_features)

feature_column_names = [f"{col}_diff" for col in model_feature_columns]
final_columns = feature_column_names + ['result']

train_df = pd.DataFrame(processed_matches, columns=final_columns)

if not os.path.exists('../exports'):
    os.makedirs('../exports')

train_df.to_csv('../exports/ml_training_data.csv', index=False)
print(f"\nSuccessfully created 'exports/ml_training_data.csv' with {len(train_df)} training samples.")
print(f"Target distribution:\n{train_df['result'].value_counts(normalize=True)}")
