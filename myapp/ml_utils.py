import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
import ast
import os
import pickle
from django.conf import settings

# Define paths based on Django settings
BASE_DIR = settings.BASE_DIR
DATA_DIR = os.path.join(BASE_DIR, 'dataset', 'symptoms', 'symptoms')
MODEL_PATH = os.path.join(DATA_DIR, "medicine_model.pkl")

class RecommendationSystem:
    def __init__(self):
        self.model = None
        self.le = None
        self.symptom_columns = None
        self.medications_df = None
        self.description_df = None
        self.precautions_df = None
        self.diets_df = None

        self._load_or_train_model()
        self._load_aux_data()

    def _load_data_files(self):
        """Loads the raw CSV files."""
        try:
            training_df = pd.read_csv(os.path.join(DATA_DIR, "Training.csv"))
            return training_df
        except FileNotFoundError:
            raise FileNotFoundError(f"Could not find Training.csv in {DATA_DIR}")

    def _load_aux_data(self):
        """Loads auxiliary dataframes for recommendations."""
        try:
            self.medications_df = pd.read_csv(os.path.join(DATA_DIR, "medications.csv"))
            self.description_df = pd.read_csv(os.path.join(DATA_DIR, "description.csv"))
            self.precautions_df = pd.read_csv(os.path.join(DATA_DIR, "precautions_df.csv"))
            self.diets_df = pd.read_csv(os.path.join(DATA_DIR, "diets.csv"))
        except Exception as e:
            print(f"Error loading auxiliary data: {e}")

    def _train_model(self, df):
        """Trains the SVC model."""
        X = df.drop('prognosis', axis=1)
        y = df['prognosis']

        le = LabelEncoder()
        y_encoded = le.fit_transform(y)

        model = SVC(kernel='linear')
        model.fit(X, y_encoded)

        return model, le, X.columns

    def _load_or_train_model(self):
        """Loads existing model or trains a new one."""
        if os.path.exists(MODEL_PATH):
            try:
                with open(MODEL_PATH, 'rb') as f:
                    data = pickle.load(f)
                    self.model = data['model']
                    self.le = data['le']
                    self.symptom_columns = data['columns']
                # print("Model loaded from disk.")
            except Exception as e:
                print(f"Error loading model: {e}. Retraining...")
                self._force_train()
        else:
            # print("Model not found. Training new model...")
            self._force_train()

    def _force_train(self):
        training_df = self._load_data_files()
        self.model, self.le, self.symptom_columns = self._train_model(training_df)
        
        # Save
        try:
            with open(MODEL_PATH, 'wb') as f:
                pickle.dump({
                    'model': self.model,
                    'le': self.le,
                    'columns': self.symptom_columns
                }, f)
            # print("Model saved to disk.")
        except Exception as e:
            print(f"Error saving model: {e}")

    def get_recommendations(self, disease):
        """Fetches description, precautions, medications, and diet for a disease."""
        # Description
        desc_rows = self.description_df[self.description_df['Disease'] == disease]['Description'].values
        description = desc_rows[0] if len(desc_rows) > 0 else "No description available."

        # Precautions
        precautions = self.precautions_df[self.precautions_df['Disease'] == disease]
        p_list = []
        if not precautions.empty:
            raw_p = [precautions['Precaution_1'].values[0], precautions['Precaution_2'].values[0],
                     precautions['Precaution_3'].values[0], precautions['Precaution_4'].values[0]]
            p_list = [p for p in raw_p if str(p) != 'nan']

        # Medications
        meds_rows = self.medications_df[self.medications_df['Disease'] == disease]['Medication'].values
        meds_list = []
        if len(meds_rows) > 0:
            try:
                meds_list = ast.literal_eval(meds_rows[0])
            except:
                meds_list = [meds_rows[0]] # Fallback if not a list string

        # Diets
        diet_rows = self.diets_df[self.diets_df['Disease'] == disease]['Diet'].values
        diet_list = []
        if len(diet_rows) > 0:
            try:
                diet_list = ast.literal_eval(diet_rows[0])
            except:
                diet_list = [diet_rows[0]]

        return description, p_list, meds_list, diet_list

    def predict(self, user_symptoms):
        """
        Args:
            user_symptoms (list of str): e.g. ['itching', 'skin_rash']
        Returns:
            dict with disease, description, medications, precautions, diet
        """
        if not self.model:
            return {"error": "Model not loaded"}

        # Normalize input
        user_symptoms_formatted = [s.strip().replace(" ", "_") for s in user_symptoms]

        # Create input vector
        input_vector = np.zeros(len(self.symptom_columns))
        found_any = False
        
        for symptom in user_symptoms_formatted:
            if symptom in self.symptom_columns:
                idx = list(self.symptom_columns).index(symptom)
                input_vector[idx] = 1
                found_any = True
        
        if not found_any:
            return {"error": "No matching symptoms found. Please check spelling or try different terms."}

        # Predict
        prediction_encoded = self.model.predict([input_vector])
        predicted_disease = self.le.inverse_transform(prediction_encoded)[0]

        description, precautions, meds, diets = self.get_recommendations(predicted_disease)

        return {
            "disease": predicted_disease,
            "description": description,
            "medications": meds,
            "precautions": precautions,
            "diet": diets,
            "found_symptoms": [s for s in user_symptoms_formatted if s in self.symptom_columns]
        }

# Singleton instance to avoid reloading overhead on every request
recommender = RecommendationSystem()
