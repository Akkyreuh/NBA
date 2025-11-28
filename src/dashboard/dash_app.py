"""
Dashboard web interactif pour la visualisation des données NBA (couche Insight du DataLake)
"""

import dash
from dash import dcc, html, Input, Output, dash_table
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path
import numpy as np

data_dir = Path("./data/processed")

try:
    teams_df = pd.read_csv(data_dir / "teams_clean.csv")
    games_df = pd.read_csv(data_dir / "games_clean.csv")
    players_df = pd.read_csv(data_dir / "players_clean.csv")
    home_court_df = pd.read_csv(data_dir / "home_court_advantage.csv")
    
    games_df['game_date'] = pd.to_datetime(games_df['game_date'])
    games_df['year'] = games_df['game_date'].dt.year
    
    print(f"Data loaded: {len(teams_df)} teams, {len(games_df):,} games, {len(players_df):,} players")
except Exception as e:
    print(f"Error loading data: {e}")
    teams_df = pd.DataFrame()
    games_df = pd.DataFrame()
    players_df = pd.DataFrame()
    home_court_df = pd.DataFrame()

app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.title = "NBA DataLake Dashboard"

colors = {
    'background': '#f8f9fa',
    'text': '#212529',
    'primary': '#1f77b4',
    'secondary': '#ff7f0e',
    'success': '#2ca02c',
    'danger': '#d62728'
}

app.layout = html.Div(style={'backgroundColor': colors['background'], 'fontFamily': 'Arial, sans-serif'}, children=[
    
    html.Div([
        html.H1("Tableau de Bord NBA DataLake", 
                style={'textAlign': 'center', 'color': colors['primary'], 'padding': '20px'}),
        html.H3("Architecture Big Data : Ingestion, Persistance, Traitement et Insights",
                style={'textAlign': 'center', 'color': colors['text'], 'fontWeight': 'normal'})
    ]),
    
    html.Hr(),
    
    html.Div([
        html.Div([
            html.Div([
                html.H3(f"{len(teams_df)}", style={'color': colors['primary'], 'margin': '0'}),
                html.P("Équipes", style={'margin': '5px 0'})
            ], style={'textAlign': 'center', 'padding': '20px', 'backgroundColor': 'white', 
                     'borderRadius': '10px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'})
        ], style={'width': '23%', 'display': 'inline-block', 'margin': '1%'}),
        
        html.Div([
            html.Div([
                html.H3(f"{len(games_df):,}", style={'color': colors['secondary'], 'margin': '0'}),
                html.P("Matchs", style={'margin': '5px 0'})
            ], style={'textAlign': 'center', 'padding': '20px', 'backgroundColor': 'white',
                     'borderRadius': '10px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'})
        ], style={'width': '23%', 'display': 'inline-block', 'margin': '1%'}),
        
        html.Div([
            html.Div([
                html.H3(f"{len(players_df):,}", style={'color': colors['success'], 'margin': '0'}),
                html.P("Joueurs", style={'margin': '5px 0'})
            ], style={'textAlign': 'center', 'padding': '20px', 'backgroundColor': 'white',
                     'borderRadius': '10px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'})
        ], style={'width': '23%', 'display': 'inline-block', 'margin': '1%'}),
        
        html.Div([
            html.Div([
                html.H3(f"{home_court_df['home_win_percentage'].iloc[0]:.1f}%" if not home_court_df.empty else "N/A", 
                       style={'color': colors['danger'], 'margin': '0'}),
                html.P("Taux Victoire Domicile", style={'margin': '5px 0'})
            ], style={'textAlign': 'center', 'padding': '20px', 'backgroundColor': 'white',
                     'borderRadius': '10px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'})
        ], style={'width': '23%', 'display': 'inline-block', 'margin': '1%'}),
    ], style={'padding': '20px'}),
    
    dcc.Tabs(id='tabs', value='tab-overview', children=[
        dcc.Tab(label='Vue d\'ensemble', value='tab-overview'),
        dcc.Tab(label='Avantage du Terrain', value='tab-home-court'),
        dcc.Tab(label='Tendances Historiques', value='tab-trends'),
        dcc.Tab(label='Analyse des Scores', value='tab-scores'),
        dcc.Tab(label='Analyse Avancée', value='tab-advanced'),
        dcc.Tab(label='Explorateur de Données', value='tab-data'),
    ], style={'padding': '10px 20px'}),
    
    html.Div(id='tabs-content', style={'padding': '20px'})
])


@app.callback(Output('tabs-content', 'children'),
              Input('tabs', 'value'))
def render_content(tab):
    if tab == 'tab-overview':
        return render_overview()
    elif tab == 'tab-home-court':
        return render_home_court()
    elif tab == 'tab-trends':
        return render_trends()
    elif tab == 'tab-scores':
        return render_scores()
    elif tab == 'tab-advanced':
        return render_advanced_analysis()
    elif tab == 'tab-data':
        return render_data_explorer()


def render_overview():
    if not games_df.empty and 'year' in games_df.columns:
        games_by_year = games_df.groupby('year').size().reset_index(name='count')
        
        fig = px.line(games_by_year, x='year', y='count',
                     title='Matchs NBA par Année (1946-2024)',
                     labels={'year': 'Année', 'count': 'Nombre de Matchs'})
        fig.update_traces(line_color=colors['primary'], line_width=3)
        fig.update_layout(hovermode='x unified')
        
        return html.Div([
            html.H2("Vue d'ensemble du Dataset", style={'color': colors['text']}),
            html.P(f"Analyse de {len(games_df):,} matchs du {games_df['game_date'].min().date()} au {games_df['game_date'].max().date()}"),
            dcc.Graph(figure=fig),
            
            html.Div([
                html.H3("Insights Clés", style={'marginTop': '30px'}),
                html.Ul([
                    html.Li(f"Le dataset couvre {games_df['year'].max() - games_df['year'].min()} années d'histoire NBA"),
                    html.Li(f"Moyenne de {games_df.groupby('year').size().mean():.0f} matchs par saison"),
                    html.Li(f"La saison record compte {games_df.groupby('year').size().max()} matchs"),
                    html.Li(f"Les équipes à domicile gagnent {home_court_df['home_win_percentage'].iloc[0]:.1f}% des matchs" if not home_court_df.empty else "")
                ])
            ])
        ])
    
    return html.Div([html.P("Aucune donnée disponible")])


def render_home_court():
    if home_court_df.empty:
        return html.Div([html.P("Aucune donnée disponible")])
    
    home_wins = home_court_df['home_wins'].iloc[0]
    away_wins = home_court_df['away_wins'].iloc[0]
    home_pct = home_court_df['home_win_percentage'].iloc[0]
    
    fig_pie = go.Figure(data=[go.Pie(
        labels=['Victoires Domicile', 'Victoires Extérieur'],
        values=[home_wins, away_wins],
        marker_colors=[colors['primary'], colors['secondary']],
        hole=0.4
    )])
    fig_pie.update_layout(title='Distribution Victoires Domicile vs Extérieur')
    
    fig_bar = go.Figure(data=[
        go.Bar(name='% Victoires', x=['Domicile', 'Extérieur'], y=[home_pct, 100-home_pct],
               marker_color=[colors['primary'], colors['secondary']])
    ])
    fig_bar.add_hline(y=50, line_dash="dash", line_color="red", 
                     annotation_text="Attendu (50%)")
    fig_bar.update_layout(title='Avantage du Terrain', yaxis_title='Pourcentage de Victoires (%)')
    
    return html.Div([
        html.H2("Analyse de l'Avantage du Terrain", style={'color': colors['text']}),
        
        html.Div([
            html.Div([dcc.Graph(figure=fig_pie)], style={'width': '48%', 'display': 'inline-block'}),
            html.Div([dcc.Graph(figure=fig_bar)], style={'width': '48%', 'display': 'inline-block', 'float': 'right'})
        ]),
        
        html.Div([
            html.H3("Analyse Statistique", style={'marginTop': '30px'}),
            html.P(f"Pourcentage de victoires attendu (sans avantage) : 50.0%"),
            html.P(f"Pourcentage réel de victoires à domicile : {home_pct:.2f}%", style={'fontWeight': 'bold', 'color': colors['primary']}),
            html.P(f"Avantage du terrain : +{home_pct - 50:.2f} points de pourcentage", 
                  style={'fontWeight': 'bold', 'fontSize': '18px', 'color': colors['success']}),
            html.Hr(),
            html.P("Fort avantage du terrain détecté ! Ceci est statistiquement significatif et représente un facteur compétitif majeur dans les matchs NBA.",
                  style={'backgroundColor': '#d4edda', 'padding': '15px', 'borderRadius': '5px', 'border': '1px solid #c3e6cb'})
        ])
    ])


def render_trends():
    if games_df.empty:
        return html.Div([html.P("Aucune donnée disponible")])
    
    games_by_year = games_df.groupby('year').size().reset_index(name='count')
    
    fig = px.area(games_by_year, x='year', y='count',
                 title='Croissance de la NBA au Fil du Temps',
                 labels={'year': 'Année', 'count': 'Nombre de Matchs'})
    fig.update_traces(line_color=colors['primary'], fillcolor='rgba(31, 119, 180, 0.3)')
    
    if 'season' in games_df.columns:
        season_counts = games_df.groupby('season').size().reset_index(name='count')
        fig2 = px.bar(season_counts.tail(20), x='season', y='count',
                     title='Matchs par Saison (20 Dernières Saisons)',
                     labels={'season': 'Saison', 'count': 'Nombre de Matchs'})
        fig2.update_traces(marker_color=colors['secondary'])
    else:
        fig2 = None
    
    return html.Div([
        html.H2("Tendances Historiques", style={'color': colors['text']}),
        dcc.Graph(figure=fig),
        dcc.Graph(figure=fig2) if fig2 else html.Div(),
        
        html.Div([
            html.H3("Insights de Croissance"),
            html.Ul([
                html.Li(f"La NBA est passée de {games_by_year['count'].min()} matchs dans les premières années à {games_by_year['count'].max()} lors des saisons record"),
                html.Li(f"Le taux de croissance annuel moyen démontre l'expansion de la ligue et l'augmentation du calendrier"),
                html.Li("Les pics notables correspondent aux expansions de la ligue et aux changements de format")
            ])
        ])
    ])


def render_scores():
    if games_df.empty or 'pts_home' not in games_df.columns:
        return html.Div([html.P("Aucune donnée de score disponible")])
    
    games_with_scores = games_df.dropna(subset=['pts_home', 'pts_away'])
    
    if games_with_scores.empty:
        return html.Div([html.P("Aucune donnée de score disponible")])
    
    fig1 = px.histogram(games_with_scores, x='pts_home', nbins=50,
                       title='Distribution des Scores à Domicile',
                       labels={'pts_home': 'Points'})
    fig1.update_traces(marker_color=colors['primary'])
    
    fig2 = px.histogram(games_with_scores, x='pts_away', nbins=50,
                       title='Distribution des Scores à l\'Extérieur',
                       labels={'pts_away': 'Points'})
    fig2.update_traces(marker_color=colors['secondary'])
    
    games_with_scores['point_diff'] = abs(games_with_scores['pts_home'] - games_with_scores['pts_away'])
    
    fig3 = px.histogram(games_with_scores, x='point_diff', nbins=50,
                       title='Distribution de l\'Écart de Points',
                       labels={'point_diff': 'Écart de Points'})
    fig3.update_traces(marker_color=colors['success'])
    
    close_games = len(games_with_scores[games_with_scores['point_diff'] <= 5])
    blowouts = len(games_with_scores[games_with_scores['point_diff'] > 20])
    normal = len(games_with_scores) - close_games - blowouts
    
    fig4 = go.Figure(data=[
        go.Bar(x=['Matchs Serrés\n(≤5 pts)', 'Matchs Normaux\n(6-20 pts)', 'Matchs À Sens Unique\n(>20 pts)'],
               y=[close_games, normal, blowouts],
               marker_color=[colors['success'], colors['primary'], colors['danger']])
    ])
    fig4.update_layout(title='Compétitivité des Matchs', yaxis_title='Nombre de Matchs')
    
    return html.Div([
        html.H2("Analyse des Scores", style={'color': colors['text']}),
        
        html.Div([
            html.Div([dcc.Graph(figure=fig1)], style={'width': '48%', 'display': 'inline-block'}),
            html.Div([dcc.Graph(figure=fig2)], style={'width': '48%', 'display': 'inline-block', 'float': 'right'})
        ]),
        
        html.Div([
            html.Div([dcc.Graph(figure=fig3)], style={'width': '48%', 'display': 'inline-block'}),
            html.Div([dcc.Graph(figure=fig4)], style={'width': '48%', 'display': 'inline-block', 'float': 'right'})
        ]),
        
        html.Div([
            html.H3("Insights des Scores"),
            html.Ul([
                html.Li(f"Score moyen à domicile : {games_with_scores['pts_home'].mean():.1f} points"),
                html.Li(f"Score moyen à l'extérieur : {games_with_scores['pts_away'].mean():.1f} points"),
                html.Li(f"Écart de points moyen : {games_with_scores['point_diff'].mean():.1f} points"),
                html.Li(f"Matchs serrés (≤5 pts) : {close_games:,} ({close_games/len(games_with_scores)*100:.1f}%)"),
                html.Li(f"Matchs à sens unique (>20 pts) : {blowouts:,} ({blowouts/len(games_with_scores)*100:.1f}%)")
            ])
        ])
    ])


def render_advanced_analysis():
    if games_df.empty:
        return html.Div([html.P("Aucune donnée disponible")])
    
    games_with_stats = games_df.dropna(subset=['pts_home', 'pts_away', 'wl_home']).copy()
    
    if games_with_stats.empty:
        return html.Div([html.P("Données insuffisantes")])
    
    games_with_stats['decade'] = (games_with_stats['year'] // 10) * 10
    games_with_stats['total_points'] = games_with_stats['pts_home'] + games_with_stats['pts_away']
    games_with_stats['point_diff'] = abs(games_with_stats['pts_home'] - games_with_stats['pts_away'])
    
    team_stats = []
    for team_name in games_with_stats['team_name_home'].unique():
        home_games = games_with_stats[games_with_stats['team_name_home'] == team_name]
        away_games = games_with_stats[games_with_stats['team_name_away'] == team_name]
        
        if len(home_games) + len(away_games) < 10:
            continue
        
        home_wins = (home_games['wl_home'] == 'W').sum()
        away_wins = (away_games['wl_away'] == 'W').sum()
        total_games = len(home_games) + len(away_games)
        
        pts_scored_home = home_games['pts_home'].mean()
        pts_scored_away = away_games['pts_away'].mean()
        pts_allowed_home = home_games['pts_away'].mean()
        pts_allowed_away = away_games['pts_home'].mean()
        
        team_stats.append({
            'team': team_name,
            'win_pct': (home_wins + away_wins) / total_games * 100,
            'home_win_pct': home_wins / len(home_games) * 100 if len(home_games) > 0 else 0,
            'away_win_pct': away_wins / len(away_games) * 100 if len(away_games) > 0 else 0,
            'pts_scored': (pts_scored_home + pts_scored_away) / 2,
            'pts_allowed': (pts_allowed_home + pts_allowed_away) / 2,
            'total_games': total_games
        })
    
    team_df = pd.DataFrame(team_stats)
    
    if team_df.empty:
        return html.Div([html.P("Données insuffisantes")])
    
    team_df['home_advantage'] = team_df['home_win_pct'] - team_df['away_win_pct']
    team_df['net_rating'] = team_df['pts_scored'] - team_df['pts_allowed']
    
    top_teams = team_df[team_df['win_pct'] > 55].copy()
    
    fig1 = px.scatter(top_teams, 
                     x='pts_scored', 
                     y='pts_allowed',
                     size='win_pct',
                     color='net_rating',
                     hover_data=['team', 'win_pct'],
                     title='Profils des Équipes Performantes (>55% victoires)',
                     labels={'pts_scored': 'Points Marqués (moy)', 
                            'pts_allowed': 'Points Encaissés (moy)',
                            'net_rating': 'Différentiel Net'},
                     color_continuous_scale='RdYlGn')
    fig1.add_shape(type='line', x0=team_df['pts_scored'].min(), y0=team_df['pts_scored'].min(),
                   x1=team_df['pts_scored'].max(), y1=team_df['pts_scored'].max(),
                   line=dict(dash='dash', color='gray'))
    fig1.update_layout(height=500)
    
    decade_stats = games_with_stats.groupby('decade').agg({
        'total_points': 'mean',
        'point_diff': 'mean',
        'game_id': 'count'
    }).reset_index()
    decade_stats.columns = ['decade', 'avg_total_points', 'avg_point_diff', 'num_games']
    
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=decade_stats['decade'], y=decade_stats['avg_total_points'],
                             mode='lines+markers', name='Points Totaux Moyens',
                             line=dict(color=colors['primary'], width=3)))
    fig2.update_layout(title='Évolution du Scoring par Décennie',
                      xaxis_title='Décennie',
                      yaxis_title='Points Totaux Moyens par Match',
                      hovermode='x unified')
    
    fig3 = px.scatter(team_df[team_df['total_games'] > 50],
                     x='home_advantage',
                     y='win_pct',
                     size='total_games',
                     hover_data=['team'],
                     title='Avantage du Terrain vs Performance Globale',
                     labels={'home_advantage': 'Avantage Domicile (% pts)',
                            'win_pct': 'Taux de Victoire Global (%)'})
    fig3.add_vline(x=0, line_dash="dash", line_color="red")
    fig3.update_layout(height=400)
    
    competitiveness = games_with_stats.groupby('decade').apply(
        lambda x: (x['point_diff'] <= 5).sum() / len(x) * 100
    ).reset_index(name='close_game_pct')
    
    fig4 = px.bar(competitiveness, x='decade', y='close_game_pct',
                 title='Compétitivité : % de Matchs Serrés (≤5 pts) par Décennie',
                 labels={'decade': 'Décennie', 'close_game_pct': '% Matchs Serrés'},
                 color='close_game_pct',
                 color_continuous_scale='Blues')
    
    offensive_teams = top_teams.nlargest(min(5, len(top_teams)), 'pts_scored')[['team', 'pts_scored', 'win_pct']] if len(top_teams) > 0 else pd.DataFrame()
    defensive_teams = top_teams.nsmallest(min(5, len(top_teams)), 'pts_allowed')[['team', 'pts_allowed', 'win_pct']] if len(top_teams) > 0 else pd.DataFrame()
    
    return html.Div([
        html.H2("Analyse Avancée : Croisements Multi-Dimensionnels", style={'color': colors['text']}),
        
        html.Div([
            html.H3("Question 1 : Quels sont les profils d'équipes gagnantes ?"),
            html.P("Analyse croisée : Performance × Style de jeu (Offensif vs Défensif)"),
            dcc.Graph(figure=fig1),
            html.Div([
                html.P("Interprétation : Les équipes au-dessus de la ligne diagonale privilégient l'attaque, celles en-dessous la défense."),
                html.P(f"Top 5 équipes offensives : {', '.join(offensive_teams['team'].tolist()) if not offensive_teams.empty else 'N/A'}"),
                html.P(f"Top 5 équipes défensives : {', '.join(defensive_teams['team'].tolist()) if not defensive_teams.empty else 'N/A'}"),
            ], style={'backgroundColor': '#e7f3ff', 'padding': '15px', 'borderRadius': '5px', 'marginTop': '10px'})
        ]),
        
        html.Hr(style={'margin': '40px 0'}),
        
        html.Div([
            html.H3("Question 2 : Le jeu est-il devenu plus offensif ?"),
            html.P("Analyse temporelle : Évolution du scoring × Décennies"),
            dcc.Graph(figure=fig2),
            html.Div([
                html.P(f"Scoring moyen années 1950 : {decade_stats[decade_stats['decade']==1950]['avg_total_points'].values[0]:.1f} pts" if 1950 in decade_stats['decade'].values else ""),
                html.P(f"Scoring moyen années 2020 : {decade_stats[decade_stats['decade']==2020]['avg_total_points'].values[0]:.1f} pts" if 2020 in decade_stats['decade'].values else ""),
                html.P(f"Augmentation : +{decade_stats['avg_total_points'].iloc[-1] - decade_stats['avg_total_points'].iloc[0]:.1f} points par match", 
                      style={'fontWeight': 'bold', 'color': colors['success']})
            ], style={'backgroundColor': '#d4edda', 'padding': '15px', 'borderRadius': '5px', 'marginTop': '10px'})
        ]),
        
        html.Hr(style={'margin': '40px 0'}),
        
        html.Div([
            html.Div([
                html.H3("Question 3 : L'avantage domicile dépend-il de la performance ?"),
                html.P("Corrélation : Avantage du terrain × Taux de victoire"),
                dcc.Graph(figure=fig3),
            ], style={'width': '48%', 'display': 'inline-block'}),
            
            html.Div([
                html.H3("Question 4 : Les matchs sont-ils plus compétitifs ?"),
                html.P("Évolution de la parité : % matchs serrés × Temps"),
                dcc.Graph(figure=fig4),
            ], style={'width': '48%', 'display': 'inline-block', 'float': 'right'})
        ]),
        
        html.Hr(style={'margin': '40px 0'}),
        
        html.Div([
            html.H3("Synthèse des Insights"),
            html.Ul([
                html.Li(f"Profils gagnants : {len(top_teams)} équipes avec >55% victoires identifiées"),
                html.Li(f"Évolution offensive : +{decade_stats['avg_total_points'].iloc[-1] - decade_stats['avg_total_points'].iloc[0]:.1f} pts/match depuis 1950"),
                html.Li(f"Compétitivité actuelle : {competitiveness['close_game_pct'].iloc[-1]:.1f}% de matchs serrés"),
                html.Li("Corrélation avantage domicile/performance : visible dans le scatter plot")
            ])
        ], style={'backgroundColor': '#fff3cd', 'padding': '20px', 'borderRadius': '5px'})
    ])


def render_data_explorer():
    return html.Div([
        html.H2("Explorateur de Données", style={'color': colors['text']}),
        
        html.H3("Dataset Équipes"),
        dash_table.DataTable(
            data=teams_df.head(10).to_dict('records'),
            columns=[{'name': i, 'id': i} for i in teams_df.columns],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'left', 'padding': '10px'},
            style_header={'backgroundColor': colors['primary'], 'color': 'white', 'fontWeight': 'bold'}
        ),
        
        html.H3("Dataset Matchs (Échantillon)", style={'marginTop': '30px'}),
        dash_table.DataTable(
            data=games_df.head(10).to_dict('records'),
            columns=[{'name': i, 'id': i} for i in games_df.columns],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'left', 'padding': '10px'},
            style_header={'backgroundColor': colors['secondary'], 'color': 'white', 'fontWeight': 'bold'}
        ),
        
        html.Div([
            html.H3("Statistiques du Dataset", style={'marginTop': '30px'}),
            html.P(f"Total d'enregistrements : {len(teams_df)} équipes, {len(games_df):,} matchs, {len(players_df):,} joueurs"),
            html.P(f"Période couverte : {games_df['game_date'].min().date()} au {games_df['game_date'].max().date()}"),
            html.P(f"Qualité des données : {(1 - games_df.isnull().sum().sum() / (len(games_df) * len(games_df.columns))) * 100:.1f}% complètes")
        ])
    ])


if __name__ == '__main__':
    print("\n" + "="*60)
    print("NBA DataLake Dashboard Starting...")
    print("="*60)
    print("\nOpen your browser and go to: http://127.0.0.1:8050")
    print("\nPress Ctrl+C to stop the server")
    print("="*60 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=8050)
