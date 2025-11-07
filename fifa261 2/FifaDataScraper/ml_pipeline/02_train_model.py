import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, classification_report
from xgboost import XGBClassifier
import joblib
import os
import shap

print("Starting Phase 1.2: Model Training...")

try:
    data = pd.read_csv('../exports/ml_training_data.csv')
except FileNotFoundError:
    print("Error: 'exports/ml_training_data.csv' not found.")
    print("Please run 'ml_pipeline/01_create_training_data.py' first.")
    exit()

data = data.dropna()

X = data.drop('result', axis=1)
y = data['result']
feature_names = X.columns.tolist()

le = LabelEncoder()
y_encoded = le.fit_transform(y)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

print(f"Features (X) shape: {X_scaled.shape}")
print(f"Target (y) shape: {y_encoded.shape}")

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
)

print("Running GridSearchCV for XGBClassifier... This may take a few minutes.")

model = XGBClassifier(
    objective='multi:softmax',
    num_class=len(le.classes_),
    eval_metric='mlogloss',
    use_label_encoder=False,
    random_state=42
)

params = {
    'n_estimators': [250],
    'max_depth': [7],
    'learning_rate': [0.08],
    'subsample': [0.85],
    'colsample_bytree': [0.85],
    'min_child_weight': [1],
    'gamma': [0.1]
}

grid_search = GridSearchCV(
    estimator=model, param_grid=params, cv=3, 
    scoring='accuracy', verbose=1, n_jobs=-1
)
grid_search.fit(X_train, y_train)
best_model = grid_search.best_estimator_

print(f"\nBest parameters found: {grid_search.best_params_}")

print("\nEvaluating model on test set...")
y_pred = best_model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"Test Set Accuracy: {accuracy:.4f}")

print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=le.classes_))

print("Calculating and saving SHAP explainer...")
try:
    explainer = shap.TreeExplainer(best_model)
    shap_assets = {
        'explainer': explainer,
        'expected_value': explainer.expected_value
    }
except Exception as e:
    print(f"Warning: Could not create SHAP explainer: {e}")
    print("Creating dummy SHAP assets...")
    shap_assets = {
        'explainer': None,
        'expected_value': None
    }

print("Saving model and all preprocessing assets...")
if not os.path.exists('../models'):
    os.makedirs('../models')

joblib.dump(best_model, '../models/fifa_predictor_model.pkl')
joblib.dump(scaler, '../models/feature_scaler.pkl')
joblib.dump(le, '../models/label_encoder.pkl')
joblib.dump(feature_names, '../models/model_features.pkl')
joblib.dump(shap_assets, '../models/shap_assets.pkl')

print("\n--- ML Engine Training Complete ---")
print("All assets saved to 'models/' directory.")
print(f"Model Accuracy: {accuracy:.1%}")
