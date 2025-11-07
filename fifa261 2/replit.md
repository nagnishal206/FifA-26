# FIFA 26 World Cup Prediction Site

## Overview

This is a comprehensive **ML-powered prediction site** for the FIFA 26 World Cup. The application scrapes real data for all 48 teams participating in the tournament, trains a machine learning model on historical match data, and provides interactive predictions and analytics through a Streamlit web interface.

The system combines data from multiple sources (FIFA rankings, Transfermarkt, football statistics databases) to create a rich feature set of 98+ numeric features per team. These features are used to train an XGBoost classifier that predicts match outcomes (Home Win, Draw, Away Win) with probabilities.

**Core Capabilities:**
- Automated data collection for 48 FIFA 2026 qualified teams
- 98+ feature engineering from multiple data sources
- Machine learning predictions using XGBoost on 5000+ historical matches
- Interactive Streamlit interface with tournament simulations
- Match-by-match probability calculations
- Player roster management and export capabilities

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture

**Framework:** Streamlit web application with multi-tab interface

**Design Pattern:** Single-page application with tabbed navigation
- Tab 1: Tournament Simulation (Monte Carlo simulations)
- Tab 2: Schedule & Odds (automated win probabilities)
- Tab 3: Match Predictor (head-to-head comparisons)
- Tab 4: Fixtures & Results (tournament schedule)
- Tab 5: Data Explorer (browse 98 features for all teams)
- Tab 6: Player Rosters (detailed squad information)

**Caching Strategy:**
- `@st.cache_resource` for ML model assets (loaded once, never invalidated)
- `@st.cache_data` for data transformations and predictions (TTL-based)
- Session state management for user interactions

**Key Design Decisions:**
- Wide layout configuration for better data visualization
- Progress callbacks for real-time scraping feedback
- Lazy loading of ML assets to improve startup time
- Graceful degradation when model files are missing

### Backend Architecture

**Data Collection Pipeline:**
- **Modular scraper design:** Separate scraper classes for each data source
  - `FIFAScraper`: FIFA world rankings and points
  - `TransfermarktScraper`: Squad values, player ages, market data
  - `FootballDataScraper`: Match statistics, tactical data, performance metrics
  - `SquadScraper`: Individual player names, positions, clubs
  - `EloScraper`: ELO ratings from third-party sources

- **Data aggregation:** `FIFA26DataCollector` orchestrates all scrapers
  - Collects data for 48 predefined teams
  - Maps teams to continental confederations (UEFA, CONMEBOL, CAF, AFC, CONCACAF)
  - Adds timestamps for data freshness tracking
  - Handles fallback data when scraping fails

**Feature Engineering:**
- 98+ numeric features categorized into:
  - Team Performance & Results (15 features): win rates, goals, clean sheets
  - Match & Tactical Stats (20 features): possession, passing, xG/xGA
  - Squad Composition (10 features): age, market value, league distribution
  - Rankings & Ratings (10 features): FIFA rank, ELO, continental strength
  - Historical Performance (15+ features): World Cup history, tournament records

**Export System:**
- CSV export for simple data analysis
- Excel export with multiple worksheets organized by feature category
- Player roster export as separate dataset
- Styled Excel output with formatting and color coding

### Machine Learning Architecture

**Training Pipeline (Offline):**

Located in `ml_pipeline/` directory with two-step process:

1. **Feature Engineering (`01_create_training_data.py`):**
   - Loads historical match results (5000+ international matches from 2018-2024)
   - Loads team feature data (98 features per team)
   - Creates differential features: `home_feature - away_feature` for each stat
   - Generates labeled training data with outcomes: Home Win, Draw, Away Win
   - Saves to `exports/ml_training_data.csv`

2. **Model Training (`02_train_model.py`):**
   - Loads training data and applies preprocessing
   - Uses `StandardScaler` for feature normalization
   - Uses `LabelEncoder` for target encoding
   - Trains `XGBClassifier` with GridSearchCV hyperparameter tuning
   - Generates SHAP explainer for model interpretability
   - Saves 5 assets to `models/` directory:
     - `fifa_predictor_model.pkl`: Trained XGBoost model
     - `feature_scaler.pkl`: StandardScaler for consistent normalization
     - `label_encoder.pkl`: Maps predictions back to win/draw/lose
     - `model_features.pkl`: List of feature names in correct order
     - `shap_assets.pkl`: SHAP explainer and expected values

**Prediction Pipeline (Runtime):**
- Model assets loaded once at application startup
- Feature differences calculated on-demand for any team matchup
- Predictions return probability distribution across 3 outcomes
- SHAP values provide feature importance explanations

**Model Performance:**
- 3-class classification (Home Win, Draw, Away Win)
- Accuracy: ~41.7% (significantly better than 33% random baseline)
- Evaluation: 80/20 train-test split with stratification

**Design Rationale:**
- XGBoost chosen for handling high-dimensional feature spaces and non-linear relationships
- Differential features capture relative team strength better than absolute values
- GridSearchCV ensures optimal hyperparameters within computational budget
- SHAP integration provides explainability for predictions

### Data Storage

**File-based storage:**
- `exports/fifa26_teams_data.csv`: Main team feature dataset
- `exports/historical_results.csv`: Training data (user-provided)
- `exports/ml_training_data.csv`: Engineered training features
- `models/*.pkl`: Serialized ML model and preprocessing assets

**No database required:** All data is collected on-demand via scrapers and cached in CSV/pickle format. This design choice simplifies deployment and reduces infrastructure dependencies.

## External Dependencies

### Third-Party APIs and Data Sources

**FIFA Official Data:**
- FIFA World Rankings API (primary source)
- FIFA website scraping (fallback)
- Provides: Team rankings, FIFA points, official standings

**Transfermarkt:**
- Squad valuation data
- Player market values and transfer information
- Provides: Total squad value, individual player values, ages, leagues

**Football Statistics Websites:**
- Match statistics and tactical data
- Performance metrics (xG, xGA, possession, passing)
- Provides: Real-time and historical match data

**ELO Ratings:**
- World Football Elo Ratings (eloratings.net)
- Provides: Alternative team strength metric

**Historical Match Data:**
- Kaggle datasets or similar sources
- User must manually download and clean team names
- Required for ML model training
- Format: CSV with columns (date, home_team, away_team, home_score, away_score)

### Python Libraries

**Core Framework:**
- `streamlit`: Web application framework and UI components
- `pandas`: Data manipulation and CSV/Excel handling
- `numpy`: Numerical operations

**Machine Learning:**
- `scikit-learn`: Preprocessing (StandardScaler, LabelEncoder), model evaluation, GridSearchCV
- `xgboost`: XGBClassifier for match outcome prediction
- `shap`: Model interpretability and feature importance
- `joblib`: Model serialization and persistence

**Web Scraping:**
- `requests`: HTTP requests to external APIs and websites
- `beautifulsoup4`: HTML parsing for web scraping

**Data Export:**
- `openpyxl`: Excel file creation with styling and formatting

**Visualization:**
- `matplotlib`: Plotting for SHAP visualizations

### Infrastructure Requirements

**No external services required:**
- No database server (file-based storage)
- No authentication services
- No cloud APIs beyond public web scraping

**Deployment Considerations:**
- Requires write access to `exports/` and `models/` directories
- Internet connectivity needed for web scraping
- Scraping may be rate-limited or blocked by target websites (fallback data provided)

### Known Limitations

**Team Name Consistency:**
- Historical match data must have team names exactly matching the 48 predefined teams
- User must manually clean and standardize team names before training
- Example: "United States" → "USA", "South Korea" → "South Korea"

**Scraping Fragility:**
- Web scrapers depend on HTML structure of external sites
- Sites may change structure, break scrapers
- Fallback static data provided for robustness

**Model Retraining:**
- Model must be retrained periodically with updated data
- Training pipeline is offline and manual
- No automated data pipeline for continuous learning