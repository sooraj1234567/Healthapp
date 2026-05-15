import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
import ast
import ast
import os
import pickle

# Set base path
base_path = r"D:\django projects\Health - Copy\myproject\dataset\symptoms\symptoms"

def load_data():
    # Load primary datasets
    training_df = pd.read_csv(os.path.join(base_path, "Training.csv"))
    medications_df = pd.read_csv(os.path.join(base_path, "medications.csv"))
    description_df = pd.read_csv(os.path.join(base_path, "description.csv"))
    precautions_df = pd.read_csv(os.path.join(base_path, "precautions_df.csv"))
    diets_df = pd.read_csv(os.path.join(base_path, "diets.csv"))
    
    return training_df, medications_df, description_df, precautions_df, diets_df

def train_model(df):
    # Features and Target
    X = df.drop('prognosis', axis=1)
    y = df['prognosis']
    
    # Encode Target
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    # Train SVC Model
    model = SVC(kernel='linear')
    model.fit(X, y_encoded)
    
    return model, le, X.columns

def get_recommendations(disease, medications_df, description_df, precautions_df, diets_df):
    # Get Description
    description = description_df[description_df['Disease'] == disease]['Description'].values
    description = description[0] if len(description) > 0 else "No description available."
    
    # Get Precautions
    precautions = precautions_df[precautions_df['Disease'] == disease]
    if not precautions.empty:
        p_list = [precautions['Precaution_1'].values[0], precautions['Precaution_2'].values[0], 
                  precautions['Precaution_3'].values[0], precautions['Precaution_4'].values[0]]
        p_list = [p for p in p_list if str(p) != 'nan']
    else:
        p_list = []
        
    # Get Medications
    meds = medications_df[medications_df['Disease'] == disease]['Medication'].values
    if len(meds) > 0:
        # Convert string representation of list to actual list
        meds_list = ast.literal_eval(meds[0])
    else:
        meds_list = []
        
    # Get Diets
    diets = diets_df[diets_df['Disease'] == disease]['Diet'].values
    if len(diets) > 0:
        diet_list = ast.literal_eval(diets[0])
    else:
        diet_list = []
        
    return description, p_list, meds_list, diet_list

def main():
    print("--- Medicine Recommendation System ---")
    print("Loading data and training model...")
    
    try:
        training_df, medications_df, description_df, precautions_df, diets_df = load_data()
        model, le, symptom_columns = train_model(training_df)
        
        # Save model and artifacts
        with open(os.path.join(base_path, "medicine_model.pkl"), 'wb') as f:
            pickle.dump({
                'model': model,
                'le': le,
                'columns': symptom_columns
            }, f)
        print("Model saved to medicine_model.pkl")
            
    except Exception as e:
        print(f"Error loading data: {e}")
        return

    print("Success! System is ready.")
    
    while True:
        print("\nPlease enter your symptoms separated by commas (e.g., itching, skin rash, fatigue).")
        print("Type 'exit' to quit.")
        user_input = input("Your Symptoms: ").lower().strip()
        
        if user_input == 'exit':
            break
        
        # Parse symptoms: handle both "skin rash" and "skin_rash"
        user_symptoms_raw = [s.strip() for s in user_input.split(",")]
        
        # Create input vector
        input_vector = np.zeros(len(symptom_columns))
        found_any = False
        for raw_symptom in user_symptoms_raw:
            # Try matching with underscores
            formatted_symptom = raw_symptom.replace(" ", "_")
            if formatted_symptom in symptom_columns:
                idx = list(symptom_columns).index(formatted_symptom)
                input_vector[idx] = 1
                found_any = True
            else:
                print(f"Warning: Symptom '{raw_symptom}' not recognized by the system.")
        
        if not found_any:
            print("No valid symptoms detected. Please try again with common symptom names.")
            continue
            
        # Predict
        prediction_encoded = model.predict([input_vector])
        predicted_disease = le.inverse_transform(prediction_encoded)[0]
        
        # Get Info
        desc, precautions, meds, diets = get_recommendations(predicted_disease, medications_df, description_df, precautions_df, diets_df)
        
        # Display Results
        print("\n" + "="*50)
        print(f"DIAGNOSED DISEASE: {predicted_disease}")
        print("="*50)
        print(f"\nDESCRIPTION:")
        print(desc)
        
        print(f"\nRECOMMENDED MEDICATIONS:")
        for m in meds:
            print(f"- {m}")
            
        print(f"\nPRECAUTIONS:")
        for p in precautions:
            print(f"- {p}")
            
        print(f"\nRECOMMENDED DIET:")
        for d in diets:
            print(f"- {d}")
        print("="*50)

if __name__ == "__main__":
    main()
