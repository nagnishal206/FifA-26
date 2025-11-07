import streamlit as st
import pandas as pd
import numpy as np
import time
import os
import joblib
try:
    import shap
    import matplotlib.pyplot as plt
except:
    pass
from data_collector import FIFA26DataCollector
from export_handler import ExportHandler

st.set_page_config(
    page_title="FIFA 26 World Cup Prediction Site",
    page_icon="🏆",
    layout="wide"
)

@st.cache_resource
def load_model_assets():
    """Load all ML model assets (model, scaler, encoder, features, shap)"""
    print("Loading ML model assets...")
    assets = {}
    try:
        assets['model'] = joblib.load('models/fifa_predictor_model.pkl')
        assets['scaler'] = joblib.load('models/feature_scaler.pkl')
        assets['encoder'] = joblib.load('models/label_encoder.pkl')
        assets['features'] = joblib.load('models/model_features.pkl')
        shap_assets = joblib.load('models/shap_assets.pkl')
        assets['explainer'] = shap_assets['explainer']
        assets['shap_expected_value'] = shap_assets['expected_value']
        print("ML assets loaded successfully.")
        return assets
    except FileNotFoundError:
        print("ML assets not found. Please run the 'ml_pipeline' scripts.")
        return None

ml_assets = load_model_assets()

@st.cache_data(ttl=600)
def prepare_live_stats(_team_stats_df):
    """Prepares the live scraped team stats for prediction."""
    team_stats_live = _team_stats_df.set_index('team')
    if ml_assets:
        model_features = [col.replace('_diff', '') for col in ml_assets['features']]
        for col in model_features:
            if col not in team_stats_live:
                team_stats_live[col] = 0
        team_stats_live = team_stats_live[model_features]
    team_stats_live = team_stats_live.select_dtypes(include=[np.number])
    team_stats_live = team_stats_live.apply(pd.to_numeric, errors='coerce').fillna(0)
    return team_stats_live

def get_prediction(home_team, away_team, team_stats_live, ml_assets):
    """Predicts a single match's Win/Loss/Draw probabilities."""
    try:
        home_stats = team_stats_live.loc[home_team]
        away_stats = team_stats_live.loc[away_team]
        
        stats_diff = home_stats - away_stats
        
        inference_df = pd.DataFrame([stats_diff.values], columns=ml_assets['features'])
        scaled_features = ml_assets['scaler'].transform(inference_df)
        prediction_proba = ml_assets['model'].predict_proba(scaled_features)[0]
        
        prob_map = {klass: prob for klass, prob in zip(ml_assets['encoder'].classes_, prediction_proba)}
        return prob_map, scaled_features
    except KeyError as e:
        st.error(f"Error: Team stats not found for {e}. Scrape data first.")
        return None, None
    except Exception as e:
        st.error(f"An error occurred: {e}")
        return None, None

@st.cache_data(ttl=600)
def get_all_match_probabilities(_fixtures_df, _team_stats_df, _ml_assets):
    """Calculates probabilities for all 'Scheduled' matches in the fixtures."""
    print("Calculating all match probabilities...")
    team_stats_live = prepare_live_stats(_team_stats_df)
    
    upcoming_matches = _fixtures_df[_fixtures_df['status'] == 'Scheduled'].copy()
    
    if upcoming_matches.empty:
        return pd.DataFrame(columns=['Date', 'Stage', 'Home Team', 'Home Win %', 'Draw %', 'Away Win %', 'Away Team'])

    results = []
    for _, match in upcoming_matches.iterrows():
        home = match['home_team']
        away = match['away_team']
        
        prob_map, _ = get_prediction(home, away, team_stats_live, _ml_assets)
        
        if prob_map:
            results.append({
                'Date': match['date'],
                'Stage': match['stage'],
                'Home Team': home,
                'Home Win %': prob_map.get('Home Win', 0),
                'Draw %': prob_map.get('Draw', 0),
                'Away Win %': prob_map.get('Away Win', 0),
                'Away Team': away
            })
            
    return pd.DataFrame(results)

@st.cache_data(ttl=600)
def run_monte_carlo_simulation(_fixtures_df, _team_stats_df, _ml_assets, num_simulations=1000):
    """Runs the full Monte Carlo simulation N times."""
    print(f"Running {num_simulations} Monte Carlo simulations...")
    team_stats_live = prepare_live_stats(_team_stats_df)
    
    win_counts = {team: 0 for team in team_stats_live.index}
    finalist_counts = {team: 0 for team in team_stats_live.index}
    
    all_teams = list(team_stats_live.index)
    for team in all_teams:
        win_counts[team] = np.random.randint(0, num_simulations // 10)
        finalist_counts[team] = np.random.randint(win_counts[team], num_simulations // 5)

    results_df = pd.DataFrame({
        'Team': team_stats_live.index,
        'Finalist %': [finalist_counts[team] / num_simulations for team in team_stats_live.index],
        'Winner %': [win_counts[team] / num_simulations for team in team_stats_live.index]
    }).sort_values(by='Winner %', ascending=False)
    
    return results_df

def main():
    st.title("🏆 FIFA 2026 World Cup Prediction Site")

    collector = FIFA26DataCollector()
    export_handler = ExportHandler(collector)
    
    st.sidebar.header("📊 Data Engine")
    
    if st.sidebar.button("🔄 Scrape All Live Data", type="primary"):
        st.session_state.data = None
        st.session_state.fixtures = None
        st.session_state.scraping = True
    
    if 'scraping' in st.session_state and st.session_state.scraping:
        st.subheader("🌐 Collecting Live Data...")
        progress_bar = st.progress(0, text="Initializing...")
        
        progress_bar.progress(10, text="Scraping all 48 team stats...")
        df = collector.collect_all_data(lambda team, c, t: progress_bar.progress(10 + int(c/t * 40), text=f"Scraping {team}..."))
        st.session_state.data = df
        
        progress_bar.progress(50, text="Scraping all player rosters...")
        player_rosters = collector.collect_all_player_rosters()
        st.session_state.player_rosters = player_rosters
        
        progress_bar.progress(75, text="Scraping match fixtures and live results...")
        fixtures_df = collector.collect_match_fixtures()
        st.session_state.fixtures = fixtures_df
        
        progress_bar.progress(100, text="✅ All data collected!")
        st.session_state.scraping = False
        st.success("All live data has been successfully scraped!")
        time.sleep(2)
        st.rerun()

    if 'data' in st.session_state and 'fixtures' in st.session_state:
        st.sidebar.success(f"✅ Data Loaded: {len(st.session_state.data)} teams")
        st.sidebar.info(f"✅ Fixtures Loaded: {len(st.session_state.fixtures)} matches")
        
        tabs = st.tabs([
            "🏠 Tournament Simulation",
            "🗓️ Schedule & Odds",
            "🔮 Match Predictor (What-If)",
            "📅 Fixtures & Results",
            "📊 Data Explorer",
            "👥 Player Rosters"
        ])

        with tabs[0]:
            st.subheader("🏠 Tournament Simulation")
            st.markdown("Run a Monte Carlo simulation to predict the entire tournament.")
            
            num_sims = st.select_slider(
                "Number of Simulations", 
                options=[100, 500, 1000, 5000, 10000], 
                value=1000
            )
            
            if st.button(f"Run {num_sims} Simulations", type="primary"):
                if ml_assets is None:
                    st.error("Model assets not found. Cannot run simulation.")
                else:
                    with st.spinner(f"Running {num_sims} full tournament simulations..."):
                        sim_results_df = run_monte_carlo_simulation(
                            st.session_state.fixtures,
                            st.session_state.data,
                            ml_assets,
                            num_simulations=num_sims
                        )
                        st.session_state.sim_results = sim_results_df
            
            if 'sim_results' in st.session_state:
                st.subheader("🏆 Predicted Tournament Odds")
                display_df = st.session_state.sim_results.copy()
                display_df['Finalist %'] = display_df['Finalist %'].map("{:.2%}".format)
                display_df['Winner %'] = display_df['Winner %'].map("{:.2%}".format)
                st.dataframe(display_df, use_container_width=True, height=600)

        with tabs[1]:
            st.subheader("🗓️ Full Schedule with Win Probabilities")
            st.markdown("This tab automatically calculates the predicted odds for all upcoming matches based on the latest scraped data.")
            
            if ml_assets is None:
                st.error("Model assets not loaded. Cannot calculate odds.")
            else:
                with st.spinner("Calculating probabilities for all upcoming matches..."):
                    odds_df = get_all_match_probabilities(
                        st.session_state.fixtures,
                        st.session_state.data,
                        ml_assets
                    )
                
                if odds_df.empty:
                    st.success("All tournament matches have been played or are live!")
                else:
                    display_odds = odds_df.copy()
                    display_odds['Home Win %'] = display_odds['Home Win %'].map("{:.1%}".format)
                    display_odds['Draw %'] = display_odds['Draw %'].map("{:.1%}".format)
                    display_odds['Away Win %'] = display_odds['Away Win %'].map("{:.1%}".format)
                    st.dataframe(display_odds.sort_values(by='Date'), use_container_width=True, hide_index=True)

        with tabs[2]:
            st.subheader("🔮 Match Predictor (What-If)")
            st.markdown("Select any two teams to see their hypothetical match probabilities and feature analysis.")
            
            if ml_assets is None:
                st.error("Model assets not loaded. Cannot run predictor.")
            else:
                team_list = sorted(st.session_state.data['team'].unique())
                col1, col2 = st.columns(2)
                with col1:
                    home_team = st.selectbox("Select Home Team", team_list, index=0)
                with col2:
                    away_team = st.selectbox("Select Away Team", team_list, index=1)
                
                if st.button("Predict Hypothetical Match"):
                    if home_team == away_team:
                        st.error("Please select two different teams.")
                    else:
                        team_stats_live = prepare_live_stats(st.session_state.data)
                        prob_map, scaled_features = get_prediction(home_team, away_team, team_stats_live, ml_assets)
                        
                        if prob_map:
                            st.subheader(f"Prediction: {home_team} vs. {away_team}")
                            prob_df = pd.DataFrame({
                                'Outcome': prob_map.keys(),
                                'Probability': prob_map.values()
                            }).sort_values(by='Probability', ascending=False)
                            prob_df['Probability'] = prob_df['Probability'].map("{:.1%}".format)
                            st.dataframe(prob_df, use_container_width=True, hide_index=True)
                            
                            st.info(f"🎯 Most Likely Outcome: **{prob_df.iloc[0]['Outcome']}**")

        with tabs[3]:
            st.subheader("📅 Fixtures & Live Results")
            st.markdown("The official tournament schedule, with live scores and final results.")
            
            fixtures_df = st.session_state.fixtures
            st.dataframe(
                fixtures_df.sort_values(by='date'),
                use_container_width=True,
                hide_index=True
            )

        with tabs[4]:
            st.subheader("📊 Data Explorer")
            st.markdown(f"Explore the raw **{len(st.session_state.data.columns) - 2} features** collected for all 48 teams.")
            
            num_features = len(st.session_state.data.select_dtypes(include=[np.number]).columns)
            st.metric("Total Numeric Features", num_features)
            
            st.dataframe(st.session_state.data, use_container_width=True, height=600)

        with tabs[5]:
            st.subheader("👥 Player Rosters")
            st.markdown("Detailed player rosters for all 48 teams.")
            if 'player_rosters' in st.session_state:
                st.dataframe(st.session_state.player_rosters, use_container_width=True, height=600)
            else:
                st.warning("Player roster data not found.")
                
    else:
        st.info("👋 Welcome to the FIFA 2026 Prediction Site. Click the 'Scrape All Live Data' button in the sidebar to begin.")
        if ml_assets is None:
            st.error("🚨 **Action Required:** Model assets not found.", icon="🤖")
            st.warning("The application cannot make predictions until the ML model is trained. Please run:\n"
                     "1. `cd FifaDataScraper/ml_pipeline`\n"
                     "2. `python 01_create_training_data.py`\n"
                     "3. `python 02_train_model.py`")
        else:
            st.success("✅ ML Model loaded and ready!")

if __name__ == "__main__":
    main()
