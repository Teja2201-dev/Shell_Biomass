// Tab Switching
function switchSegTab(tabKey, btn) {
    document.querySelectorAll('.seg-tab-btn').forEach(b => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
    });
    btn.classList.add('active');
    btn.setAttribute('aria-selected', 'true');

    document.querySelectorAll('.seg-panel').forEach(p => p.classList.remove('active'));
    const target = document.getElementById('panel-' + tabKey);
    if (target) target.classList.add('active');
}

// Scenario Presets
function applyPreset(soil, weather, btn) {
    document.querySelectorAll('.scenario-pill').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');

    const soilSelect = document.getElementById('soilSelect');
    const weatherSelect = document.getElementById('weatherSelect');
    if (soilSelect) soilSelect.value = soil;
    if (weatherSelect) weatherSelect.value = weather;
}

// Quick Area Setter
function setArea(val) {
    const areaInput = document.getElementById('landAreaInput');
    if (areaInput) {
        areaInput.value = val;
        validateAreaInput();
    }
}

// Inline Area Validation
function validateAreaInput() {
    const areaInput = document.getElementById('landAreaInput');
    const feedback = document.getElementById('areaValidationFeedback');
    if (!areaInput || !feedback) return;

    const val = parseFloat(areaInput.value);
    if (isNaN(val) || val <= 0) {
        areaInput.classList.add('is-invalid');
        feedback.textContent = 'Please enter a positive cultivated acreage (e.g. 50).';
        feedback.style.color = 'var(--color-danger)';
    } else if (val > 100000) {
        areaInput.classList.add('is-invalid');
        feedback.textContent = 'Area exceeds maximum supported single parcel threshold (100,000).';
        feedback.style.color = 'var(--color-danger)';
    } else {
        areaInput.classList.remove('is-invalid');
        feedback.textContent = '';
    }
}

// Form Submission with Loading Shimmer
const predictForm = document.getElementById('predictForm');
if (predictForm) {
    predictForm.addEventListener('submit', function() {
        const loadingCard = document.getElementById('loadingCard');
        if (loadingCard) {
            loadingCard.style.display = 'block';
        }
    });
}

// Reset Button
const resetBtn = document.getElementById('resetPredictBtn');
if (resetBtn) {
    resetBtn.addEventListener('click', function() {
        const form = document.getElementById('predictForm');
        if (form) {
            document.getElementById('predictDistrictSelect').value = 'Ananthapur';
            document.getElementById('landAreaInput').value = '50';
            document.getElementById('landAreaUnit').value = 'acres';
            document.getElementById('soilSelect').value = 'normal';
            document.getElementById('weatherSelect').value = 'normal';
            document.getElementById('modelSelect').value = 'hybrid';
            validateAreaInput();
        }
    });
}

// Searchable District Filter
const predictDistrictSearch = document.getElementById('predictDistrictSearch');
const predictDistrictSelect = document.getElementById('predictDistrictSelect');
if (predictDistrictSearch && predictDistrictSelect) {
    predictDistrictSearch.addEventListener('input', function() {
        const query = this.value.trim().toLowerCase();
        let matched = null;
        Array.from(predictDistrictSelect.options).forEach(opt => {
            const matches = opt.textContent.toLowerCase().includes(query);
            opt.style.display = matches ? '' : 'none';
            if (matches && !matched) matched = opt;
        });
        if (matched && query.length > 0) {
            predictDistrictSelect.value = matched.value;
        }
    });
}

const landAreaInput = document.getElementById('landAreaInput');
if (landAreaInput) {
    landAreaInput.addEventListener('input', validateAreaInput);
}

window.switchSegTab = switchSegTab;
window.applyPreset = applyPreset;
window.setArea = setArea;
window.validateAreaInput = validateAreaInput;
