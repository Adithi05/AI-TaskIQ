import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib
import os

# Load dataset
df = pd.read_csv("models/task_data.csv")

# Features & Labels
X = df["description"]
y = df["size"]

# Create TF-IDF + Logistic Regression pipeline
model = Pipeline([
    ("tfidf", TfidfVectorizer(stop_words='english')),
    ("clf", LogisticRegression(max_iter=300))
])

# Train the model
model.fit(X, y)

# Save the model
os.makedirs("models", exist_ok=True)
joblib.dump(model, "models/task_size_model.pkl")

print("✅ Model trained and saved successfully!")
