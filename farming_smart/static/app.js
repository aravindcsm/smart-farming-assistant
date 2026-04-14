document.addEventListener('DOMContentLoaded', function(){
    // Step 1: Crop Recommendation
    document.getElementById('cropForm').addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Validation
        const n1 = document.getElementById('n1').value.trim();
        const p1 = document.getElementById('p1').value.trim();
        const k1 = document.getElementById('k1').value.trim();
        const temp1 = document.getElementById('temp1').value.trim();
        const humidity1 = document.getElementById('humidity1').value.trim();
        const ph1 = document.getElementById('ph1').value.trim();
        const rainfall1 = document.getElementById('rainfall1').value.trim();
        
        if (!n1 || !p1 || !k1 || !temp1 || !humidity1 || !ph1 || !rainfall1) {
            document.getElementById('error1').textContent = 'Please fill all required fields.';
            return;
        }
        
        const input = {
            N: parseFloat(n1),
            P: parseFloat(p1),
            K: parseFloat(k1),
            temperature: parseFloat(temp1),
            humidity: parseFloat(humidity1),
            ph: parseFloat(ph1),
            rainfall: parseFloat(rainfall1)
        };
        
        document.getElementById('loading1').style.display = 'block';
        document.getElementById('error1').textContent = '';
        
        try {
            const resp = await fetch('/predict_crop', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(input)
            });
            const data = await resp.json();
            
            if (data.success) {
                document.getElementById('cropResult').innerHTML = `
                    <div class="result-card">
                        <h3>Recommended Crop: ${data.crop}</h3>
                        <p>Source: ${data.source}</p>
                    </div>
                `;
                // Populate step 2
                document.getElementById('selectedCrop').value = data.crop;
                document.getElementById('n2').value = input.N;
                document.getElementById('p2').value = input.P;
                document.getElementById('k2').value = input.K;
                document.getElementById('temp2').value = input.temperature;
                document.getElementById('humidity2').value = input.humidity;
                nextStep();
            } else {
                document.getElementById('error1').textContent = data.error || 'An error occurred';
            }
        } catch (err) {
            document.getElementById('error1').textContent = 'Network error: ' + err.message;
        } finally {
            document.getElementById('loading1').style.display = 'none';
        }
    });

    // Step 2: Fertilizer Recommendation
    document.getElementById('fertilizerForm').addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Validation
        const moisture = document.getElementById('moisture').value.trim();
        const soil_type = document.getElementById('soil_type').value.trim();
        
        if (!moisture || !soil_type) {
            document.getElementById('error2').textContent = 'Please fill all required fields.';
            return;
        }
        
        const input = {
            crop: document.getElementById('selectedCrop').value,
            N: parseFloat(document.getElementById('n2').value),
            P: parseFloat(document.getElementById('p2').value),
            K: parseFloat(document.getElementById('k2').value),
            temperature: parseFloat(document.getElementById('temp2').value),
            humidity: parseFloat(document.getElementById('humidity2').value),
            moisture: parseFloat(moisture),
            soil_type: soil_type
        };
        
        document.getElementById('loading2').style.display = 'block';
        document.getElementById('error2').textContent = '';
        
        try {
            const resp = await fetch('/recommend_fertilizer', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(input)
            });
            const data = await resp.json();
            
            if (data.success) {
                document.getElementById('fertilizerResult').innerHTML = `
                    <div class="result-card">
                        <h3>Fertilizer Recommendation: ${data.fertilizer}</h3>
                        <p>Source: ${data.source}</p>
                    </div>
                `;
                // Populate step 3
                document.getElementById('selectedCrop3').value = input.crop;
                document.getElementById('temp3').value = input.temperature;
                document.getElementById('humidity3').value = input.humidity;
                document.getElementById('rainfall3').value = parseFloat(document.getElementById('rainfall1').value);
                document.getElementById('ph3').value = parseFloat(document.getElementById('ph1').value);
                document.getElementById('n3').value = input.N;
                document.getElementById('p3').value = input.P;
                document.getElementById('k3').value = input.K;
                nextStep();
            } else {
                document.getElementById('error2').textContent = data.error || 'An error occurred';
            }
        } catch (err) {
            document.getElementById('error2').textContent = 'Network error: ' + err.message;
        } finally {
            document.getElementById('loading2').style.display = 'none';
        }
    });

    // Step 3: Yield Prediction
    document.getElementById('yieldForm').addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Validation
        const crop_year = document.getElementById('crop_year').value.trim();
        const season = document.getElementById('season').value.trim();
        const state = document.getElementById('state').value.trim();
        const area = document.getElementById('area').value.trim();
        const pesticide = document.getElementById('pesticide').value.trim();
        
        if (!crop_year || !season || !state || !area || !pesticide) {
            document.getElementById('error3').textContent = 'Please fill all required fields.';
            return;
        }
        
        const input = {
            crop: document.getElementById('selectedCrop3').value,
            temperature: parseFloat(document.getElementById('temp3').value),
            humidity: parseFloat(document.getElementById('humidity3').value),
            rainfall: parseFloat(document.getElementById('rainfall3').value),
            ph: parseFloat(document.getElementById('ph3').value),
            N: parseFloat(document.getElementById('n3').value),
            P: parseFloat(document.getElementById('p3').value),
            K: parseFloat(document.getElementById('k3').value),
            crop_year: parseFloat(crop_year),
            season: season,
            state: state,
            area: parseFloat(area),
            pesticide: parseFloat(pesticide),
            fertilizer: document.getElementById('fertilizerResult').querySelector('h3').textContent.replace('Fertilizer Recommendation: ', '')
        };
        
        document.getElementById('loading3').style.display = 'block';
        document.getElementById('error3').textContent = '';
        
        try {
            const resp = await fetch('/predict_yield', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(input)
            });
            const data = await resp.json();
            
            if (data.success) {
                document.getElementById('yieldResult').innerHTML = `
                    <div class="result-card">
                        <h3>Predicted Yield: ${data.yield} tons/hectare</h3>
                        <p>Source: ${data.source}</p>
                    </div>
                `;
            } else {
                document.getElementById('error3').textContent = data.error || 'An error occurred';
            }
        } catch (err) {
            document.getElementById('error3').textContent = 'Network error: ' + err.message;
        } finally {
            document.getElementById('loading3').style.display = 'none';
        }
    });
});

// Navigation functions (assuming they are defined in the HTML or elsewhere)
function nextStep() {
    // Implement step navigation
}

function previousStep() {
    // Implement step navigation
}

function resetAll() {
    // Implement reset
}
