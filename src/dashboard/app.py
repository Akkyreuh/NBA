"""
NBA DataLake Interactive Dashboard
Streamlit application for data visualization and insights
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import numpy as np

# Page configuration
st.set_page_config(
    page_title="NBA DataLake Dashboard",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    """Load processed data"""
    data_dir = Path("./data/processed")
    
    data = {}
    
    # Load main datasets
    files = {
        'teams': 'teams_clean.csv',
        'games': 'games_clean.csv',
        'players': 'players_clean.csv',
        'team_stats': 'team_season_stats.csv',
        'home_court': 'home_court_advantage.csv'
    }
    
    for key, filename in files.items():
        filepath = data_dir / filename
        if filepath.exists():
            data[key] = pd.read_csv(filepath)
        else:
            data[key] = pd.DataFrame()
    
    return data


def main():
    """Main dashboard application"""
    
    # Header
    st.markdown('<h1 class="main-header">🏀 NBA DataLake Dashboard</h1>', unsafe_allow_html=True)
    
    # Load data
    with st.spinner("Loading data..."):
        data = load_data()
    
    # Sidebar
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Select Page",
        ["Overview", "Team Analysis", "Game Insights", "Home Court Advantage", "Data Explorer"]
    )
    
    # Display selected page
    if page == "Overview":
        show_overview(data)
    elif page == "Team Analysis":
        show_team_analysis(data)
    elif page == "Game Insights":
        show_game_insights(data)
    elif page == "Home Court Advantage":
        show_home_court_advantage(data)
    elif page == "Data Explorer":
        show_data_explorer(data)


def show_overview(data):
    """Overview page with key metrics"""
    st.header("📊 Dataset Overview")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Total Teams",
            value=len(data['teams']) if not data['teams'].empty else 0,
            delta="Active"
        )
    
    with col2:
        st.metric(
            label="Total Games",
            value=f"{len(data['games']):,}" if not data['games'].empty else 0,
            delta="Historical"
        )
    
    with col3:
        st.metric(
            label="Total Players",
            value=f"{len(data['players']):,}" if not data['players'].empty else 0,
            delta="All-time"
        )
    
    with col4:
        if not data['games'].empty and 'season' in data['games'].columns:
            latest_season = data['games']['season'].max()
            st.metric(
                label="Latest Season",
                value=f"{latest_season}",
                delta="Current"
            )
        else:
            st.metric(label="Latest Season", value="N/A")
    
    st.markdown("---")
    
    # Data quality indicators
    st.subheader("📈 Data Quality Indicators")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Available Datasets:**")
        for key, df in data.items():
            status = "✅" if not df.empty else "❌"
            st.write(f"{status} {key.replace('_', ' ').title()}: {len(df):,} records")
    
    with col2:
        if not data['games'].empty and 'game_date' in data['games'].columns:
            st.write("**Temporal Coverage:**")
            games_df = data['games'].copy()
            games_df['game_date'] = pd.to_datetime(games_df['game_date'], errors='coerce')
            games_df = games_df.dropna(subset=['game_date'])
            
            if not games_df.empty:
                min_date = games_df['game_date'].min()
                max_date = games_df['game_date'].max()
                st.write(f"From: {min_date.strftime('%Y-%m-%d')}")
                st.write(f"To: {max_date.strftime('%Y-%m-%d')}")
                st.write(f"Span: {(max_date - min_date).days:,} days")
    
    # Games over time
    if not data['games'].empty and 'game_date' in data['games'].columns:
        st.markdown("---")
        st.subheader("📅 Games Over Time")
        
        games_df = data['games'].copy()
        games_df['game_date'] = pd.to_datetime(games_df['game_date'], errors='coerce')
        games_df = games_df.dropna(subset=['game_date'])
        
        if not games_df.empty:
            games_df['year'] = games_df['game_date'].dt.year
            games_by_year = games_df.groupby('year').size().reset_index(name='count')
            
            fig = px.line(
                games_by_year,
                x='year',
                y='count',
                title='Number of Games per Year',
                labels={'year': 'Year', 'count': 'Number of Games'}
            )
            fig.update_traces(line_color='#1f77b4', line_width=3)
            st.plotly_chart(fig, use_container_width=True)


def show_team_analysis(data):
    """Team analysis page"""
    st.header("🏆 Team Analysis")
    
    if data['teams'].empty:
        st.warning("No team data available")
        return
    
    # Team selector
    teams_df = data['teams']
    team_names = teams_df['team_name'].tolist() if 'team_name' in teams_df.columns else []
    
    if team_names:
        selected_team = st.selectbox("Select Team", team_names)
        
        # Team info
        team_info = teams_df[teams_df['team_name'] == selected_team].iloc[0]
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Team Name", team_info.get('team_name', 'N/A'))
        with col2:
            st.metric("Abbreviation", team_info.get('abbreviation', 'N/A'))
        with col3:
            st.metric("Founded", int(team_info.get('year_founded', 0)) if pd.notna(team_info.get('year_founded')) else 'N/A')
    
    # Team statistics
    if not data['team_stats'].empty:
        st.markdown("---")
        st.subheader("📊 Team Performance Statistics")
        
        team_stats = data['team_stats'].copy()
        
        # Merge with team names
        if 'team_id' in team_stats.columns and 'team_id' in teams_df.columns:
            team_stats = team_stats.merge(
                teams_df[['team_id', 'team_name']],
                on='team_id',
                how='left'
            )
        
        # Top teams by win percentage
        if 'win_percentage' in team_stats.columns:
            top_teams = team_stats.nlargest(10, 'win_percentage')
            
            fig = px.bar(
                top_teams,
                x='team_name' if 'team_name' in top_teams.columns else 'team_id',
                y='win_percentage',
                title='Top 10 Teams by Win Percentage',
                labels={'win_percentage': 'Win %', 'team_name': 'Team'},
                color='win_percentage',
                color_continuous_scale='Blues'
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Display stats table
        st.dataframe(
            team_stats.sort_values('total_wins', ascending=False) if 'total_wins' in team_stats.columns else team_stats,
            use_container_width=True
        )


def show_game_insights(data):
    """Game insights page"""
    st.header("🎮 Game Insights")
    
    if data['games'].empty:
        st.warning("No game data available")
        return
    
    games_df = data['games'].copy()
    
    # Score distribution
    if 'home_team_score' in games_df.columns and 'away_team_score' in games_df.columns:
        st.subheader("📈 Score Distribution")
        
        games_with_scores = games_df.dropna(subset=['home_team_score', 'away_team_score'])
        
        if not games_with_scores.empty:
            col1, col2 = st.columns(2)
            
            with col1:
                fig = px.histogram(
                    games_with_scores,
                    x='home_team_score',
                    title='Home Team Score Distribution',
                    labels={'home_team_score': 'Points'},
                    nbins=50
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                fig = px.histogram(
                    games_with_scores,
                    x='away_team_score',
                    title='Away Team Score Distribution',
                    labels={'away_team_score': 'Points'},
                    nbins=50
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Score differential
            games_with_scores['score_diff'] = abs(games_with_scores['home_team_score'] - games_with_scores['away_team_score'])
            
            st.subheader("🎯 Competitive Balance")
            
            avg_diff = games_with_scores['score_diff'].mean()
            median_diff = games_with_scores['score_diff'].median()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Average Point Differential", f"{avg_diff:.1f}")
            with col2:
                st.metric("Median Point Differential", f"{median_diff:.1f}")
            with col3:
                close_games = len(games_with_scores[games_with_scores['score_diff'] <= 5])
                st.metric("Close Games (≤5 pts)", f"{close_games:,}")
            
            fig = px.histogram(
                games_with_scores,
                x='score_diff',
                title='Point Differential Distribution',
                labels={'score_diff': 'Point Differential'},
                nbins=50
            )
            st.plotly_chart(fig, use_container_width=True)


def show_home_court_advantage(data):
    """Home court advantage analysis"""
    st.header("🏠 Home Court Advantage Analysis")
    
    if data['games'].empty:
        st.warning("No game data available")
        return
    
    games_df = data['games'].copy()
    
    if 'home_team_score' in games_df.columns and 'away_team_score' in games_df.columns:
        games_with_scores = games_df.dropna(subset=['home_team_score', 'away_team_score'])
        
        if not games_with_scores.empty:
            # Calculate home wins
            games_with_scores['home_win'] = games_with_scores['home_team_score'] > games_with_scores['away_team_score']
            
            home_wins = games_with_scores['home_win'].sum()
            total_games = len(games_with_scores)
            home_win_pct = (home_wins / total_games * 100) if total_games > 0 else 0
            
            # Display metrics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Games", f"{total_games:,}")
            with col2:
                st.metric("Home Wins", f"{home_wins:,}")
            with col3:
                st.metric("Home Win %", f"{home_win_pct:.1f}%")
            
            # Visualization
            st.subheader("📊 Win Distribution")
            
            win_data = pd.DataFrame({
                'Location': ['Home', 'Away'],
                'Wins': [home_wins, total_games - home_wins],
                'Percentage': [home_win_pct, 100 - home_win_pct]
            })
            
            fig = go.Figure(data=[
                go.Pie(
                    labels=win_data['Location'],
                    values=win_data['Wins'],
                    hole=0.4,
                    marker_colors=['#1f77b4', '#ff7f0e']
                )
            ])
            fig.update_layout(title='Home vs Away Wins')
            st.plotly_chart(fig, use_container_width=True)
            
            # Statistical significance
            st.subheader("📈 Statistical Analysis")
            
            expected_pct = 50.0
            difference = home_win_pct - expected_pct
            
            st.write(f"**Expected win percentage (no advantage):** {expected_pct}%")
            st.write(f"**Actual home win percentage:** {home_win_pct:.2f}%")
            st.write(f"**Home court advantage:** {difference:+.2f} percentage points")
            
            if difference > 5:
                st.success("✅ Strong home court advantage detected!")
            elif difference > 2:
                st.info("ℹ️ Moderate home court advantage detected")
            else:
                st.warning("⚠️ Minimal home court advantage")


def show_data_explorer(data):
    """Interactive data explorer"""
    st.header("🔍 Data Explorer")
    
    # Dataset selector
    dataset_name = st.selectbox(
        "Select Dataset",
        ["Teams", "Games", "Players", "Team Stats", "Home Court Stats"]
    )
    
    # Map to data keys
    dataset_map = {
        "Teams": "teams",
        "Games": "games",
        "Players": "players",
        "Team Stats": "team_stats",
        "Home Court Stats": "home_court"
    }
    
    df = data[dataset_map[dataset_name]]
    
    if df.empty:
        st.warning(f"No data available for {dataset_name}")
        return
    
    # Display info
    st.subheader(f"📋 {dataset_name} Dataset")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Records", f"{len(df):,}")
    with col2:
        st.metric("Columns", len(df.columns))
    with col3:
        memory_mb = df.memory_usage(deep=True).sum() / 1024 / 1024
        st.metric("Memory Usage", f"{memory_mb:.2f} MB")
    
    # Column info
    with st.expander("📊 Column Information"):
        col_info = pd.DataFrame({
            'Column': df.columns,
            'Type': df.dtypes.values,
            'Non-Null': df.count().values,
            'Null': df.isnull().sum().values
        })
        st.dataframe(col_info, use_container_width=True)
    
    # Filters
    st.subheader("🔎 Filters")
    
    # Numeric columns for filtering
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    if numeric_cols:
        filter_col = st.selectbox("Filter by column", ["None"] + numeric_cols)
        
        if filter_col != "None":
            col_min = float(df[filter_col].min())
            col_max = float(df[filter_col].max())
            
            filter_range = st.slider(
                f"Select {filter_col} range",
                col_min,
                col_max,
                (col_min, col_max)
            )
            
            df = df[(df[filter_col] >= filter_range[0]) & (df[filter_col] <= filter_range[1])]
    
    # Display data
    st.subheader("📄 Data Preview")
    st.dataframe(df, use_container_width=True)
    
    # Download
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download as CSV",
        data=csv,
        file_name=f"{dataset_name.lower().replace(' ', '_')}.csv",
        mime="text/csv"
    )


if __name__ == "__main__":
    main()
