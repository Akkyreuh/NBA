# NBA DataLake Project

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Créer un fichier `.env` avec vos credentials Kaggle :

```
KAGGLE_USERNAME=your_username
KAGGLE_KEY=your_api_key
```

## Utilisation

### 1. Télécharger les données

```bash
python src/ingestion/kaggle_download.py
```

### 2. Lancer le pipeline ETL

```bash
python src/etl/simple_pipeline.py
```

### 3. Démarrer le dashboard

```bash
python src/dashboard/dash_app.py
```

Accéder au dashboard : http://127.0.0.1:8050
