from flask import Flask, request, jsonify, render_template
import os
import glob
import pickle
import joblib
import numpy as np
import pandas as pd

app = Flask(__name__)

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')

# Load encoders if available
feature_encoders = None
target_encoder = None
yield_scaler = None
crop_le = None

try:
    feature_encoders = joblib.load(os.path.join(MODEL_DIR, 'fertilizer_feature_encoders.pkl'))
    print("Loaded fertilizer feature encoders")
except Exception as e:
    print(f"Could not load fertilizer feature encoders: {e}")

try:
    target_encoder = joblib.load(os.path.join(MODEL_DIR, 'fertilizer_target_encoder.pkl'))
    print("Loaded fertilizer target encoder")
except Exception as e:
    print(f"Could not load fertilizer target encoder: {e}")

try:
    yield_scaler = joblib.load(os.path.join(MODEL_DIR, 'yield_scaler.pkl'))
    print("Loaded yield scaler")
except Exception as e:
    print(f"Could not load yield scaler: {e}")

try:
    crop_le = joblib.load(os.path.join(MODEL_DIR, 'label_encoder.pkl'))
    print("Loaded crop label encoder")
except Exception as e:
    print(f"Could not load crop label encoder: {e}")

# Cache for loaded models
model_cache = {}
label_encoders_cache = {}
scalers_cache = {}

def try_load(path):
    """Attempt to load model from joblib or pickle"""
    try:
        return joblib.load(path)
    except Exception as e:
        print(f"Joblib load failed for {path}: {e}")
    
    try:
        with open(path, 'rb') as f:
            return pickle.load(f)
    except Exception as e:
        print(f"Pickle load failed for {path}: {e}")
    
    return None

def load_model_by_name(base_name):
    """Load model from cache or disk with flexible extension matching"""
    if base_name in model_cache:
        return model_cache[base_name]
    
    exts = ['joblib', 'pkl', 'pickle', 'sav']
    
    # Try exact match with base_name + extension
    for ext in exts:
        pattern = os.path.join(MODEL_DIR, f'{base_name}.{ext}')
        for path in glob.glob(pattern):
            print(f"Attempting to load: {path}")
            mdl = try_load(path)
            if mdl is not None:
                model_cache[base_name] = mdl
                print(f"Successfully loaded {base_name} from {path}")
                return mdl
    
    # Try wildcard match for files containing base_name
    for ext in exts:
        pattern = os.path.join(MODEL_DIR, f'*{base_name}*.{ext}')
        for path in glob.glob(pattern):
            print(f"Attempting to load (wildcard): {path}")
            mdl = try_load(path)
            if mdl is not None:
                model_cache[base_name] = mdl
                print(f"Successfully loaded {base_name} from {path}")
                return mdl
    
    print(f"Failed to load model: {base_name}")
    return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict_crop', methods=['POST'])
def predict_crop():
    """Step 1: Predict best crop based on soil and environmental conditions"""
    try:
        data = request.json or {}
        
        # Extract features in the exact order expected by crop model
        N = float(data.get('N', 50))
        P = float(data.get('P', 30))
        K = float(data.get('K', 20))
        temperature = float(data.get('temperature', 25))
        humidity = float(data.get('humidity', 80))
        ph = float(data.get('ph', 6.5))
        rainfall = float(data.get('rainfall', 100))
        
        model = load_model_by_name('crop_recommendation')
        label_encoder = load_model_by_name('label_encoder')
        
        if model is not None and label_encoder is not None:
            try:
                # Create features array - order matches training data: N, P, K, temperature, humidity, ph, rainfall
                features = np.array([[N, P, K, temperature, humidity, ph, rainfall]])
                
                pred = model.predict(features)
                crop_encoded = pred[0]
                # Decode the crop name
                crop = label_encoder.inverse_transform([crop_encoded])[0]
                
                return jsonify({
                    'success': True,
                    'crop': crop,
                    'crop_encoded': int(crop_encoded),
                    'source': 'ML Model'
                })
            except Exception as e:
                print(f"Model prediction error: {e}")
                return jsonify({
                    'success': False,
                    'error': 'Model prediction failed',
                    'detail': str(e)
                }), 500
        
        # Fallback heuristic if model not available
        if ph < 6.0:
            crop = 'Rice'
        elif N > 120:
            crop = 'Maize'
        elif rainfall > 200:
            crop = 'Rice'
        else:
            crop = 'Wheat'
        
        return jsonify({
            'success': True,
            'crop': crop,
            'source': 'Fallback Heuristic'
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Request processing failed',
            'detail': str(e)
        }), 400

@app.route('/recommend_fertilizer', methods=['POST'])
def recommend_fertilizer():
    """Step 2: Recommend fertilizer based on crop and soil nutrients"""
    try:
        data = request.json or {}
        
        crop = data.get('crop', '').strip()
        
        # Convert to float with proper handling of empty strings and None values
        def safe_float(value, default=0.0):
            """Safely convert value to float, handling empty strings and None"""
            if value is None or value == '' or (isinstance(value, str) and value.strip() == ''):
                return default
            try:
                return float(value)
            except (ValueError, TypeError):
                return default
        
        N = safe_float(data.get('N'), 0)
        P = safe_float(data.get('P'), 0)
        K = safe_float(data.get('K'), 0)
        temperature = safe_float(data.get('temperature'), 25)
        humidity = safe_float(data.get('humidity'), 80)
        moisture = safe_float(data.get('moisture'), 50)
        soil_type = data.get('soil_type', 'Loamy').strip()
        
        # Capitalize crop name to match encoder classes (assuming title case)
        crop = crop.capitalize() if crop else ''
        if not crop:
            return jsonify({
                'success': False,
                'error': 'Crop is required',
                'detail': 'Please provide a valid crop name.'
            }), 400
        
        model = load_model_by_name('fertilizer_recommendation')
        
        if model is not None and feature_encoders is not None and target_encoder is not None:
            try:
                # Debug: Print what encoders are available
                print(f"Available encoders: {list(feature_encoders.keys()) if feature_encoders else 'None'}")
                if 'Crop Type' in feature_encoders:
                    print(f"Classes for Crop Type: {feature_encoders['Crop Type'].classes_}")
                
                # Encode features using the saved encoders
                encoded_features = []
                feature_order = ['temperature', 'humidity', 'moisture', 'Soil Type', 'Crop Type', 'N', 'K', 'P']
                feature_values = [temperature, humidity, moisture, soil_type, crop, N, K, P]
                
                # Define which features are categorical vs numeric
                categorical_features = ['Soil Type', 'Crop Type']
                numeric_features = ['temperature', 'humidity', 'moisture', 'N', 'K', 'P']
                
                for key, val in zip(feature_order, feature_values):
                    if key in categorical_features:
                        # Categorical features must be encoded
                        if feature_encoders and key in feature_encoders:
                            try:
                                encoded_features.append(feature_encoders[key].transform([str(val)])[0])
                            except ValueError as ve:
                                print(f"ValueError for {key}: {val} - {ve}")
                                return jsonify({
                                    'success': False,
                                    'error': f'Invalid value for {key}: {val}',
                                    'detail': 'Please use valid options.'
                                }), 400
                        else:
                            print(f"Warning: No encoder found for categorical feature {key}")
                            # Fallback to simple encoding or skip to fallback method
                            raise ValueError(f"Missing encoder for {key}")
                    elif key in numeric_features:
                        # Numeric features - use as-is
                        encoded_features.append(float(val))
                    else:
                        # Unknown feature
                        print(f"Warning: Unknown feature type for {key}")
                        if isinstance(val, str):
                            encoded_features.append(0)
                        else:
                            encoded_features.append(float(val))
                
                features = np.array([encoded_features])
                pred = model.predict(features)
                fertilizer_encoded = pred[0]
                fertilizer = target_encoder.inverse_transform([fertilizer_encoded])[0]
                
                return jsonify({
                    'success': True,
                    'fertilizer': fertilizer,
                    'crop': crop,
                    'source': 'ML Model'
                })
            except Exception as e:
                print(f"Model prediction error: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({
                    'success': False,
                    'error': 'Model prediction failed',
                    'detail': str(e)
                }), 500
        
        # Fallback mapping
        mapping = {
            'rice': 'Urea: 50kg, DAP: 20kg',
            'maize': 'NPK (20:20:0): 100kg',
            'wheat': 'Urea: 40kg, NPK (10:26:26): 30kg',
            'sugarcane': 'Urea: 80kg, DAP: 50kg',
            'cotton': 'NPK (10:26:26): 75kg',
            'banana': 'NPK (8:24:24): 120kg',
            'apple': 'NPK (10:10:10): 60kg'
        }
        
        fertilizer = mapping.get(crop.lower(), 'Balanced NPK (10:26:26): 50kg')
        
        return jsonify({
            'success': True,
            'fertilizer': fertilizer,
            'crop': crop,
            'source': 'Fallback Mapping'
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': 'Request processing failed',
            'detail': str(e)
        }), 400

@app.route('/predict_yield', methods=['POST'])
def predict_yield():
    """Step 3: Predict yield based on all factors"""
    try:
        data = request.json or {}
        
        # Extract all features in the order expected by yield model
        N = float(data.get('N', 0))
        P = float(data.get('P', 0))
        K = float(data.get('K', 0))
        temperature = float(data.get('temperature', 0))
        humidity = float(data.get('humidity', 0))
        ph = float(data.get('ph', 0))
        rainfall = float(data.get('rainfall', 0))
        crop = data.get('crop', '').strip()
        moisture = float(data.get('moisture', 50))
        
        model = load_model_by_name('yield_prediction')
        scaler = load_model_by_name('yield_scaler')
        
        if model is not None and scaler is not None:
            try:
                # Create features array with all 21 features in order
                features = np.array([[
                    0,  # farm_id
                    0,  # region
                    0,  # crop_type
                    moisture,  # soil_moisture_%
                    ph,  # soil_pH
                    temperature,  # temperature_C
                    rainfall,  # rainfall_mm
                    humidity,  # humidity_%
                    8,  # sunlight_hours
                    0,  # irrigation_type
                    0,  # fertilizer_type
                    0,  # pesticide_usage_ml
                    0,  # sowing_date
                    0,  # harvest_date
                    120,  # total_days
                    0,  # sensor_id
                    0,  # timestamp
                    28.5355,  # latitude
                    77.3910,  # longitude
                    0.5,  # NDVI_index
                    0   # crop_disease_status
                ]])
                
                # Scale the features
                features_scaled = scaler.transform(features)
                pred = model.predict(features_scaled)
                yield_pred = float(pred[0])
                
                return jsonify({
                    'success': True,
                    'yield': round(max(0.5, yield_pred), 2),
                    'crop': crop,
                    'unit': 'kg/ha',
                    'source': 'ML Model'
                })
            except Exception as e:
                print(f"Model prediction error: {e}")
                return jsonify({
                    'success': False,
                    'error': 'Model prediction failed',
                    'detail': str(e)
                }), 500
        
        # Fallback calculation
        base = max(0.1, (N + P + K) / 100.0)
        temp_factor = 1.0 - abs(temperature - 25) / 100.0
        rainfall_factor = 1.0 + (rainfall - 100) / 500.0
        humidity_factor = 0.8 + (humidity / 200.0)
        
        yield_est = round(base * temp_factor * rainfall_factor * humidity_factor * 2.5, 2)
        
        return jsonify({
            'success': True,
            'yield': max(0.5, yield_est),
            'crop': crop,
            'unit': 'kg/ha',
            'source': 'Fallback Estimate'
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Request processing failed',
            'detail': str(e)
        }), 400

@app.route('/models-info', methods=['GET'])
def models_info():
    """Debug endpoint to check available models"""
    try:
        models_found = {}
        for model_name in ['crop_recommendation', 'label_encoder', 'fertilizer_recommendation', 
                          'fertilizer_feature_encoders', 'fertilizer_target_encoder', 'yield_prediction', 'yield_scaler']:
            model = load_model_by_name(model_name)
            models_found[model_name] = 'Loaded' if model else 'Not Found'
        
        # List all files in models directory
        files = []
        if os.path.exists(MODEL_DIR):
            files = os.listdir(MODEL_DIR)
        
        return jsonify({
            'models': models_found,
            'files_in_dir': files,
            'model_dir': MODEL_DIR
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)