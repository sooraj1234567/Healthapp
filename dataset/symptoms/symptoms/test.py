import pandas as pd
import numpy as np
import pickle
import ast
import os

# Set base path
base_path = r"e:\projects_2025-2026\python\symptoms"

def load_artifacts():
    model_path = os.path.join(base_path, "medicine_model.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError("Model file not found. Please run recommendation_system.py first.")
        
    with open(model_path, 'rb') as f:
        artifacts = pickle.load(f)
    return artifacts['model'], artifacts['le'], artifacts['columns']

def load_info_data():
    medications_df = pd.read_csv(os.path.join(base_path, "medications.csv"))
    description_df = pd.read_csv(os.path.join(base_path, "description.csv"))
    precautions_df = pd.read_csv(os.path.join(base_path, "precautions_df.csv"))
    diets_df = pd.read_csv(os.path.join(base_path, "diets.csv"))
    return medications_df, description_df, precautions_df, diets_df

def get_recommendations(disease, medications_df, description_df, precautions_df, diets_df):
    # Description
    description = description_df[description_df['Disease'] == disease]['Description'].values
    description = description[0] if len(description) > 0 else "No description available."
    
    # Precautions
    precautions = precautions_df[precautions_df['Disease'] == disease]
    p_list = []
    if not precautions.empty:
        p_list = [precautions[f'Precaution_{i}'].values[0] for i in range(1, 5) if f'Precaution_{i}' in precautions.columns]
        p_list = [p for p in p_list if str(p) != 'nan' and p != '']

    # Medications
    meds = medications_df[medications_df['Disease'] == disease]['Medication'].values
    meds_list = ast.literal_eval(meds[0]) if len(meds) > 0 else []
        
    # Diets
    diets = diets_df[diets_df['Disease'] == disease]['Diet'].values
    diet_list = ast.literal_eval(diets[0]) if len(diets) > 0 else []
        
    return description, p_list, meds_list, diet_list

def test_system():
    print("--- Inference Engine (Testing Mode) ---")
    
    try:
        model, le, symptom_columns = load_artifacts()
        med_df, desc_df, prec_df, diet_df = load_info_data()
        print("Success! Model and data loaded.")
    except Exception as e:
        print(f"Error: {e}")
        return

    while True:
        print("\nEnter symptoms (e.g. fatigue, vomiting, headache, skin rash) or 'exit':")
        user_input = input(">> ").lower().strip()
        
        if user_input == 'exit':
            break
            
        user_symptoms_raw = [s.strip() for s in user_input.split(",")]
        
        # Create input vector
        input_vector = np.zeros(len(symptom_columns))
        found = False
        for raw_symptom in user_symptoms_raw:
            # Handle both "skin rash" and "skin_rash"
            formatted_symptom = raw_symptom.replace(" ", "_")
            if formatted_symptom in symptom_columns:
                input_vector[list(symptom_columns).index(formatted_symptom)] = 1
                found = True
            else:
                # Feedback using the user's own format
                print(f"Warning: '{raw_symptom}' not found in database.")
        
        if not found:
            print("Symptoms not recognized. Try again.")
            continue
            
        # Predict
        predicted_idx = model.predict([input_vector])[0]
        disease = le.inverse_transform([predicted_idx])[0]
        
        # Get recommendations
        desc, precautions, meds, diets = get_recommendations(disease, med_df, desc_df, prec_df, diet_df)
        
        print(f"\nDIAGNOSIS: {disease}")
        print("-" * 30)
        print(f"Description: {desc}")
        print(f"Medications: {', '.join(meds)}")
        print(f"Precautions: {', '.join(precautions)}")
        print(f"Recommended Diet: {', '.join(diets)}")
        print("-" * 30)

if __name__ == "__main__":
    test_system()
